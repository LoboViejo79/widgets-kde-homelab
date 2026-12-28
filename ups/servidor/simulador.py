#!/usr/bin/env python3
"""UPS de mentira que habla el protocolo de NUT, para ver el tablero sin tener una UPS.

ESCENARIO: ciclo (por defecto), normal, corte o critico. El ciclo dura 12 minutos:
6 con luz, 3 de corte y 3 de recarga.
"""
import os
import socketserver
import time

from ajustes import A, HZ, V_NOM

UPS, ESCENARIO, INICIO = A["nombre_ups"], os.environ.get("ESCENARIO", "ciclo"), time.time()


def valores():
    t = (time.time() - INICIO) % 720
    if ESCENARIO == "corte": estado, carga = "OB DISCHRG", 63
    elif ESCENARIO == "critico": estado, carga = "OB DISCHRG LB", 24
    elif ESCENARIO == "normal" or t < 360: estado, carga = "OL", 100
    elif t < 540: carga = 100 - (t - 360) * 0.42; estado = "OB DISCHRG LB" if carga < 30 else "OB DISCHRG"
    else: estado, carga = "OL CHRG", 25 + (t - 540) * 0.41
    luz = estado.startswith("OL")
    return {"ups.status": estado, "input.voltage": f"{V_NOM + int(t / 30) % 5 - 1 if luz else 0:.1f}", "output.voltage": f"{V_NOM:.1f}",
            "input.frequency": f"{HZ:.1f}", "battery.charge": f"{carga:.0f}", "battery.charge.low": "10",
            "battery.runtime": f"{carga * 15:.0f}", "ups.load": "12", "outlet.1.status": "on"}


class NUT(socketserver.StreamRequestHandler):
    def handle(self):
        for renglon in self.rfile:
            pedido = renglon.decode(errors="replace").strip()
            args, v = pedido.split(), valores()
            if pedido == "LIST UPS": r = ["BEGIN LIST UPS", f'UPS {UPS} "UPS simulada"', "END LIST UPS"]
            elif pedido == f"LIST VAR {UPS}": r = [f"BEGIN {pedido}", *(f'VAR {UPS} {k} "{x}"' for k, x in v.items()), f"END {pedido}"]
            elif args[:2] in (["LIST", "CMD"], ["LIST", "CLIENT"]): r = [f"BEGIN {pedido}", f"END {pedido}"]
            elif args[:2] == ["GET", "NUMLOGINS"]: r = [f"NUMLOGINS {UPS} 0"]
            elif args[:2] == ["GET", "TYPE"] and args[-1] in v: r = [f"TYPE {UPS} {args[-1]} STRING:64"]
            elif args[:2] == ["GET", "DESC"]: r = [f'DESC {UPS} {args[-1]} "dato simulado"']
            elif args[:2] == ["GET", "UPSDESC"]: r = [f'UPSDESC {UPS} "UPS simulada"']
            elif pedido == "LOGOUT": return self.wfile.write(b"OK Goodbye\n")
            else: r = ["ERR UNKNOWN-COMMAND"]
            self.wfile.write(("\n".join(r) + "\n").encode())


if __name__ == "__main__":
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    socketserver.ThreadingTCPServer.daemon_threads = True
    with socketserver.ThreadingTCPServer(("0.0.0.0", int(os.environ.get("PUERTO", 3493))), NUT) as s:
        s.serve_forever()
