<div align="center">
  <img src="branding/icons/product_logo_128.png" alt="Velo" width="112" />
  <h1>Velo</h1>
  <p><strong>Chromium + Brave Shields. Nada más.</strong></p>
  <p>Un navegador rápido, silencioso y de bajo consumo para Linux.<br/>
  Sin criptomonedas · Sin IA · Sin anuncios · Sin telemetría · Sin upsells</p>

  <p>
    <a href="https://github.com/h73212653-code/Velo/releases">
      <img src="https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release" alt="Última versión" />
    </a>
    <img src="https://img.shields.io/badge/platform-Linux%20x86__64-0F172A?style=flat-square" alt="Linux x86_64" />
    <img src="https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square" alt="Chromium 160" />
    <img src="https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square" alt="MPL-2.0" />
  </p>

  <p>
    <a href="#instalación">Instalar</a> ·
    <a href="#css-personalizado">CSS propio</a> ·
    <a href="#compilar-desde-el-código-fuente">Compilar</a> ·
    <a href="README.md">English</a>
  </p>
</div>

![Velo 1.0 mostrando la página de la release](docs/screenshots/velo-release.png)

<p align="center"><sub>Velo 1.0 en Arch Linux (Wayland). Chromium 160, Brave Shields, una pestaña y sin extensiones.</sub></p>

---

## ¿Por qué otro navegador?

Brave es un gran navegador envuelto en muchas cosas que la mayoría nunca pidió: un
monedero, un programa de recompensas, sus propios anuncios, un asistente de IA, una
VPN, un lector de noticias y un token. Todo eso viaja en el binario, ejecuta código y
consume memoria.

**Velo conserva las dos piezas que de verdad importan** — el motor Chromium y **Brave
Shields** (`adblock-rust`) — y elimina el resto en compilación. No es un motor nuevo
ni un fork con su propio modelo de seguridad: cada versión se compila desde un commit
concreto de `brave-core`, así que los parches de seguridad de Chromium llegan con la
base.

El resultado es un navegador con menos procesos, menos trabajo en segundo plano, sin
avisos de cripto, sin popups de newsletter y sin «actualiza ahora». Se abre, navega,
bloquea anuncios y se aparta del camino.

## Qué incluye

| Función | Qué hace |
| :--- | :--- |
| **Brave Shields** | El motor real: anuncios, rastreadores, fingerprinting y mejora a HTTPS mediante `adblock-rust`. El mismo que usa Brave. |
| **Sin bloat** | Wallet, BAT/Rewards, Brave Ads, Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback Machine, Containers y el actualizador de estadísticas se eliminan al compilar. |
| **Bajo consumo** | Sin modo en segundo plano, sin predicción de red y con *Memory Saver* disponible como política de sistema. Menos servicios que un Brave de serie. |
| **Tu CSS** | Deja un `userContent.css` en el perfil y reestiliza cualquier web: sin extensión, sin reiniciar y sin procesos extra. |
| **Perfil aislado** | Vive en `~/.config/Velo/`, separado de Brave y Chrome. No comparte ni migra nada a tus espaldas. |
| **Portable** | Un único AppImage. Sin instalar, sin root y sin cazar dependencias. |

### ¿Es Velo para ti?

**Encaja si…**

- quieres compatibilidad con Chromium y bloqueo real sin un panel de criptomonedas;
- tienes un portátil con 4–8 GB de RAM y prefieres menos servicios en segundo plano;
- te gusta tocar CSS, revisar procesos o usar un navegador mínimo y predecible;
- prefieres un AppImage portable que se borra sin dejar rastro en el sistema.

**Busca otra cosa si…**

- necesitas DRM de Netflix/Spotify desde el primer arranque;
- dependes de sincronización en la nube o de un canal de actualizaciones del fabricante;
- usas Windows, macOS o ARM;
- quieres un navegador que se actualice solo y tenga un equipo de soporte detrás.

## Cómo funciona

Este repositorio es el **overlay de compilación**, no una copia de Chromium. Contiene
los flags GN, el branding, los parches y el empaquetado. El navegador se compila desde
las fuentes originales:

1. `scripts/init.sh` descarga `brave-core` en un commit concreto y Chromium.
2. `scripts/apply-velo.py` aplica el branding de Velo y los parches de de-bloat.
3. `config/velo.gn` desactiva las funciones que no deben existir.
4. `scripts/package-appimage.sh` genera el AppImage.

Por eso GitHub muestra Python y Shell: el código C++ y Rust está en upstream.

## Instalación

### AppImage (recomendado)

Requiere Linux x86_64, GTK3 y NSS (presentes en cualquier escritorio habitual).

