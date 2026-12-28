"""Lee ajustes.json y calcula los límites que usan el tablero, las alertas y el registro."""
import json
from pathlib import Path

A = json.loads((Path(__file__).resolve().parent / "ajustes.json").read_text(encoding="utf-8"))
V_NOM = A["tension_nominal"]
V_MIN = round(V_NOM * (1 - A["tolerancia_pct"] / 100))
V_MAX = round(V_NOM * (1 + A["tolerancia_pct"] / 100))
HZ = A["frecuencia_nominal"]


def autonomia():
    """Minutos de batería en PromQL: una recta entre cada par de puntos medidos, o lo que declara la UPS."""
    puntos = A["autonomia_medida"]
    if not puntos:
        return "ups:battery_runtime / 60"
    puntos = sorted(puntos)
    if len(puntos) < 2 or len({c for c, _ in puntos}) < len(puntos):
        raise SystemExit("autonomia_medida necesita al menos dos puntos [carga %, minutos] con cargas distintas")
    partes, previa = [], 0
    for (c0, m0), (c1, m1) in zip(puntos, puntos[1:]):
        pendiente = (m1 - m0) / (c1 - c0)
        partes.append(f"clamp_min(ups:battery_charge - {c0}, 0) * ({pendiente - previa:.5f})")
        previa = pendiente
    return f"{puntos[0][1]} + " + " + ".join(partes)
