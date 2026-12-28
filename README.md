# Widgets de KDE Plasma 6 para el homelab: UPS y ProxMenux

Dos widgets nativos para mirar tu homelab desde la barra de tareas, sin abrir el navegador:

| Widget | Qué muestra | De dónde lee |
| --- | --- | --- |
| **[ProxMenux](#widget-de-proxmenux)** | Tus VM y contenedores de Proxmox, con sus copias de seguridad y avisos | ProxMenux Monitor |
| **[UPS](#widget-de-la-ups)** | Si hay luz, la tensión, la batería y los cortes | Grafana, con contenedores que vienen incluidos |

Son independientes: podés instalar uno solo. Los dos **solo leen**: no pueden apagar ni cambiar nada en tus equipos.

*English: two native KDE Plasma 6 widgets for homelabs. One lists Proxmox VMs, containers and backups through ProxMenux Monitor. The other shows UPS status (NUT) through Grafana; the Docker Compose stack is included. The interface is in Spanish. GPL-3.0-or-later.*

![Widget de ProxMenux con la lista de equipos](capturas/proxmenux-lista.png)

![Widget de la UPS con todo en orden](capturas/ups-ahora.png)

*Las capturas de ProxMenux usan equipos inventados. Las de la UPS son de un equipo real, con el título cambiado, salvo la del corte y la de las pastillas, que son simuladas.*

## Contenido

1. [Requisitos](#requisitos)
2. [Preparar tu PC](#preparar-tu-pc) (para los dos widgets)
3. [Widget de ProxMenux](#widget-de-proxmenux): [instalación paso a paso](#instalar-el-widget-de-proxmenux)
4. [Widget de la UPS](#widget-de-la-ups): [instalación paso a paso](#instalar-el-widget-de-la-ups)
5. [Actualizar y desinstalar](#actualizar-y-desinstalar)
6. [Seguridad y privacidad](#seguridad-y-privacidad)
7. [Si algo no anda](#si-algo-no-anda)
8. [Estructura y pruebas](#estructura-y-pruebas)
9. [Qué se probó](#qué-se-probó)
10. [Licencia y créditos](#licencia-y-créditos)

## Requisitos

Los widgets **solo muestran** datos. Algo en tu red tiene que juntarlos, y eso cambia según el widget:

| | Widget de ProxMenux | Widget de la UPS |
| --- | --- | --- |
| **Tenés que tener antes** | Un servidor Proxmox VE | Una UPS con [NUT](https://networkupstools.org/) funcionando y una máquina con Docker |
| **Se instala en el servidor** | ProxMenux, en el propio Proxmox | Cuatro contenedores, que [vienen incluidos](ups/servidor/) |
| **Se instala en tu PC** | El widget | El widget |
| **¿Usa Docker?** | No | Sí |
| **¿Necesita Proxmox?** | Sí | No. Sirve cualquier Linux que quede siempre encendido |
| **Dificultad** | Baja | Media |

¿No tenés una UPS? Podés probar ese widget con una [UPS simulada](#probarlo-sin-tener-una-ups).

### Las direcciones de los ejemplos

En toda la guía se usan estas direcciones inventadas. Cambialas por las tuyas:

| Equipo | Dirección de ejemplo |
| --- | --- |
| Tu PC con KDE | `192.168.1.20` |
| Servidor Proxmox, con la UPS conectada por USB y NUT | `192.168.1.10` |
| Máquina con Docker | `192.168.1.30` |

Para saber la dirección de una máquina Linux, ejecutá en ella `hostname -I`.

## Preparar tu PC

Se hace **una sola vez** y sirve para los dos widgets. Todo va en la PC donde usás KDE.

### Paso 1. Comprobar la versión de Plasma

```bash
plasmashell --version
python3 --version
```

Tiene que decir `plasmashell 6` o posterior, y Python 3.9 o posterior. No hay que instalar nada con `pip`.

### Paso 2. Instalar los programas necesarios

Varios ya vienen con Plasma. Elegí el bloque de tu distribución:

```bash
# Fedora
sudo dnf install git libsecret kdialog libnotify kf6-kpackage plasma5support
```

```bash
# Arch, CachyOS y derivadas
sudo pacman -S --needed git libsecret kdialog libnotify kpackage plasma5support
```

```bash
# Debian 13
sudo apt install git libsecret-tools kdialog libnotify-bin kpackagetool6 qml6-module-org-kde-plasma-plasma5support
```

### Paso 3. Tener KWallet activado

KWallet es la cartera de contraseñas de KDE. Ahí se guardan el token y la contraseña. Suele venir activado; se comprueba en **Preferencias del sistema**, buscando **KWallet**.

### Paso 4. Descargar este repositorio

```bash
cd ~
git clone https://github.com/LoboViejo79/widgets-kde-homelab.git
cd widgets-kde-homelab
```

Sin `git`: botón verde **Code → Download ZIP**, descomprimí y abrí una terminal en esa carpeta.

**No uses `sudo`** con los instaladores: los widgets se instalan para tu usuario.

---

## Widget de ProxMenux

Una pastilla en la barra dice cuántos equipos están en marcha y cómo están las copias. Al hacer clic se abre la lista completa.

### Qué hace

- **Lista las VM y los contenedores** (LXC y OCI): estado, IP, tiempo encendido, CPU, memoria, disco, red, actualizaciones pendientes y última copia.
- **Elegís qué columnas ver** con casillas. También busca, filtra y ordena.
- **Muestra las copias de cada equipo**: la última, la próxima, el tamaño y dónde está guardada.
- **Te avisa con una notificación** cuando una copia termina, falla o no se hizo a horario.
- **Avisa aunque la PC haya estado apagada**: la notificación llega cuando volvés a entrar.
- **Funciona en varias pantallas** con una sola lectura compartida, sin repetir avisos.
- **Toma los colores de tu tema** y se adapta al tamaño. Si las columnas no entran, pasa a tarjetas.

![Solapa de copias y avisos](capturas/proxmenux-copias.png)

## Instalar el widget de ProxMenux

Son cinco pasos: los dos primeros en el servidor y el resto en tu PC. Antes tenés que haber [preparado tu PC](#preparar-tu-pc).

### Paso 1. Instalar ProxMenux en Proxmox

**Si ya lo usás, pasá al paso 2.** Si no, entrá a la terminal de tu servidor Proxmox, por SSH o desde la web en **tu nodo → Shell**, y ejecutá el comando del [proyecto oficial](https://github.com/MacRimi/ProxMenux#-installation):

```bash
bash -c "$(wget -qLO - https://raw.githubusercontent.com/MacRimi/ProxMenux/main/install_proxmenux.sh)"
```

ProxMenux Monitor, el panel web, se instala junto con él.

**Comprobalo:** abrí `http://192.168.1.10:8008` en el navegador. Tiene que aparecer el panel. Si te pide crear un usuario y una contraseña, hacelo.

### Paso 2. Crear un token de solo lectura

Un token es una clave larga para un programa. Se puede anular sin cambiar tu contraseña.

1. En el panel, entrá a **Administración → Seguridad**.
2. Buscá **Tokens API** y tocá **Generar nuevo token**.
3. De nombre poné, por ejemplo, `widget-kde`.
4. En los permisos elegí **Solo lectura**.
5. Copiá el token. Empieza con `eyJ` y se muestra **una sola vez**.

El widget rechaza los tokens de administrador: con uno de esos se podría apagar el servidor desde tu PC.

### Paso 3. Instalar el widget

En tu PC:

```bash
cd ~/widgets-kde-homelab/proxmenux
bash instalar.sh
```

**Comprobalo:** la terminal muestra una línea por pantalla, como `Pantalla 0: agregado`, y en la barra aparece una pastilla naranja que dice **Configurar**.

El instalador la agrega en **todas las pantallas**, junto a la bandeja del sistema. Para sacarla de una, clic derecho en la pastilla y **Eliminar**.

### Paso 4. Conectarlo con tu servidor

1. Hacé clic en la pastilla y tocá el botón **Configurar**.
2. Escribí la dirección de tu Proxmox. Por ejemplo, `192.168.1.10`. Si no ponés puerto, usa el 8008.
3. Pegá el token.

![El widget sin configurar](capturas/proxmenux-configurar.png)

El widget prueba la conexión antes de guardar. Si preferís la terminal, el comando es `bash instalar.sh configurar`.

Si tenés ProxMenux detrás de HTTPS, escribí la dirección completa: `https://proxmenux.ejemplo.com`. El certificado tiene que ser uno que tu sistema reconozca.

### Paso 5. Comprobar que funciona

- La pastilla muestra cuántos equipos están en marcha, por ejemplo **12/12**.
- Al hacer clic aparece la lista de tus VM y contenedores.
- En **Copias y avisos**, el botón **Probar aviso** muestra una notificación.

Si algo no coincide, mirá [Si algo no anda](#si-algo-no-anda).

## Usar el widget de ProxMenux

### Qué dice la pastilla

![La pastilla en cada situación](capturas/proxmenux-barra.png)

| Color | Texto | Qué pasa |
| --- | --- | --- |
| Verde | En marcha | Todo encendido y con las copias al día |
| Azul | Copiando 109 | Hay una copia en curso. El número es el ID del equipo |
| Rojo | Falló copia 109 | La última copia de ese equipo terminó con error |
| Rojo | Falta copia | Pasó el horario de una copia y no hay archivo |
| Naranja | 1 detenido | Hay un equipo apagado |
| Naranja | Configurar | Falta la dirección o el token, o el token venció |
| Gris | Sin conexión | No hay una lectura reciente |

### Los avisos

Se eligen en la solapa **Copias y avisos**:

| Casilla | De fábrica | Cuándo aparece |
| --- | --- | --- |
| Cuando termina una copia programada | Sí | Al terminar bien, con el tamaño y la duración |
| Si una copia falla | Sí | Al terminar con error, con el motivo. Incluye las hechas a mano |
| Si no se hizo a horario | Sí | Una hora y media después del horario, si no hay archivo |
| Cuando empieza | No | Al comenzar |
| También las hechas a mano | No | Suma las manuales a los avisos de comienzo y final |

Los horarios se leen solos: los de las tareas de copia de Proxmox y los programados en ProxMenux. **Probar aviso** manda una notificación de ejemplo.

<details>
<summary>Así se ve angosto</summary>

![Lista en tarjetas](capturas/proxmenux-angosto.png)

</details>

---

## Widget de la UPS

Vienen dos, que se instalan juntos:

- **UPS en la barra:** una pastilla con la tensión que cambia de color. Al hacer clic se abre el tablero.
- **Monitoreo de la UPS:** el tablero completo para poner en el escritorio.

### Qué hace

- **Dice en palabras cómo está todo** y si tenés que hacer algo.
- **Muestra el camino de la energía**: de la calle a la UPS y a tus equipos.
- **Durante un corte**, la pastilla late y dice cuánta batería queda y para cuántos minutos alcanza.
- **Registra los cortes de luz**: cuántos hubo, cuánto duraron y cómo terminó cada uno.
- **Grafica** tensión, batería, autonomía y uso, de una hora a 30 días.
- **Avisa por tensión solo si se mantiene** fuera de lo normal, no por un pico de segundos.
- **Se adapta al tamaño**, desde una tarjeta chica hasta la pantalla completa.

![El tablero durante un corte simulado](capturas/ups-corte.png)

### Cómo funciona

```text
UPS ──USB──> NUT ──> exportador ──> Prometheus ──> Grafana <── widget en tu PC
                                        │              ▲
                                        └─> registro ──┘

└ lo ponés vos ┘     └────── viene en ups/servidor ──────┘     └ instalar.sh ┘
```

**¿Por qué hace falta un servidor?** Porque tu PC se apaga. El servidor queda siempre encendido, anota todos los cortes y guarda 30 días de historial. El widget se lo pide cada 10 segundos.

| Contenedor | Imagen | Para qué |
| --- | --- | --- |
| `exportador` | `druggeri/nut_exporter:3.3.0` | Lee la UPS desde NUT |
| `prometheus` | `prom/prometheus:v2.53.3` | Guarda las mediciones y calcula las alertas |
| `registro` | `python:3.13-alpine` | Anota cada corte con su hora exacta |
| `grafana` | `grafana/grafana:13.4.1` | Reúne todo y se lo entrega al widget. También sirve como tablero web |
| `simulador` | `python:3.13-alpine` | UPS de mentira. Solo arranca en la demostración |

**¿Ya tenés un Grafana?** El widget no funciona con uno cualquiera: necesita las fuentes de datos, las reglas y el tablero de `ups/servidor`. Lo más simple es levantar el que viene incluido, en otro puerto si hace falta.

## Instalar el widget de la UPS

Tiene dos partes:

- **Parte A, en el servidor:** pasos 1 a 7. Levanta los contenedores con Docker.
- **Parte B, en tu PC:** pasos 8 a 10. Instala el widget.

¿Solo querés ver cómo queda? Seguí [Probarlo sin tener una UPS](#probarlo-sin-tener-una-ups).

### Parte A: el servidor

#### Paso 1. Comprobar que NUT lee tu UPS

En la máquina que tiene la UPS conectada por USB:

```bash
upsc -l
```

Muestra el **nombre** de tu UPS, por ejemplo `ups`. Anotalo: se usa en el paso 5. Ahora pedile los datos con ese nombre:

```bash
upsc ups
```

Tienen que aparecer líneas como estas:

```text
battery.charge: 100
input.voltage: 228.0
ups.status: OL
```

`OL` significa que hay luz. **Si esto no funciona, no sigas:** primero hay que configurar NUT. Está explicado en mi [guía de Proxmox, UPS y NUT](https://github.com/LoboViejo79/proxmox-ups-nut-homelab-guide).

#### Paso 2. Permitir que NUT se consulte por la red

De fábrica, NUT solo responde a su propia máquina. **Si NUT ya apaga tu servidor durante un corte, hacé una copia de los dos archivos antes de tocarlos.**

En `/etc/nut/nut.conf`:

```text
MODE=netserver
```

En `/etc/nut/upsd.conf` van las dos direcciones **del propio servidor NUT**, no la de la máquina con Docker:

```text
LISTEN 127.0.0.1 3493
LISTEN 192.168.1.10 3493
```

La primera línea es importante: sin ella, el apagado automático de ese servidor puede dejar de comunicarse con NUT.

Como `root`, reiniciá el servicio y comprobá que sigue leyendo la UPS:

```bash
systemctl restart nut-server
systemctl status nut-server
upsc ups
```

Si usás un firewall, permití el puerto **3493 TCP solo desde la máquina con Docker**. En el de Proxmox, en **tu nodo → Firewall → Agregar**:

| Campo | Valor de ejemplo |
| --- | --- |
| Dirección | `in` |
| Acción | `ACCEPT` |
| Protocolo | `tcp` |
| Origen | `192.168.1.30` |
| Puerto de destino | `3493` |

#### Paso 3. Tener una máquina con Docker

Puede ser cualquier Linux que quede siempre encendido: una VM, un contenedor LXC, una mini PC o el mismo servidor donde está NUT.

**Si usás Proxmox**, lo más simple es una VM con Debian. Como punto de partida orientativo: 2 núcleos, 2 GB de RAM y 16 GB de disco. También puede ser un LXC sin privilegios, activando **nesting** y **keyctl** en **Opciones → Características**, o desde el servidor (con `120` como ID del contenedor):

```bash
pct set 120 --features nesting=1,keyctl=1
pct reboot 120
```

**Si todavía no tiene Docker**, seguí la [guía oficial](https://docs.docker.com/engine/install/) para tu distribución. En Debian o Ubuntu, el camino corto es el script de Docker:

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
```

**Comprobalo:**

```bash
docker --version
docker compose version
```

Los dos tienen que responder con un número de versión. Si más adelante algún comando `docker` dice `permission denied`, ponele `sudo` adelante.

Comprobá también que esa máquina llega a NUT:

```bash
timeout 3 bash -c '</dev/tcp/192.168.1.10/3493' && echo "Llega a NUT" || echo "No llega"
```

Si dice `No llega`, revisá el paso 2.

#### Paso 4. Descargar los archivos en esa máquina

Es el mismo repositorio que descargaste en tu PC. Acá se usa la carpeta `ups/servidor`:

```bash
sudo apt install git python3      # en Debian o Ubuntu
cd ~
git clone https://github.com/LoboViejo79/widgets-kde-homelab.git
cd widgets-kde-homelab/ups/servidor
```

#### Paso 5. Completar la configuración

Son dos archivos.

**El primero es `.env`**, con las contraseñas y direcciones:

```bash
cp env.ejemplo .env
nano .env
```

Ejemplo completo:

```bash
GRAFANA_CLAVE=UnaClaveLargaQueInventes2027
NUT_SERVIDOR=192.168.1.10
NUT_PUERTO=3493
GRAFANA_PUERTO=3000
TZ=America/Argentina/Buenos_Aires
```

| Línea | Qué poner |
| --- | --- |
| `GRAFANA_CLAVE` | Una contraseña nueva, para el usuario `admin` de Grafana. Usá solo letras y números: los símbolos como `$` o `#` pueden leerse mal |
| `NUT_SERVIDOR` | La IP del servidor NUT. Si NUT está en esta misma máquina, poné igual su IP de red, **no `localhost`** |
| `NUT_PUERTO` | Dejalo en 3493, salvo que lo hayas cambiado en NUT |
| `GRAFANA_PUERTO` | Cambialo solo si el 3000 ya está ocupado |
| `TZ` | Tu zona horaria, según la columna «TZ identifier» de [esta lista](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones) |

En `nano`, se guarda con **Ctrl+O** y **Enter**, y se sale con **Ctrl+X**.

**El segundo es `ajustes.json`**, con los datos de tu UPS:

```bash
nano ajustes.json
```

Ejemplo para una UPS llamada `ups` en un país con 220 V:

```json
{
  "titulo": "Monitoreo de la UPS",
  "nombre_ups": "ups",
  "tension_nominal": 220,
  "tolerancia_pct": 10,
  "frecuencia_nominal": 50,
  "apagado_automatico": false,
  "autonomia_medida": null
}
```

Para un país con 120 V y 60 Hz cambian estas dos líneas:

```json
  "tension_nominal": 120,
  "frecuencia_nominal": 60,
```

`nombre_ups` tiene que ser **exactamente** el que mostró `upsc -l`. El resto está en [Ajustes](#ajustes).

#### Paso 6. Levantar los contenedores

```bash
python3 generar_tablero.py
python3 generar_reglas.py
docker compose up -d
```

Los dos primeros comandos preparan el tablero y las alertas con tus ajustes. El último descarga las imágenes y las pone en marcha. La primera vez tarda unos minutos.

**Comprobalo:**

```bash
docker compose ps
```

Tienen que figurar cuatro servicios con estado `Up`: `exportador`, `prometheus`, `registro` y `grafana`. Después abrí `http://192.168.1.30:3000` en el navegador y entrá con el usuario `admin` y tu `GRAFANA_CLAVE`. El tablero tiene que mostrar la tensión de tu UPS.

Los contenedores vuelven a arrancar solos al reiniciar la máquina, si el servicio de Docker está habilitado.

#### Paso 7. Crear un usuario que solo pueda mirar

El widget no debería usar la cuenta `admin`. En Grafana:

1. Andá a **Administración → Usuarios y acceso → Usuarios**.
2. Tocá **Nuevo usuario**.
3. Completá, por ejemplo, el nombre `ups-viewer`, el usuario `ups-viewer` y una contraseña distinta de la de `admin`.
4. Guardalo y revisá que su rol sea **Viewer**. Es el que viene de fábrica.

### Parte B: tu PC

Antes tenés que haber [preparado tu PC](#preparar-tu-pc).

#### Paso 8. Traer el tablero, solo si cambiaste los ajustes

**Si dejaste `ajustes.json` como vino, o solo cambiaste `nombre_ups`, salteá este paso.**

El widget toma los textos y los límites de tensión del archivo que generaste en el paso 6. Copialo del servidor a tu PC, cambiando `usuario` por el tuyo en esa máquina:

```bash
cd ~/widgets-kde-homelab
scp usuario@192.168.1.30:widgets-kde-homelab/ups/servidor/grafana/dashboards/ups.json ups/servidor/grafana/dashboards/ups.json
```

Si Docker corre en tu propia PC y usás la misma carpeta, el archivo ya está en su lugar.

#### Paso 9. Instalar el widget

```bash
cd ~/widgets-kde-homelab/ups
bash instalar.sh
```

La primera vez hace tres preguntas. Entre corchetes aparece lo que usa si apretás **Enter** sin escribir nada:

```text
Dirección de Grafana [http://localhost:3000]: 192.168.1.30:3000
Usuario de Grafana [ups-viewer]: ups-viewer
Contraseña (no se ve al escribir):
```

La contraseña es la de `ups-viewer`, del paso 7. **No se ve mientras la escribís**: es normal. El instalador la prueba antes de guardarla.

¿Querés uno solo de los dos widgets? `bash instalar.sh barra` o `bash instalar.sh escritorio`.

#### Paso 10. Comprobar que funciona

- La terminal termina con `Datos: conexión correcta`.
- En la barra de cada pantalla aparece una pastilla verde con la tensión, por ejemplo **228 V · Normal**.
- Al hacer clic se abre el tablero.

Para poner también el tablero en el escritorio: clic derecho en el fondo → **Añadir o gestionar elementos gráficos** → buscá **Monitoreo de la UPS** y arrastralo.

### Probarlo sin tener una UPS

Viene una UPS simulada que hace un corte cada 12 minutos. No hace falta NUT, y podés correrla en tu propia PC si tiene Docker:

```bash
cd ~/widgets-kde-homelab/ups/servidor
cp env.ejemplo .env
nano .env                                 # escribí solo GRAFANA_CLAVE
docker compose --profile demo up -d
```

Después seguí desde el [paso 7](#paso-7-crear-un-usuario-que-solo-pueda-mirar). Si corre en tu PC, la dirección de Grafana es `http://localhost:3000`.

**Para pasar de la simulación a tu UPS real**, borrá primero el historial de prueba y después seguí desde el paso 1:

```bash
docker compose --profile demo down -v
```

> **Atención:** `down -v` borra todo el historial guardado. No lo uses con tu UPS real, salvo que quieras empezar de cero.

## Usar el widget de la UPS

### Qué dice la pastilla

![La pastilla en cada situación](capturas/ups-barra.png)

| Color | Qué muestra | Qué pasa |
| --- | --- | --- |
| Verde | Tensión y «Normal» | Hay luz y todo está bien |
| Azul | Tensión y carga | Volvió la luz y la batería se está cargando |
| Amarillo | «▲ Alta» o «▼ Baja» | La tensión se mantiene fuera de lo normal |
| Amarillo | «Revisar» | La UPS avisa algo: cambio de batería, sobrecarga o derivación |
| Naranja, latiendo | Batería y minutos | No hay luz |
| Rojo, latiendo | «Agotándose» | Queda muy poca batería |
| Gris | «Sin datos» o «Sin conexión» | No se pudo leer la UPS |

### Ajustes

Están en [`ups/servidor/ajustes.json`](ups/servidor/ajustes.json). El widget y el tablero web usan los mismos.

| Ajuste | Qué es |
| --- | --- |
| `titulo` | Título del tablero y del widget |
| `nombre_ups` | Nombre de la UPS en NUT |
| `tension_nominal` | 220, 230, 120… según tu país |
| `tolerancia_pct` | Cuánto puede variar la tensión antes de avisar |
| `frecuencia_nominal` | 50 o 60 Hz |
| `apagado_automatico` | `true` solo si ya configuraste y probaste que NUT apague el servidor. Cambia los textos; **no apaga nada** |
| `autonomia_medida` | Minutos medidos en un corte real, o `null` |

Después de cambiarlos, en la máquina con Docker:

```bash
cd ~/widgets-kde-homelab/ups/servidor
python3 generar_tablero.py
python3 generar_reglas.py
docker compose restart
```

Y en tu PC, repetí los pasos [8](#paso-8-traer-el-tablero-solo-si-cambiaste-los-ajustes) y [9](#paso-9-instalar-el-widget). Después cerrá la sesión y volvé a entrar.

Si lo que cambiaste fue `.env`, en vez de `restart` usá `docker compose up -d`. La contraseña de `admin` es la excepción: `GRAFANA_CLAVE` solo vale para el primer arranque, y después se cambia desde Grafana.

**Medí tu autonomía.** Con `null`, el widget muestra los minutos que declara la UPS, que pueden ser muy optimistas. Cuando tengas un corte medido, cargá puntos `[carga %, minutos que faltaban]`. Por ejemplo, con números inventados: `[[20, 0], [50, 6], [100, 25]]`.

### Las otras pestañas

En la barra, el tablero toma los colores de tu tema. En el escritorio usa una paleta oscura propia y podés elegir la opacidad del fondo. Algunos textos cambian según tus ajustes: por ejemplo, si el servidor se apaga solo o si mediste la autonomía.

**Cortes de luz:** cuántos hubo, cuánto duraron y cómo terminó cada uno.

![Pestaña Cortes de luz](capturas/ups-cortes.png)

**Gráficos:** tensión, batería, autonomía y uso en el período elegido.

![Pestaña Gráficos](capturas/ups-graficos.png)

<details>
<summary>Técnico y Ayuda</summary>

![Pestaña Técnico](capturas/ups-tecnico.png)

![Pestaña Ayuda](capturas/ups-ayuda.png)

</details>

---

## Actualizar y desinstalar

Cada carpeta (`proxmenux` y `ups`) tiene su `instalar.sh`:

| Orden | Qué hace |
| --- | --- |
| `bash instalar.sh` | Instala o actualiza |
| `bash instalar.sh barras` | Agrega la pastilla donde falte, por ejemplo al sumar un monitor |
| `bash instalar.sh configurar` | Cambia la dirección, el usuario, la contraseña o el token |
| `bash instalar.sh quitar` | Desinstala y borra lo guardado, credencial incluida |

**Después de actualizar, cerrá la sesión y volvé a entrar.** Plasma guarda en memoria la versión anterior.

Al desinstalar, revocá también el token en ProxMenux o borrá el usuario en Grafana. Los contenedores de la UPS se quitan aparte, con `docker compose down` en `ups/servidor`. Sumá `-v` si también querés borrar el historial.

## Seguridad y privacidad

- Los widgets se conectan **únicamente** a la dirección que configurás. No envían estadísticas ni datos a nadie.
- Las credenciales quedan en KWallet. No se escriben en archivos ni aparecen en la línea de órdenes.
- Si el servidor redirige a otra dirección, el widget no le manda la credencial.
- Con una credencial rechazada, dejan de insistir para que el servidor no te bloquee.

Qué se guarda en tu PC:

| Dónde | Qué tiene |
| --- | --- |
| KWallet | El token de ProxMenux y la contraseña de Grafana |
| `~/.config/io.github.loboviejo79.*.json` | Las direcciones, el usuario de Grafana y tus preferencias |
| `~/.local/state/io.github.loboviejo79.proxmenux.json` | Qué avisos ya salieron, para no repetirlos |
| `/run/user/TU-ID/io.github.loboviejo79.proxmenux/` | La última lectura. Se borra al apagar la PC |

**Con HTTP, la credencial viaja sin cifrar por tu red**, igual que cuando entrás desde el navegador. Por eso tiene que ser de solo lectura. No publiques ProxMenux ni Grafana en internet así: usá una VPN o un proxy con HTTPS.

El widget de la UPS acepta HTTPS con una autoridad certificante propia. Si escribís una dirección `https://`, el configurador te pide el archivo de tu CA.

**Si hacés un fork:** no subas tu `.env`. El `.gitignore` ya lo excluye, junto con los certificados y las claves.

## Si algo no anda

| Lo que ves | Qué hacer |
| --- | --- |
| `Falta kpackagetool6`, `secret-tool`… al instalar | Instalá los paquetes de [Preparar tu PC](#paso-2-instalar-los-programas-necesarios) |
| «KWallet no respondió» | Abrí la cartera con tu contraseña. El widget vuelve a probar solo |
| La pastilla no aparece | `bash instalar.sh barras`. Solo la agrega en barras que tengan bandeja del sistema; en otra, añadila a mano |
| Actualicé y se ve igual | Cerrá la sesión y volvé a entrar |
| **ProxMenux:** «rechazó el token» | Venció o lo revocaste. Generá otro y tocá **Configurar** |
| **ProxMenux:** «Sin conexión» | Abrí `http://IP-DE-TU-PROXMOX:8008`. Si no carga, en Proxmox mirá `systemctl status proxmenux-monitor` |
| **ProxMenux:** una VM muestra Disco 0 % | Es normal: Proxmox no ve el disco de una VM por dentro |
| **UPS:** «Grafana rechazó el usuario o la contraseña» | Ejecutá `bash instalar.sh configurar` y después tocá **⟳** en el widget |
| **UPS:** «No hay conexión con Grafana» | Comprobá que la dirección abra en el navegador y, en el servidor, `docker compose ps` |
| **UPS:** «Sin datos de la UPS» | Revisá `NUT_SERVIDOR` en `.env` y `nombre_ups` en `ajustes.json`. En el servidor, mirá `docker compose logs exportador` |
| **UPS:** `docker compose up` dice «Falta GRAFANA_CLAVE» | No creaste `.env` o le falta la contraseña. Repetí el [paso 5](#paso-5-completar-la-configuración) |
| **UPS:** el puerto 3000 ya está en uso | Cambiá `GRAFANA_PUERTO` en `.env`, por ejemplo a 3001, y usá ese número en la dirección |
| **UPS:** un panel dice «Sin datos» | Tu UPS no informa ese dato. El consumo en kWh siempre aparece vacío: necesita un medidor aparte |

Para ver el error exacto, ejecutá el lector a mano. No muestra la credencial, pero sí direcciones y nombres de tus equipos: revisá la salida antes de compartirla.

```bash
python3 proxmenux/paquete/contents/code/proxmenux_datos.py leer
python3 ~/.local/share/plasma/plasmoids/io.github.loboviejo79.ups.barra/contents/code/ups_datos.py
```

## Estructura y pruebas

```text
proxmenux/
  instalar.sh        instala, configura y quita
  paquete/           el widget (QML) y su lector de datos (Python)
  pruebas/           pruebas con un ProxMenux simulado
ups/
  instalar.sh
  paquete/           widget de escritorio y lector de datos
  barra/             lo propio del widget de la barra
  pruebas/
  servidor/          contenedores, tablero, alertas y UPS simulada
capturas/
```

Las pruebas no usan la red, KWallet ni tus preferencias:

```bash
python3 proxmenux/pruebas/probar_datos.py
python3 ups/pruebas/probar_datos.py
```

## Qué se probó

- Fedora 45 con KDE Plasma 6.8.4.
- ProxMenux 1.3.0. Esta edición, con la dirección configurable, se probó contra un ProxMenux simulado.
- Grafana 13.4.1, Prometheus 2.53.3, nut_exporter 3.3.0 y el complemento `frser-sqlite-datasource` 4.1.3. El Compose se probó con Podman y la UPS simulada.

En otras distribuciones debería funcionar, pero no está comprobado. Si lo usás en Arch, Debian u otra, contame cómo te fue en **Issues**.

Límites conocidos:

- La interfaz está solo en español.
- El widget de la UPS maneja una sola UPS y necesita Grafana 13 o posterior.
- El de ProxMenux muestra un solo servidor.

## Licencia y créditos

[GPL-3.0-or-later](LICENSE). Podés usarlo, modificarlo y compartirlo con la misma licencia.

Proyecto de [LoboViejo79](https://github.com/LoboViejo79). No es un producto oficial de ProxMenux, Proxmox, Grafana, NUT ni KDE. Gracias a [ProxMenux](https://github.com/MacRimi/ProxMenux), [Network UPS Tools](https://networkupstools.org/), [nut_exporter](https://github.com/DRuggeri/nut_exporter), [Grafana](https://grafana.com/) y [Prometheus](https://prometheus.io/).