```bash
# Descargar
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -LO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256

# Verificar y ejecutar
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

Si el AppImage se queja de FUSE 2 (habitual en Ubuntu reciente), instala
`libfuse2`/`libfuse2t64` o ejecútalo sin FUSE:

```bash
./Velo-x86_64.AppImage --appimage-extract-and-run
```

### Añadirlo al menú de aplicaciones

```bash
curl -LO https://raw.githubusercontent.com/h73212653-code/Velo/main/scripts/install.sh
bash install.sh ./Velo-x86_64.AppImage
```

El script verifica el checksum (si el `.sha256` está junto al AppImage), lo copia a
`~/.local/share/velo`, añade el comando `velo` en `~/.local/bin`, instala el icono y
crea `velo.desktop` con las rutas correctas. También puedes usar **Gearlever** o
**AppImageLauncher** si prefieres una interfaz.

### Actualizar

Velo no se actualiza solo. Descarga el nuevo AppImage desde
[Releases](https://github.com/h73212653-code/Velo/releases) y sustituye el anterior
(o vuelve a ejecutar `install.sh`). Tu perfil y tus ajustes se conservan.

### Desinstalar

```bash
rm -f ~/.local/share/velo/Velo.AppImage \
      ~/.local/bin/velo \
      ~/.local/share/applications/velo.desktop \
      ~/.local/share/icons/hicolor/256x256/apps/velo.png
