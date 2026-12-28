#!/usr/bin/env python3
"""Un ProxMenux de mentira, con doce equipos inventados, para probar el widget sin tocar el servidor.

Uso: servidor_falso.py PUERTO CASO     CASO: normal, copiando, fallo, falta, detenido
El token válido es el de `token()`. Las respuestas tienen la misma forma que las de ProxMenux 1.3.0.
"""
import base64, json, sys, time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

EQUIPOS = [  # id, nombre, ip, horas encendido, cpu, memoria, disco, bajada, subida, horario. Todo inventado.
    (100, "almacen", "", 70, 1.2, 87.1, 0, 3.1e9, 26.7e9, "sun 05:00"), (101, "tunel", "192.0.2.11", 16.1, 0, 6.2, 14.1, 210e6, 720e3, "0 2 * * 1"),
    (102, "correo", "192.0.2.12", 70, .4, 22.5, 31.4, 840e6, 96e6, "0 2 * * 2"), (103, "claves", "192.0.2.13", 5.4, 0, 3.1, 9.2, 44e6, 21e3, "0 2 * * 3"),
    (104, "seguridad", "192.0.2.14", 61, .1, 18.3, 12.6, 390e6, 5.1e6, "0 2 * * 4"), (105, "dominios", "192.0.2.15", 33, .1, 8.8, 7.5, 61e6, 8.3e6, "0 2 * * 5"),
    (106, "web", "192.0.2.16", 9.5, .3, 14.2, 11.9, 73e6, 18e6, "0 2 * * 6"), (107, "peliculas", "192.0.2.17", 61, 2.6, 31.7, 44.0, 1.4e9, 19e9, "15 4 * * 1"),
    (108, "remoto", "192.0.2.18", 12.4, 0, 4.6, 6.1, 35e6, 42e3, "15 4 * * 2"), (109, "nube", "192.0.2.19", 70, .8, 27.4, 38.2, 905e6, 61e6, "15 4 * * 3"),
    (110, "monitoreo", "192.0.2.20", 48, 1.1, 24.9, 26.3, 1.6e9, 480e6, "15 4 * * 4"), (111, "fotos", "192.0.2.21", 21, 1.9, 35.6, 52.8, 2.2e9, 260e6, "15 4 * * 5")]


def token(permiso="read_only", dias=365):
    b = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return ".".join([b({"alg": "HS256"}), b({"username": "prueba", "scope": permiso, "exp": int(time.time() + dias * 86400)}), "firma"])


class Mundo:
    """Lo que el servidor contesta. Las pruebas lo cambian mientras corre."""
    def __init__(self, copias, ahora=None):
        self.tareas, self.copias, self.apagados, self.pedidos, self.rechaza = [], copias, set(), [], False

    def tarea(self, vmid, inicio, fin=None, estado="OK"):
        d = lambda t: datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S")
        self.tareas = [t for t in self.tareas if t["_"] != (vmid, inicio)] + [{"_": (vmid, inicio), "upid": f"UPID:pve:0000AAAA:00BBBBBB:{int(inicio):08X}:vzdump:{vmid}:root@pam:", "type": "vzdump",
            "status": estado if fin else "unknown", "vmid": str(vmid), "starttime": d(inicio), "endtime": d(fin) if fin else "Running"}]

    def archivo(self, vmid, cuando, tamano=1.4e9):
        donde = "copias-vm" if vmid == 100 else "copias-lxc"
        self.copias.append({"volid": f"{donde}:backup/vzdump-{vmid}", "storage": donde, "vmid": str(vmid), "size": int(tamano), "timestamp": int(cuando)})

    def responder(self, camino):
        self.pedidos.append(camino)
        if camino == "/api/vms":
            return [{"vmid": i, "node": "pve", "name": n, "status": "stopped" if i in self.apagados else "running", "type": "qemu" if i == 100 else "lxc", "cpu": c / 100, "maxcpu": 4,
                     "mem": m * 1e7, "maxmem": 1e9, "disk": d * 1e8, "maxdisk": 1e10, "uptime": 0 if i in self.apagados else int(h * 3600), "netin": e, "netout": s, "diskread": e / 3, "diskwrite": s / 5 + 1e8,
                     "tags": "casa;nas" if i == 100 else "casa", **({"ip": ip, "ips": [ip]} if ip else {}),
                     **({"update_check": {"count": 71, "security_count": 9}} if i == 110 else {})} for i, n, ip, h, c, m, d, e, s, _ in EQUIPOS]
        if camino.startswith("/api/events"):
            return {"events": [{k: v for k, v in t.items() if k != "_"} for t in self.tareas], "total": len(self.tareas)}
        if camino == "/api/backups":
            return {"backups": sorted(self.copias, key=lambda c: -c["timestamp"]), "total": len(self.copias)}
        if camino == "/api/vm-backup-jobs":
            return {"success": True, "jobs": [{"id": "backup-1", "enabled": 1, "schedule": "sun 05:00", "vmid": "100", "storage": "copias-vm"}]}
        if camino.endswith("/schedule"):
            return {"enabled": True, "backup": True, "backup_storage": "copias-lxc", "cron": next(e[9] for e in EQUIPOS if e[0] == int(camino.split("/")[3]))}
        if camino.startswith("/api/task-log/"):
            return "INFO: starting\nERROR: Backup of VM %s failed - no space left on device\n" % camino.split(":")[6]
        return None


def arrancar(mundo, puerto=0):
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            valido = self.headers.get("Authorization") in (f"Bearer {t}" for t in VALIDOS)
            r = mundo.responder(self.path) if valido and not mundo.rechaza else None
            cuerpo = (r if isinstance(r, str) else json.dumps(r)).encode()
            self.send_response(200 if r is not None else 404 if valido and not mundo.rechaza else 401)
            self.send_header("Content-Type", "text/plain" if isinstance(r, str) else "application/json"); self.end_headers(); self.wfile.write(cuerpo)
        def log_message(self, *a): pass
    s = ThreadingHTTPServer(("127.0.0.1", puerto), H)
    return s


VALIDOS = [token()]


def mundo_del_caso(caso, horario):
    """Todos con su última copia al día, y encima la situación pedida."""
    ahora = time.time(); m = Mundo([])
    for e in EQUIPOS:
        p = horario(e[9]).anterior(ahora - 7200)
        for semana in range(4): m.archivo(e[0], p + 3 - semana * 7 * 86400, 14e9 if e[0] == 100 else 1.4e9 + e[0] * 1e7)
        m.tarea(e[0], p + 3, p + 95)
    if caso == "copiando": m.tarea(109, ahora - 40)
    if caso == "fallo": m.tarea(109, ahora - 600, ahora - 560, "job errors")
    if caso == "falta": m.copias = [c for c in m.copias if c["vmid"] != "111"]
    if caso == "detenido": m.apagados = {108}
    return m


if __name__ == "__main__":
    from importlib.machinery import SourceFileLoader
    from pathlib import Path
    sys.dont_write_bytecode = True
    d = SourceFileLoader("datos", str(Path(__file__).resolve().parent.parent / "paquete/contents/code/proxmenux_datos.py")).load_module()
    arrancar(mundo_del_caso(sys.argv[2], d.Horario), int(sys.argv[1])).serve_forever()
