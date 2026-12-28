#!/usr/bin/env python3
"""Lee de Prometheus los estados de la UPS y guarda cada tramo (corte, batería baja, etc.) en SQLite.

También publica en :9211/metrics el atraso del registro y el espacio en disco.
"""
import argparse
import json
import math
import os
import shutil
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from ajustes import V_MAX, V_MIN

RETENTION = 30 * 86400
GAP = 10
FLAGS = "OL OB LB BOOST TRIM OVER CHRG DISCHRG RB BYPASS CAL OFF FSD SD HB".split()
DB = "/datos/registro.db"
PROMETHEUS = os.environ.get("PROMETHEUS_URL", "http://127.0.0.1:9090")
SCHEMA = """
PRAGMA secure_delete=ON;
CREATE TABLE IF NOT EXISTS eventos(tipo TEXT, inicio REAL, ultimo REAL, conocido INTEGER, cierre TEXT, evidencia TEXT, PRIMARY KEY(tipo,inicio));
CREATE UNIQUE INDEX IF NOT EXISTS abierto ON eventos(tipo) WHERE cierre='abierto';
CREATE INDEX IF NOT EXISTS fin ON eventos(ultimo);
CREATE TABLE IF NOT EXISTS estado(id INTEGER PRIMARY KEY CHECK(id=1), cursor REAL, anterior TEXT);
CREATE TABLE IF NOT EXISTS energia(desde REAL PRIMARY KEY, hasta REAL, fuente TEXT, modo TEXT, inicial REAL, final REAL, kwh REAL);
"""
def database(path):
    db = sqlite3.connect(path, timeout=10)
    db.executescript(SCHEMA)
    return db

def decode(row):
    flags = row.get("flags", {})
    ok = row.get("up") == 1 and not row.get("error") and any(flags.get(f) == 1 for f in FLAGS)
    states = {f: flags.get(f) if ok else None for f in FLAGS}
    volts = row.get("input_voltage") if ok else None
    states.update(VALIDA=int(ok), BAJA=None if volts is None else int(volts < V_MIN),
                  ALTA=None if volts is None else int(volts > V_MAX))
    # Corte probable con OB y tensión de entrada medida próxima a cero.
    states["CORTE_PROBABLE"] = None if volts is None or states["OB"] is None else int(states["OB"] == 1 and 0 <= volts < 10)
    return states

def integrate(previous, current, dt, maximum_w):
    """La identidad incluye medidor, punto de medida y época de contador/reinicio."""
    if not previous or not current or not 0 < dt <= GAP or previous[:2] != current[:2]:
        return None
    _, mode, a = previous
    b = current[2]
    if not all(math.isfinite(n) and n >= 0 for n in (a,b)) or maximum_w <= 0:
        return None
    if mode == "W" and max(a,b) <= maximum_w:
        return (a+b)*0.5*dt/3600000
    if mode == "kWh" and 0 <= b-a <= maximum_w*dt/3600000 + 1e-10:
        return b-a
    return None

def record(db, ts, row, energy=None, maximum_w=0):
    last = db.execute("SELECT cursor,anterior FROM estado").fetchone()
    old_t, prev = (last[0],json.loads(last[1])) if last else (None,{})
    if old_t is not None and ts <= old_t:
        return
    adjacent = old_t is not None and ts-old_t <= GAP
    before = prev.get("flags",{}) if adjacent else {}
    flags = decode(row)
    if not adjacent:
        db.execute("UPDATE eventos SET cierre='fin desconocido' WHERE cierre='abierto'")
    for key, value in flags.items():
        old = before.get(key)
        if value == 1:
            if old == 1:
                db.execute("UPDATE eventos SET ultimo=? WHERE tipo=? AND cierre='abierto'", (ts,key))
            else:
                active = ' '.join(k for k in FLAGS if row.get("flags",{}).get(k)==1)
                evidence = f"flags={active or 'sin dato'}, Vin={row.get('input_voltage','N/D')} V"
                db.execute("INSERT INTO eventos VALUES(?,?,?,?,?,?)",(key,ts,ts,int(old==0),"abierto",evidence))
        elif old == 1:
            if value == 0 and key != "VALIDA":
                db.execute("UPDATE eventos SET ultimo=?,cierre='fin observado' WHERE tipo=? AND cierre='abierto'",(ts,key))
            else:
                db.execute("UPDATE eventos SET cierre='fin desconocido' WHERE tipo=? AND cierre='abierto'",(key,))
    if adjacent:
        kwh = integrate(prev.get("energy"),energy,ts-old_t,maximum_w)
        if kwh is not None:
            db.execute("INSERT INTO energia VALUES(?,?,?,?,?,?,?)",(old_t,ts,*energy[:2],prev["energy"][2],energy[2],kwh))
    snapshot = json.dumps({"flags":flags,"energy":energy})
    db.execute("INSERT OR REPLACE INTO estado VALUES(1,?,?)",(ts,snapshot))