rmdir ~/.local/share/velo 2>/dev/null || true
rm -rf ~/.config/Velo   # opcional: borra perfil, marcadores y ajustes
```

## Primer arranque

Velo empieza con un perfil limpio y aislado. Algunas cosas útiles:

- **Predeterminarlo** si quieres que los enlaces de otras apps se abran en Velo
  (aviso del primer arranque o *Ajustes → Navegador predeterminado*).
- **Extensiones** desde la Chrome Web Store, igual que en Brave/Chromium.
- **Widevine/DRM no está incluido**, así que algunos servicios de streaming (Netflix,
  Spotify web) pueden no reproducir contenido protegido de serie.

## Bloqueo de anuncios

Shields funciona de serie, sin descargas ni cuentas. Velo incluye una copia de
cuatro listas de filtros junto al binario —EasyList, EasyPrivacy, las listas de
uBlock Origin y Brave Unbreak— y las carga en el motor de adblock al arrancar el
perfil, así que el bloqueo ya está activo en la primera página que abras.

Esas listas se sembran como suscripciones normales de listas de filtros, así que el
navegador las mantiene al día solo: la primera actualización va unos segundos después
de arrancar y luego respeta la cadencia que pide cada lista (suele ser diaria). Todo
vive en tu perfil, en `~/.config/Velo/Velo-Browser-Development/`. Las reglas propias
y las URLs de listas que añadas funcionan igual que en Brave.

Velo a propósito no baja listas del servidor de componentes de Brave: ese servicio
responde 403 a las compilaciones sin clave de servicios de Brave, y los binarios
compilados por uno mismo no la tienen; las listas incluidas y las suscripciones
públicas son su sustituto. Si una actualización falla, el bloqueo sigue funcionando
con la copia que ya tienes.

## Bajo consumo de RAM

Velo ya viene sin los servicios en segundo plano de Brave. Para una política de
sistema, instala el JSON incluido:

```bash
sudo install -Dm644 policies/velo-low-ram.json /etc/brave/policies/managed/velo-low-ram.json
```

Activa *Memory Saver*, desactiva el modo en segundo plano y la predicción de red, y
apaga los servicios propios de Brave que ya no existen en Velo.

> El consumo real depende de pestañas, extensiones y webs. Si quieres cifras de tu
> máquina, usa [`scripts/bench-ram.sh`](scripts/bench-ram.sh) (ver
> [docs/benchmarks.md](docs/benchmarks.md)) en lugar de fiarte de una captura.

## CSS personalizado

Crea el archivo:

```bash
mkdir -p ~/.config/Velo
$EDITOR ~/.config/Velo/userContent.css
```

Ejemplo: selección más discreta, scrollbars finas y sin desplazamiento suave:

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
Si una web usa una Content-Security-Policy estricta, puede ignorar los estilos
inyectados. Tienes más recetas en [`examples/userContent.css`](examples/userContent.css).

## Compilar desde el código fuente

**Requisitos:** Linux x86_64, `git`, `node` (20+), `pnpm`, `python3`,
`libcurl-gnutls` en Arch, **80+ GB** libres y **24+ GB** entre RAM y swap para el
enlazado.

```bash
git clone https://github.com/h73212653-code/Velo.git
cd Velo
./scripts/init.sh          # clona brave-core + Chromium (largo, ~100 GB)
./scripts/build-local.sh   # aplica parches y compila Release
./scripts/package-appimage.sh
./scripts/smoke-test.sh    # comprueba sin pantalla que Shields bloquea de verdad
```

La compilación está fijada por [`config/brave-core.ref`](config/brave-core.ref) al
commit exacto usado en la versión actual (Brave 1.103.27 / Chromium 160). Puedes
cambiarlo con `BRAVE_CORE_REF=<tag-o-commit> ./scripts/init.sh`.

`smoke-test.sh` no necesita pantalla: levanta un server local pequeño, carga una
página de prueba en modo headless y comprueba que tres URLs publicitarias de
terceros conocidas quedan bloqueadas mientras una URL de control sí carga. Sirve
con cualquier build: `./scripts/smoke-test.sh dist/Velo-x86_64.AppImage` o
`./scripts/smoke-test.sh src/out/Release/velo`.

Para comprobar el perfil que ya usas (cierra Velo antes, dos instancias no pueden
compartir un perfil):

```bash
VELO_SMOKE_PROFILE=~/.config/Velo/Velo-Browser-Development ./scripts/smoke-test.sh
```

Salida: `src/out/Release/velo` y después `dist/Velo-x86_64.AppImage` (unos 267 MB).

### ¿Por qué pesa tanto?

Chromium es enorme. El primer checkout y la primera compilación necesitan tiempo,
disco y RAM; las compilaciones incrementales son mucho más rápidas. `build-local.sh`
limita los trabajos de Ninja para evitar OOM y avisa si tienes menos de 24 GB entre
RAM y swap. Añade swap temporal en NVMe si tu equipo es pequeño.

## Seguridad

- Velo usa el sandbox de Chromium (`velo_sandbox`) y el motor de Shields de Brave.
- La telemetría está desactivada por defecto; el actualizador de estadísticas de Brave
  no se compila.
- El bloqueo de anuncios arranca con las listas de filtros incluidas en el binario y
  luego las actualiza desde las URLs de los propios autores. Los datos de revocación
  de certificados y otros componentes de Chromium siguen actualizándose como siempre.
- Los AppImage llevan checksum. Los binarios se compilan desde las fuentes públicas de
  este repositorio.
- Velo **no se actualiza automáticamente**. Si necesitas una cadencia de parches
  garantizada, usa Brave/Chromium oficial hasta que Velo tenga builds automatizados.

¿Has encontrado una vulnerabilidad? Sigue [SECURITY.md](SECURITY.md) en lugar de abrir
un issue público.

## Preguntas frecuentes

**¿Velo está afiliado a Brave?**
No. Es un overlay de compilación independiente para `brave-core`. Brave, Brave Shields
y el logo de Brave son marcas de Brave Software; Velo no está respaldado por ellos.

**¿Bloquea los anuncios de YouTube?**
El mismo motor de Shields que Brave, alimentado por EasyList, EasyPrivacy, las listas
de uBlock filters y Brave Unbreak en lugar de las componentes privadas de Brave. Los
anuncios en vídeo y la mayoría de las superposiciones desaparecen; puede colarse alguna
tarjeta promocional que la lista propia de Brave sí cortaría. El bloqueo agresivo puede
romper webs.

**¿Por qué no desactivar los extras de Brave en Ajustes?**
Desactivar una opción oculta la interfaz, pero el código y sus servicios siguen ahí.
Velo elimina wallet, anuncios, recompensas e IA en compilación, así que nunca
arrancan. Los avisos de actualización también están parcheados.

**¿Acepta extensiones de Chrome?**
Sí, desde la Chrome Web Store, heredado de Chromium.

**¿Consume menos que Firefox?**
Son motores distintos con compromisos distintos. Velo recorta los servicios de Brave;
Firefox también es muy eficiente con pocas pestañas. Mide ambos con
[`scripts/bench-ram.sh`](scripts/bench-ram.sh) en tu máquina en vez de fiarte de una
tabla que hayas visto por internet.

**¿Funciona la sincronización?**
No hay cuenta ni servicio en la nube de Velo. Exporta/importa marcadores o usa tu
propio sistema; que el navegador sea local es parte de la idea.

**¿Windows, macOS, ARM?**
Hoy no. Solo Linux x86_64. ARM64 y otras plataformas son posibles, pero no están
probadas.

**¿Por qué se llama Velo?**
Por velocidad. Y porque se escribe rápido.

**¿Puedo ayudar?**
Sí: pruébalo, cuenta lo que se rompe y mantén el alcance pequeño. Mira
[CONTRIBUTING.md](CONTRIBUTING.md).

## Hoja de ruta

- [ ] Builds reproducibles en CI con un `brave-core` fijado
- [ ] Tabla de benchmarks de RAM automatizada y publicada con metodología
- [ ] Paquete AUR y Flatpak
- [ ] Experimentos opcionales de ventana translúcida / compositor (estilo Zen)
- [ ] Más ejemplos de `userContent.css`

## Créditos

Construido sobre [Brave](https://github.com/brave/brave-core) y
[Chromium](https://www.chromium.org/). Bloqueo de anuncios por
[`adblock-rust`](https://github.com/brave/adblock-rust). Velo es un proyecto
independiente y no está afiliado ni respaldado por Brave Software.

Licencia [Mozilla Public License 2.0](LICENSE).

---

Si Velo te ahorra algo de RAM, una ⭐ ayuda a que más gente lo encuentre.
