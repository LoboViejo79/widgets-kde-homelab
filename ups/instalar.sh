#!/bin/bash
# Widgets de la UPS para KDE Plasma 6. Se ejecuta en tu PC, con tu usuario y sin sudo.
#   bash instalar.sh             instala o actualiza los dos y pone el de la barra en todas las pantallas
#   bash instalar.sh barra       sólo el de la barra de tareas
#   bash instalar.sh escritorio  sólo el del escritorio
#   bash instalar.sh barras      agrega el de la barra donde falte (por ejemplo, al sumar un monitor)
#   bash instalar.sh configurar  cambia la dirección de Grafana, el usuario o la contraseña
#   bash instalar.sh quitar      saca los widgets, los desinstala y borra lo guardado, contraseña incluida
set -euo pipefail
cd "$(dirname "$0")"
ESCRITORIO=io.github.loboviejo79.ups BARRA=io.github.loboviejo79.ups.barra
LLAVERO=(servicio widget-kde-ups)
CONFIG=${XDG_CONFIG_HOME:-$HOME/.config}/$ESCRITORIO.json
LECTOR=paquete/contents/code/ups_datos.py

plasma() { busctl --user call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s "$1" | sed 's/^s "//; s/"$//; s/\\n/\n/g'; }
poner_en_barras() {
  # Una barra cuenta si tiene bandeja del sistema: así no se toca una barra vacía o especial.
  plasma "panels().forEach(p => {
    const w = p.widgets(), bandeja = w.find(x => x.type === 'org.kde.plasma.systemtray')
    if (!bandeja) return
    if (w.some(x => x.type === '$BARRA')) { print('Pantalla ' + p.screen + ': ya estaba\n'); return }
    const lugar = bandeja.index
    p.addWidget('$BARRA').index = lugar
    print('Pantalla ' + p.screen + ': agregado\n')
  })"
}
poner() {  # carpeta id
  local modo=--install
  if kpackagetool6 --type Plasma/Applet --show "$2" >/dev/null 2>&1; then modo=--upgrade; actualizado=1; fi
  kpackagetool6 --type Plasma/Applet $modo "$1"
}
armar_escritorio() {  # el tablero sale del servidor: si cambiás ajustes.json, regeneralo y volvé a instalar
  mkdir -p "$1"; cp -r paquete/. "$1"
  install -m644 servidor/grafana/dashboards/ups.json "$1/contents/code/tablero.json"
}
armar_barra() {  # el de la barra es el mismo widget con otra entrada y otra paleta
  armar_escritorio "$1"
  rm "$1"/contents/config/config.qml "$1"/contents/ui/ConfigAspecto.qml
  cp -r barra/. "$1"
}

cual=${1:-instalar} actualizado=
case $cual in
  configurar) python3 -I $LECTOR --configurar ;;
  barras) poner_en_barras ;;
  quitar)
    plasma "panels().forEach(p => p.widgets('$BARRA').forEach(w => w.remove()))"
    for i in $ESCRITORIO $BARRA; do kpackagetool6 --type Plasma/Applet --remove $i || true; done
    secret-tool clear "${LLAVERO[@]}" || true
    rm -f "$CONFIG" ;;
  armar) armar_barra "${2:?falta la carpeta}" ;;  # la usan las pruebas
  instalar|barra|escritorio)
    for p in kpackagetool6 secret-tool python3 busctl; do command -v $p >/dev/null || { echo "Falta $p. En el README está el paquete que lo trae."; exit 1; }; done
    [[ -f $CONFIG ]] || python3 -I $LECTOR --configurar || { echo "Cuando tengas los datos, volvé a ejecutar bash instalar.sh"; exit 1; }
    tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
    armar_escritorio "$tmp/escritorio"; armar_barra "$tmp/barra"
    if [[ $cual != barra ]]; then poner "$tmp/escritorio" $ESCRITORIO; fi
    if [[ $cual != escritorio ]]; then poner "$tmp/barra" $BARRA; poner_en_barras; fi
    if [[ $actualizado ]]; then echo "Si ya los estabas usando, cerrá la sesión y volvé a entrar para ver los cambios."; fi
    datos=$(python3 -I "$tmp/escritorio/contents/code/ups_datos.py")
    if [[ $datos == '{"ok":true'* ]]; then echo "Datos: conexión correcta"
    else echo "Datos: hay un problema"; echo "$datos"; exit 1; fi ;;
  *) sed -n 2,8p "$0"; exit 2 ;;
esac
