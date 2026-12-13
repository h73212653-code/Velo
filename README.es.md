<div align="center">

<img src="branding/icons/product_logo_128.png" alt="Velo" width="120" />

# Velo

**Chromium + Brave Shields. Nada más.**

Un navegador rápido, silencioso y de bajo consumo para Linux.

`sin criptomonedas` · `sin IA` · `sin anuncios` · `sin telemetría` · `sin upsells`

[![versión](https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release)](https://github.com/h73212653-code/Velo/releases)
[![paquetes](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/packages.yml?style=flat-square&label=deb%20%26%20rpm)](https://github.com/h73212653-code/Velo/actions/workflows/packages.yml)
[![compilación](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/build-linux.yml?style=flat-square&label=build)](https://github.com/h73212653-code/Velo/actions/workflows/build-linux.yml)
![linux](https://img.shields.io/badge/Linux-x86__64-0F172A?style=flat-square)
![chromium](https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square)
![licencia](https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square)

[Instalación](#instalación) · [Bloqueo de anuncios](#bloqueo-de-anuncios) ·
[CSS propio](#css-propio) · [Compilar](#compilar-desde-el-código-fuente) ·
[Seguridad](#seguridad) · [Preguntas frecuentes](#preguntas-frecuentes) ·
[Hoja de ruta](docs/roadmap.md) · [English](README.md)

</div>

![Velo 1.0 mostrando la página de la release](docs/screenshots/velo-release.png)

<p align="center"><sub>Velo 1.0 en Arch Linux (Wayland) · Chromium 160 · Brave Shields · una pestaña · sin extensiones</sub></p>

---

## El resumen rápido

| | |
| :--- | :--- |
| **Bloqueo de anuncios** | Brave Shields: el motor `adblock-rust` de verdad, el de Brave, alimentado con EasyList, EasyPrivacy, los filtros de uBlock y Brave Unbreak, incluidos en el paquete para que funcione antes de descargar nada. |
| **Lo que falta** | Wallet, BAT y recompensas, Brave Ads, Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback, Containers y el actualizador de estadísticas: fuera en tiempo de compilación, no escondidos en un ajuste. |
| **Dónde vive** | `~/.config/Velo/`, aislado de Brave y de Chrome. Nada compartido, nada migrado mientras duermes. |
| **Tu CSS** | `~/.config/Velo/userContent.css`, releído en cada carga de página. Sin extensiones, sin reiniciar, sin proceso extra. |
| **Tres formas de instalar** | Un AppImage portable, un `.deb` para Debian y Ubuntu y un `.rpm` para Fedora y openSUSE. El mismo navegador, el mismo runtime, una sola compilación. |
| **Lo que no es** | Ni un motor nuevo ni un fork con su propio modelo de seguridad: cada release se construye desde un commit fijado de `brave-core`, así que los arreglos de Chromium llegan con la base. |

---

## ¿Otro navegador más?

Brave es un navegador muy bueno envuelto en un montón de cosas que la mayoría de
la gente nunca pidió: una wallet, un programa de recompensas, sus propios
anuncios, un asistente de IA, una VPN, un feed de noticias, una criptomoneda. Todo
eso viaja en el binario, ejecuta código y ocupa memoria — aunque apagues cada una
de esas funciones en Ajustes.

**Velo se queda con las dos piezas que de verdad importan** — el motor Chromium y
**Brave Shields** — y compila el resto fuera. Lo que queda abre, navega, bloquea
anuncios y se aparta del camino: menos procesos, menos trabajo en segundo plano,
sin ventanas de cripto, sin popups de boletines, sin avisos de «actualiza ahora».

### ¿Es Velo para ti?

**Encaja si…**

- quieres compatibilidad con Chromium y un bloqueo de anuncios real sin un panel de cripto;
- tu portátil tiene 4–8 GB de RAM y prefieres menos servicios en segundo plano;
- te gusta tocar CSS, auditar listas de procesos o usar un navegador previsible;
- quieres un AppImage que puedes borrar sin dejar nada atrás — o un `.deb` /
  `.rpm` que se instala como un paquete normal.

**Mejor busca otra cosa si…**

- necesitas DRM de Netflix o Spotify desde el primer minuto (Widevine no viene incluido);
- dependes de la sincronización en la nube o de un canal de actualizaciones de un proveedor;
- estás en Windows, macOS o ARM;
- quieres un navegador que se actualice solo y con un equipo de soporte detrás.

---

## Instalación

**Linux x86_64, GTK3 y NSS** — las bibliotecas que cualquier escritorio ya tiene.
Elige la forma que encaje con cómo instala software tu sistema:

| Formato | Para quién | Instalar | Actualizar | Desinstalar |
| :--- | :--- | :--- | :--- | :--- |
| **AppImage** | cualquier Linux, sin root, sin rastro | `chmod +x` y ejecutar | sustituir el archivo | borrar el archivo |
| **`.deb`** | Debian, Ubuntu, Linux Mint, Zorin | `sudo apt install ./velo_*.deb` | instalar el archivo nuevo a mano hasta que Velo esté en un repositorio | `sudo dpkg -r velo` |
| **`.rpm`** | Fedora, RHEL, openSUSE, Rocky | `sudo dnf install ./velo-*.x86_64.rpm` | instalar el archivo nuevo a mano hasta que Velo esté en un repositorio | `sudo dnf remove velo` |

Cada archivo tiene su `.sha256` al lado en
[Releases](https://github.com/h73212653-code/Velo/releases). Compruébalo una vez:

```bash
sha256sum -c Velo-x86_64.AppImage.sha256
```

### AppImage (recomendado)

```bash
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

> [!TIP]
> Si el AppImage se queja de FUSE 2 — pasa en Ubuntu reciente — instala
> `libfuse2` / `libfuse2t64`, o ejecútalo sin FUSE:
> `./Velo-x86_64.AppImage --appimage-extract-and-run`

¿Lo quieres en el menú de aplicaciones? Esto instala el AppImage para tu usuario,
añade el comando `velo` en `~/.local/bin`, el icono y una entrada `.desktop` con
las rutas correctas (y comprueba la suma cuando el `.sha256` está al lado del
archivo):

```bash
curl -LO https://raw.githubusercontent.com/h73212653-code/Velo/main/scripts/install.sh
bash install.sh ./Velo-x86_64.AppImage
```

¿Prefieres interfaz gráfica? **Gearlever** o **AppImageLauncher** hacen lo mismo.

### Debian y Ubuntu (`.deb`)

```bash
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/velo_1.0.0_amd64.deb
sha256sum -c velo_1.0.0_amd64.deb.sha256   # descarga también el .sha256
sudo apt install ./velo_1.0.0_amd64.deb    # dpkg -i también vale; apt trae las dependencias
velo
```

El paquete instala el navegador en `/opt/velo`, deja un pequeño *wrapper* POSIX en
`/usr/bin/velo` y registra la entrada de escritorio, siete tamaños de icono, el
metainfo de AppStream (para que GNOME Software y el Discoverer de KDE puedan
mostrar Velo) y las licencias. `dpkg -V velo` comprueba cada archivo instalado
contra las sumas que lleva el propio paquete.

> [!NOTE]
> Ubuntu 24.04 renombró varias bibliotecas a variantes `t64`
> (`libasound2t64`, `libcups2t64`, …). Esas siguen proporcionando los nombres
> clásicos, así que el mismo `.deb` resuelve en Debian 12, Ubuntu 22.04 y Ubuntu
> 24.04.

### Fedora, RHEL y openSUSE (`.rpm`)

```bash
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/velo-1.0.0-1.x86_64.rpm
sha256sum -c velo-1.0.0-1.x86_64.rpm.sha256
sudo dnf install ./velo-1.0.0-1.x86_64.rpm   # o: sudo rpm -Uvh ./velo-*.x86_64.rpm
rpm -V velo
velo
```

El RPM pide sus bibliotecas como requisitos de archivo — `libnss3.so()(64bit)`,
`libgbm.so.1()(64bit)`, etc. — de modo que cada distribución las resuelve con sus
propios paquetes en vez de fiarse de una lista fija de nombres. Todo lo demás es
idéntico al `.deb`.

> [!TIP]
> ¿Compilas los paquetes tú mismo? `scripts/package-linux.sh` los escribe a partir
> de una compilación real, y con `--fake` empaqueta un payload de prueba en un
> segundo: así los instala y los retira la integración continua con las
> herramientas de cada distribución. Mira
> [Compilar desde el código fuente](#compilar-desde-el-código-fuente).

### Actualizar y quitar

Velo no se actualiza solo. Con el AppImage, descarga el archivo nuevo y
sustituye el viejo (o vuelve a ejecutar `install.sh`). Con los paquetes, tu
gestor de paquetes lo hará cuando Velo esté en algún repositorio; hasta entonces,
se instala la release nueva a mano. En ambos casos el perfil se conserva.

```bash
# AppImage instalado con install.sh
rm -f ~/.local/share/velo/Velo.AppImage ~/.local/bin/velo \
      ~/.local/share/applications/velo.desktop \
      ~/.local/share/icons/hicolor/256x256/apps/velo.png
rmdir ~/.local/share/velo 2>/dev/null || true

# Paquetes
sudo dpkg -r velo        # o: sudo apt remove velo
sudo dnf remove velo     # o: sudo rpm -e velo

# Opcional: perfil, marcadores y ajustes
rm -rf ~/.config/Velo
```

## Primera vez

Velo arranca con un perfil limpio y aislado en `~/.config/Velo/` (su estado
interno vive en `Velo-Browser-Development/`, que es lo usan Shields y tus
ajustes). Cuatro cosas que conviene saber:

- **Ponlo como navegador predeterminado** si quieres que los enlaces de otras
  aplicaciones aterricen aquí: el aviso de primer arranque o
  *Ajustes → Navegador predeterminado*.
- **Las extensiones** se instalan desde la Chrome Web Store, igual que en Brave.
- **Widevine no viene incluido**, así que Netflix o Spotify web pueden no
  reproducir contenido protegido. El vídeo normal, YouTube y los streams HTML5
  funcionan.
- **Sin cuenta y sin sincronización.** Los marcadores se exportan e importan; que
  el navegador sea local es parte del diseño.

## Bloqueo de anuncios

Shields funciona desde la primera carga, sin descargas y sin cuenta. Velo lleva
copias de cuatro listas de filtros junto al binario — **EasyList, EasyPrivacy, los
filtros de uBlock Origin y Brave Unbreak** — y las carga en el motor de bloqueo
mientras arranca el perfil.

Esas listas se siembran como suscripciones normales, así que el navegador las
mantiene frescas por su cuenta: la primera actualización va unos segundos después
de arrancar y luego respeta la caducidad que cada lista pide, normalmente diaria.
Todo vive en tu perfil. Las reglas propias y las URLs de listas que añadas
funcionan como en Brave.

Velo, a propósito, no baja listas del servidor de componentes de Brave: ese
servicio responde 403 a las compilaciones sin clave de servicios de Brave, y los
binarios compilados en casa no la tienen. Las listas incluidas más las
suscripciones públicas son la alternativa; si una actualización falla, el bloqueo
sigue con la copia que ya tienes.

La promesa se comprueba, no se afirma. [`scripts/smoke-test.sh`](scripts/smoke-test.sh)
levanta un servidor local diminuto, carga una página de prueba sin pantalla y
verifica que tres URLs de terceros bien conocidas quedan bloqueadas mientras una
URL de control sí carga:

```console
[ok] all 3 third-party ad URLs blocked after 1 probe round(s)
```

Ejecútalo contra cualquier compilación — el AppImage, el binario directo o el
perfil que usas de verdad (`VELO_SMOKE_PROFILE=…`, con Velo cerrado).

## Bajo consumo

Velo ya viene sin los servicios en segundo plano de Brave, sin predicción de red y
sin modo en segundo plano. Para una política de sistema completa, instala el JSON
incluido:

```bash
sudo install -Dm644 policies/velo-low-ram.json /etc/brave/policies/managed/velo-low-ram.json
```

Activa *Memory Saver*, deja el modo en segundo plano apagado y apaga los servicios
específicos de Brave que en Velo ya no existen.

> [!WARNING]
> La RAM depende de pestañas, extensiones y webs. Si quieres números de *tu*
> máquina, mídelos con [`scripts/bench-ram.sh`](scripts/bench-ram.sh)
> ([docs/benchmarks.md](docs/benchmarks.md)) en vez de fiarte de una captura —
> incluidas las de esta página.

## CSS propio

```bash
mkdir -p ~/.config/Velo
$EDITOR ~/.config/Velo/userContent.css
```

Una selección más calmada, barras de scroll finas, sin desplazamiento suave:

```css
::selection {
  background: #06b6d4;
  color: #001018;
}

* {
  scrollbar-width: thin;
}

html {
  scroll-behavior: auto !important;
}
```

Cada carga de página vuelve a leer el archivo, así que puedes iterar sin reiniciar.
Una web con Content-Security-Policy estricta puede ignorar los estilos inyectados.
Hay más recetas en [`examples/userContent.css`](examples/userContent.css).

## Compilar desde el código fuente

**Requisitos:** Linux x86_64, `git`, `node` 26 (brave-core declara
`devEngines.runtime >=26.13.1 <27` y pnpm lo exige), `pnpm`, `python3`,
`libcurl-gnutls` en Arch, **80+ GB** de disco libre y **24+ GB** de RAM más swap
para enlazar.

Este repositorio es la **capa de compilación**, no una copia de Chromium: banderas
de GN, imagen de marca, parches y scripts de empaquetado. El navegador se compila
desde las fuentes de upstream.

```bash
git clone https://github.com/h73212653-code/Velo.git
cd Velo
./scripts/init.sh            # brave-core + Chromium (tarda, ~100 GB)
./scripts/build-local.sh     # aplica los parches, compila Release
./scripts/package-appimage.sh
./scripts/package-linux.sh   # .deb y .rpm del mismo árbol
./scripts/smoke-test.sh      # prueba sin pantalla de que Shields bloquea
```

[`config/brave-core.ref`](config/brave-core.ref) fija el commit exacto con el que
se hizo la release actual (Brave 1.103.27 / Chromium 160). Prueba otra base con
`BRAVE_CORE_REF=<tag-o-commit> ./scripts/init.sh`.

### Los parches tienen que seguir encajando

Velo no tiene una rama propia de brave-core. Cada cambio es un fragmento exacto
de upstream más su reemplazo, y los aplica [`scripts/apply-velo.py`](scripts/apply-velo.py)
— lo que significa que un fragmento que dejó de coincidir habría fallado *en
silencio*, y la release que descargaste se habría compilado desde un navegador sin
parchear.

[`scripts/check-patches.py`](scripts/check-patches.py) es la compuerta:

```bash
./scripts/check-patches.py            # cada fragmento contra las fuentes fijadas
./scripts/check-patches.py --replay   # reconstruye el árbol en un cajón de arena
```

```console
[info] checked 39 patches against the pinned checkouts
  clean    39
[ok] every patch applies to the pinned sources
```

`--replay` reproduce el árbol parcheado completo a partir de un checkout inmaculado
más la serie de parches de upstream y lo compara byte a byte con el árbol de
trabajo, así que «clean» no puede significar «coincide con un archivo que nadie
recompiló». La integración continua ejecuta esa comprobación en cada release.

### Empaquetar, y cómo se comprueba

```bash
./scripts/package-linux.sh --check-deps   # config/runtime-libs vs. DT_NEEDED
./scripts/package-linux.sh                # dist/velo_*_amd64.deb + .rpm + .sha256
./scripts/package-linux.sh --fake         # payload de prueba, para CI
```

Los dos contenedores los escribe [`scripts/mk-package.py`](scripts/mk-package.py)
solo con la biblioteca estándar de Python, porque la máquina que hace una release
suele ser una caja Arch sin `dpkg` ni `rpm`. Y como un contenedor escrito a mano no
merece confianza, [`.github/workflows/packages.yml`](.github/workflows/packages.yml)
abre, instala, comprueba y retira cada formato con las herramientas de su propia
distribución: `dpkg-deb`, `apt`, `dpkg -V` y `dpkg -r` en un contenedor Debian 12,
y `rpm -qpl`, `rpm2cpio | cpio`, `dnf install`, `rpm -V` y `rpm -e` en Fedora 43
—con Fedora 45 (rpm 6) ejecutando de forma informativa, para que un rpm nuevo avise
del formato sin bloquear una release.

Al `.rpm` se le exige una medición, no una lista de expectativas: el trabajo
descarga el paquete `hello` que la propia release de Fedora construyó con su rpm y
exige que el paquete de Velo consiga todos los veredictos de digest que consigue
ese. Hoy son `Header SHA256 digest: OK` y `Payload SHA256 digest: OK`, y nada de lo
que `rpm -K -v` quiera quejarse.

[`scripts/compare-payloads.py`](scripts/compare-payloads.py) cierra la otra
distancia: abre el `data.tar.xz` del `.deb` y el payload del `.rpm` por separado y
exige las mismas rutas, tipos, modos, dueños, tamaños y SHA-256 para cada archivo y
enlace de ambos, así que «el mismo navegador en dos contenedores» es una prueba y
no una frase.

El flujo de compilación instala el `.deb` real, ejecuta `dpkg -V`, valida la entrada
de escritorio y ejecuta la prueba de anuncios contra el navegador ya instalado. El
trabajo del AppImage vuelve a extraer su propia salida y compara tamaños antes de
publicarla, porque un `/tmp` lleno una vez produjo una imagen de archivos de cero
bytes mientras el empaquetador salía con 0.

`config/runtime-libs` es el contrato de dependencias. El script lo compara con las
entradas `DT_NEEDED` del binario compilado, así que una dependencia nueva de
enlaceado no puede colarse en un paquete sin que alguien se dé cuenta.

## Seguridad

- Velo usa el sandbox de Chromium (`velo_sandbox`, setuid root en los paquetes) y
  el motor Shields de Brave.
- La telemetría está apagada por defecto y el actualizador de estadísticas de
  Brave no está compilado dentro.
- El bloqueo de anuncios empieza con las listas incluidas y luego las refresca
  desde las URLs de sus propios autores. Los datos de revocación de certificados y
  otros componentes de Chromium se actualizan como siempre.
- Los archivos de la release se construyen desde las fuentes públicas de este
  repositorio, y cada uno lleva su `.sha256`.
- Velo **no** se actualiza solo. Si necesitas una cadencia de parches garantizada,
  usa Brave o Chromium de upstream hasta que Velo tenga compilaciones automáticas.

¿Encontraste una vulnerabilidad? Sigue [SECURITY.md](SECURITY.md) en lugar de abrir
un issue público.

## Números que podemos defender

Todo esto se midió en la máquina que hizo la release, y puedes reproducirlo. Los
tamaños son aproximados; `bench-ram.sh` imprime la memoria de *tu* máquina.

| | |
| :--- | :--- |
| Parches en la capa | 39, todos comprobados contra las fuentes fijadas |
| Base fijada | Brave 1.103.27 / Chromium 160.1.103.0 |
| Descarga, AppImage | ~268 MB |
| Descarga, `.deb` y `.rpm` | ~212 MB cada uno, ~810 MB instalados |
| Mismo payload en ambos contenedores | rutas, modos y SHA-256 comparados por `scripts/compare-payloads.py` en la CI |
| Bibliotecas de runtime requeridas | 31, verificadas contra `DT_NEEDED` |
| Prueba de bloqueo | 3/3 URLs de anuncios de terceros bloqueadas, la URL de control cargó |
| Instalación del `.deb` | instalado, `dpkg -V` limpio, entrada de escritorio válida y retirado — Debian 12 |
| Digests del `.rpm` | los mismos veredictos de `rpm -K -v` que el `hello` propio de Fedora — Fedora 43 |

## Preguntas frecuentes

**¿Velo tiene algo con Brave?**
No. Es una capa de compilación independiente sobre `brave-core`. Brave, Brave
Shields y el logo de Brave son marcas de Brave Software, y Velo no está respaldado
por ellos.

**¿Bloquea los anuncios de YouTube?**
El mismo motor Shields que Brave, alimentado con EasyList, EasyPrivacy, los
filtros de uBlock y Brave Unbreak en lugar de las listas privadas del servidor de
componentes de Brave. Los anuncios de vídeo y la mayoría de las capas emergentes
desaparecen; alguna tarjeta promocional puede colarse donde la lista propia de
Brave la habría parado. Un bloqueo agresivo puede romper webs — para eso están el
panel de Shields y las reglas propias.

**¿Y eso no se consigue desactivando los extras de Brave en Ajustes?**
Un ajuste esconde la interfaz; el código y sus servicios siguen viajando y
siguen ejecutándose. Velo quita wallet, anuncios, recompensas e IA en tiempo de
compilación, así que nunca arrancan. Los avisos de actualización también están
parcheados.

**¿Acepta extensiones de Chrome?**
Sí, desde la Chrome Web Store, heredado de Chromium.

**¿Es más ligero que Firefox?**
Motores distintos, compromisos distintos. Velo recorta los servicios de Brave;
Firefox también es eficiente con pocas pestañas. Mide los dos con
[`scripts/bench-ram.sh`](scripts/bench-ram.sh) en tu máquina en vez de fiarte de
una tabla que encontraste en internet.

**¿El `.deb` está firmado, y por qué `apt install ./…`?**
Los paquetes los compila la CI pública del proyecto, no una distribución, así que
no llevan la clave de ninguna distribución: se instalan con
`apt install ./…` / `dnf install ./…` (o `rpm -Uvh`), que es como se instalan en
todas partes los paquetes compilados por uno mismo. Cada uno viene con su
`.sha256`, y `dpkg -V velo` / `rpm -V velo` comprueban después los archivos
instalados.

**¿Cómo sé que el `.deb` y el `.rpm` son el mismo navegador?**
Porque la CI los compara en vez de fiarse del script que los escribió:
[`scripts/compare-payloads.py`](scripts/compare-payloads.py) abre cada contenedor
con un lector distinto y exige las mismas rutas, modos y SHA-256 para cada archivo
de ambos. Los dos directorios difieren a propósito —el tar de dpkg lista cada
directorio padre y rpm los crea al instalar— y nada más difiere.

**¿Velo se actualiza con alguna cadencia?**
No. La base está fijada en [`config/brave-core.ref`](config/brave-core.ref), y una
release significa mover esa fijación, recompilar y dejar que la CI verifique el
resultado. Es deliberado: la alternativa es un servicio de actualizaciones y una
infraestructura de firma, que Velo todavía no tiene. Suscríbete a las releases si
quieres saber cuándo se mueve la fijación.

**¿Por qué el perfil se llama `Velo-Browser-Development`?**
Porque el nombre de producto del navegador es *Velo Browser* y la compilación no
es «oficial» en el sentido de Chromium: ese directorio es donde vive el estado del
perfil, mientras que `~/.config/Velo/` es donde Velo busca `userContent.css` y sus
listas incluidas.

**¿Windows, macOS, ARM?**
Hoy no: solo Linux x86_64. ARM64 y otras plataformas son posibles pero no se han
probado.

**¿Por qué «Velo»?**
Atajo de *velocity*. Y lo bastante corto para escribirlo.

**¿Puedo ayudar?**
Sí — pruébalo, cuenta lo que se rompe y mantén el alcance pequeño.
[CONTRIBUTING.md](CONTRIBUTING.md).

## Hoja de ruta

El plan completo, con el porqué y qué contaría como terminado en cada punto, está
en [`docs/roadmap.md`](docs/roadmap.md). La versión corta:

- **1.1** — descarga más pequeña (recortar `locales/`), artefactos firmados, AUR
  `velo-bin` y Flatpak para que instalar y actualizar sea un comando.
- **1.2** — benchmarks de memoria publicados, medidos en hardware declarado, con el
  método en `docs/benchmarks.md`; nada inventado en la tabla.
- **1.3** — `CHANGELOG.md`, plantilla de pull request y GitHub Discussions, para no
  tener que leerse el repositorio entero antes de contribuir.

Windows no está en esa lista: necesita una segunda cadena de compilación completa y
un certificado de firma, y debería llegar después de unos artefactos que se puedan
verificar y actualizar.

## Créditos

Construido sobre [Brave](https://github.com/brave/brave-core) y
[Chromium](https://www.chromium.org/). Bloqueo de anuncios por
[`adblock-rust`](https://github.com/brave/adblock-rust). Listas de filtros de los
proyectos EasyList y uBlock. Velo es un proyecto independiente y no está afiliado
ni respaldado por Brave Software.

Licencia [Mozilla Public License 2.0](LICENSE).

---

<p align="center">
  Si Velo te ahorra algo de RAM, una <strong>★</strong> ayuda a que más gente lo encuentre.
</p>
