#!/usr/bin/env python3
"""Genera las reglas y la configuración de Prometheus. Escribe JSON, que también es YAML válido."""
from pathlib import Path
import json

from ajustes import A, HZ, V_MAX, V_MIN

dest = Path(__file__).resolve().parent / "prometheus"
prefix = "network_ups_tools_"
flags = "OL|OB|LB|BOOST|TRIM|OVER|CHRG|DISCHRG|RB|BYPASS|CAL|OFF|FSD|SD|HB"
names = ["input_voltage", "output_voltage", "input_frequency", "battery_charge",
         "battery_charge_low", "battery_runtime", "ups_load", "outlet_1_status", "ups_status"]
quality = ('(up{job="nut-ups"} == 1 and (time() - timestamp(up{job="nut-ups"}) < 11)) '
           'and on(job,instance) (max by(job,instance) (' + prefix + 'ups_status{job="nut-ups",flag=~"' + flags + '"}) == 1) '
           'unless on(job,instance) (' + prefix + 'error{job="nut-ups"} != 0)')
records = [{"record": "ups:valida", "expr": "(" + quality + ') or (0 * up{job="nut-ups"})'}]
for name in names:
    records.append({"record":"ups:"+name, "expr":prefix+name+'{job="nut-ups"} and on(job,instance) (ups:valida == 1)'})
alerts = []
def alert(name, expr, span, severity, msg):
    alerts.append(dict(alert=name, expr=expr, **{"for":span},
                       labels=dict(severity=severity,origen=A["nombre_ups"]),
                       annotations=dict(summary=msg, description="Ver el tablero de la UPS.")))
for flag, severity, msg in [("OB","aviso","Transferencia a batería"),("LB","critica","Batería baja"),
                            ("OVER","critica","Sobrecarga"),("BOOST","aviso","Elevación de tensión"),
                            ("TRIM","aviso","Reducción de tensión")]:
    alert("UPS"+flag,'ups:ups_status{flag="'+flag+'"} == 1','0s',severity,msg)
alert("UPSTension", f"ups:input_voltage < {V_MIN} or ups:input_voltage > {V_MAX}", "15s","aviso","Tensión fuera de la banda de referencia")
alert("UPSFrecuencia",f"ups:input_frequency < {HZ - 1} or ups:input_frequency > {HZ + 1}","15s","aviso","Frecuencia fuera de la banda de referencia")
alert("UPSSinDatos","ups:valida == 0 or absent(ups:valida)","30s","critica","Sin lectura válida de la UPS")
alert("UPSBateriaUmbral","ups:battery_charge <= ups:battery_charge_low","5s","aviso","Batería en el umbral informado por el equipo")
alert("UPSAutonomia",'ups:battery_runtime < 600 and on(job,instance) (ups:ups_status{flag="OB"} == 1)',"5s","critica","Menos de diez minutos estimados en batería")
for percent,sev in [(75,"aviso"),(85,"critica")]:
    alert("UPSDisco"+str(percent),"ups_disco_usado_pct >= "+str(percent),"1m",sev,"Ocupación del volumen histórico superior o igual a "+str(percent)+" %")
alert("UPSRegistroAtrasado","time() - ups_registro_cursor_segundos > 30 or absent(ups_registro_cursor_segundos)","30s","aviso","Registro auxiliar sin procesar muestras recientes")
for a in alerts:
    if a["alert"] in ("UPSTension","UPSFrecuencia"):
        a["keep_firing_for"]="10s"
def escribir(nombre, datos):
    (dest / nombre).write_text(json.dumps(datos, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
escribir("rules.yml", {"groups": [{"name": "ups", "rules": records + alerts}]})
escribir("prometheus.yml", {
    "global": {"scrape_interval": "5s", "scrape_timeout": "4s", "evaluation_interval": "5s"},
    "rule_files": ["rules.yml"],
    "scrape_configs": [
        {"job_name": "nut-ups", "metrics_path": "/ups_metrics", "params": {"ups": [A["nombre_ups"]]}, "static_configs": [{"targets": ["exportador:9199"]}]},
        {"job_name": "ups-registro", "static_configs": [{"targets": ["registro:9211"]}]},
        {"job_name": "prometheus", "static_configs": [{"targets": ["localhost:9090"]}], "metric_relabel_configs": [
            {"source_labels": ["__name__"], "action": "keep", "regex": "prometheus_build_info|prometheus_tsdb_head_series|prometheus_tsdb_storage_blocks_bytes|prometheus_tsdb_retention_limit_seconds"}]}]})
print(len(alerts), "alertas y", len(records), "reglas en prometheus/")