def prune(db, now):
    floor = now-RETENTION
    db.execute("DELETE FROM eventos WHERE ultimo<?",(floor,))
    db.execute("UPDATE eventos SET inicio=?,conocido=0 WHERE inicio<?",(floor,floor))
    db.execute("DELETE FROM energia WHERE hasta<=?",(floor,))
    for start,end,mode,a,b,kwh in db.execute("SELECT desde,hasta,modo,inicial,final,kwh FROM energia WHERE desde<?",(floor,)).fetchall():
        frac = (floor-start)/(end-start)
        at_floor = a+(b-a)*frac
        retained = (b+at_floor)/2*(end-floor)/3600000 if mode=="W" else kwh*(1-frac)
        db.execute("UPDATE energia SET desde=?, inicial=?, kwh=? WHERE desde=?",(floor,at_floor,retained,start))
    db.execute("DELETE FROM estado WHERE cursor<?",(floor,))
    db.execute("UPDATE eventos SET cierre='fin desconocido' WHERE cierre='abierto' AND ultimo<?",(now-GAP,))

def read_page(end, length, source):
    # Vectores de rango devuelven timestamps originales. query_range repetiría el último valor.
    query = '{job="nut-ups"}['+str(length)+'s]'
    args = urlencode({"query":query,"time":end})
    with urlopen(PROMETHEUS + "/api/v1/query?"+args, timeout=12) as res:
        data=json.load(res)
    rows={}
    for series in data["data"]["result"]:
        labels=series["metric"]
        name=labels["__name__"].removeprefix("network_ups_tools_")
        for ts,raw in series["values"]:
            value=float(raw)
            if not math.isfinite(value):
                continue
            row=rows.setdefault(ts,{})
            if name=="ups_status":
                row.setdefault("flags",{})[labels["flag"]]=value
            else:
                row[name]=value
    return sorted((ts,row) for ts,row in rows.items() if "up" in row)

class Salud(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass
    def do_GET(self):
        if self.path != "/metrics":
            return self.send_error(404)
        total, usado, libre = shutil.disk_usage(Path(self.server.db).parent)
        salida = f"ups_disco_usado_pct {100*usado/total}\nups_disco_libre_bytes {libre}\n"
        try:
            db = sqlite3.connect(self.server.db, timeout=2)
            cursor = db.execute("SELECT cursor FROM estado").fetchone()
            db.close()
            if cursor:
                salida += f"ups_registro_cursor_segundos {cursor[0]}\n"
        except sqlite3.Error:
            pass
        datos = salida.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

def publicar(path, puerto):
    servidor = ThreadingHTTPServer(("0.0.0.0", puerto), Salud)
    servidor.db = path
    threading.Thread(target=servidor.serve_forever, daemon=True).start()

def run(path, source):
    db=database(path)
    last=db.execute("SELECT cursor FROM estado").fetchone()
    # Ante reinicios, recuperar por páginas hasta 30d. Una base nueva comienza ahora.
    scan=max(time.time()-RETENTION, last[0] if last else time.time()-20)
    while True:
        now=time.time()
        end=min(scan+300, now-1)
        if end <= scan:
            time.sleep(1)
            continue
        try:
            rows=read_page(end, math.ceil(end-scan)+1, source)
            with db:
                for ts,row in rows:
                    energy=None
                    if source and source["metric"] in row and row.get("up")==1:
                        energy=[source["identity"],source["mode"],row[source["metric"]]]
                    record(db,ts,row,energy,(source or {}).get("maximum_w",0))
                prune(db,end if end<now-5 else now)
            scan=end
        except (OSError,ValueError,KeyError,sqlite3.Error) as exc:
            print(type(exc).__name__,str(exc),flush=True)
            with db:
                if scan>=now-30:
                    prune(db,now)
            time.sleep(3)
        if scan>=now-2:
            time.sleep(4)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--db",default=DB)
    p.add_argument("--source",type=Path,help="JSON validado de medidor. Omitir sin fuente real.")
    p.add_argument("--puerto",type=int,default=9211)
    args=p.parse_args()
    database(args.db).close()
    publicar(args.db,args.puerto)
    run(args.db,json.loads(args.source.read_text()) if args.source else None)

