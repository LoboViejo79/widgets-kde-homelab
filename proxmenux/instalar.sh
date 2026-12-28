#!/bin/bash
# Widget de ProxMenux para KDE Plasma 6. Se ejecuta en tu PC, con tu usuario y sin sudo.
#   bash instalar.sh             instala o actualiza el widget y lo pone en la barra de todas las pantallas
#   bash instalar.sh barras      sólo lo agrega en las barras donde falte (por ejemplo, al sumar un monitor)
#   bash instalar.sh configurar  guarda o cambia la dirección de ProxMenux y el token de solo lectura
#   bash instalar.sh quitar      lo saca de las barras, lo desinstala y borra lo guardado, token incluido
set -euo pipefail
cd "$(dirname "$0")"
ID=io.github.loboviejo79.proxmenux
CONFIG=${XDG_CONFIG_HOME:-$HOME/.config}/$ID
LECTOR=paquete/contents/code/proxmenux_datos.py

plasma() { busctl --user call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s "$1" | sed 's/^s "//; s/"$//; s/\\n/\n/g'; }
poner_en_barras() {
  # Una barra cuenta si tiene bandeja del sistema: así no se toca una barra vacía o especial.
  plasma "panels().forEach(p => {
    const w = p.widgets(), bandeja = w.find(x => x.type === 'org.kde.plasma.systemtray')
    if (!bandeja) return
    if (w.some(x => x.type === '$ID')) { print('Pantalla ' + p.screen + ': ya estaba\n'); return }
    const lugar = bandeja.index
    p.addWidget('$ID').index = lugar
    print('Pantalla ' + p.screen + ': agregado\n')
  })"
}

case ${1:-instalar} in
  instalar)
    for p in kpackagetool6 secret-tool python3 notify-send kdialog busctl; do command -v $p >/dev/null || { echo "Falta $p. En el README está el paquete que lo trae."; exit 1; }; done
    modo=--install; if kpackagetool6 --type Plasma/Applet --show $ID >/dev/null 2>&1; then modo=--upgrade; fi
    kpackagetool6 --type Plasma/Applet $modo paquete
    poner_en_barras
    if [[ $modo == --upgrade ]]; then echo "Si ya lo tenías en la barra, cerrá la sesión y volvé a entrar para ver los cambios."; fi
    if [[ -f $CONFIG-servidor.json ]]; then echo "Configuración: ya estaba guardada"
    else echo "Falta la dirección y el token: tocá «Configurar» en el widget o ejecutá bash instalar.sh configurar"; fi ;;
  barras) poner_en_barras ;;
  configurar) python3 -I $LECTOR configurar ;;
  quitar)
    plasma "panels().forEach(p => p.widgets('$ID').forEach(w => w.remove()))"
    kpackagetool6 --type Plasma/Applet --remove $ID || true
    secret-tool clear servicio widget-kde-proxmenux || true
    rm -f "$CONFIG.json" "$CONFIG-servidor.json" "${XDG_STATE_HOME:-$HOME/.local/state}/$ID.json"
    echo "Quitado. Para terminar, revocá el token en ProxMenux: Administración → Seguridad → Tokens API." ;;
  *) sed -n 2,6p "$0"; exit 2 ;;
esac
