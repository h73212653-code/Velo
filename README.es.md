<div align="center">

<img src="branding/icons/product_logo_128.png" alt="Velo" width="120" />

# Velo

**Chromium + Brave Shields. Nada más.**

Un navegador mínimo y centrado en la privacidad para Linux.

`sin monedero` · `sin recompensas` · `sin Brave Ads` · `sin extras de IA` · `sin telemetría del proyecto`

[![release](https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release)](https://github.com/h73212653-code/Velo/releases)
[![paquetes](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/packages.yml?style=flat-square&label=deb%20%26%20rpm)](https://github.com/h73212653-code/Velo/actions/workflows/packages.yml)
[![assets verificados](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/verify-release.yml?style=flat-square&label=assets%20verificados)](https://github.com/h73212653-code/Velo/actions/workflows/verify-release.yml)
[![checksums firmados](https://img.shields.io/badge/checksums-Sigstore--signed-06B6D4?style=flat-square)](docs/security.md#downloads)
![linux](https://img.shields.io/badge/Linux-x86__64-0F172A?style=flat-square)
![chromium](https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square)
![licencia](https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square)

[Instalar](#instalar) · [Documentación](#documentación) · [Estado](#estado-actual) ·
[Preguntas](#preguntas-frecuentes) · [Contribuir](#contribuir) · [Hoja de ruta](#hoja-de-ruta) ·
[English](README.md)

</div>

<div align="center">

<img src="docs/screenshots/velo-release.png" alt="Velo 1.0 mostrando la página de la release" width="880" />

<sub>Velo 1.0 en Arch Linux (Wayland) · Chromium 160 · Brave Shields · una pestaña · sin extensiones</sub>

<br /><br />

<a href="https://github.com/h73212653-code/Velo/releases/latest"><b>Descargar la última release</b></a>
· AppImage · deb · rpm · Linux x86_64

</div>

---

## ¿Qué es Velo?

Velo es un navegador Linux hecho de dos piezas: el motor Chromium y Brave
Shields. Todo lo demás que Brave trae alrededor se elimina al compilar: monedero,
recompensas, Brave Ads, Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader,
Wayback Machine, Containers, P3A y el actualizador de estadísticas. No está
escondido en un ajuste: no está en el binario.

No es un motor nuevo ni un fork con su propio modelo de seguridad. Cada release
se compila desde un commit concreto de `brave-core`, así que las correcciones de
Chromium llegan con la base. Los 39 parches son fragmentos exactos de upstream,
comprobados contra ese pin.

## ¿Por qué otro navegador?

Brave es un navegador capaz, pero también trae monedero, recompensas, anuncios,
un asistente de IA, un lector de noticias, una VPN y más. Ese código sigue
viajando en el binario, junto con los servicios que hay detrás.

Velo conserva el motor y el bloqueador y quita el ecosistema. Si quieres Rewards,
Wallet, VPN, Leo o sincronización, usa Brave. Si quieres el navegador sin el
ecosistema, Velo es para ti.

## Características principales

| Lo que incluye | Lo que no incluye |
| :--- | :--- |
| Motor Chromium | Monedero, Rewards, BAT |
| Brave Shields (`adblock-rust`) | Brave Ads |
| Extensiones, Wayland y X11 | Leo AI, News, Talk |
| Perfil separado y `userContent.css` | VPN, Tor, Playlist, Speedreader |
| AppImage, `.deb` y `.rpm` | Wayback Machine, Containers, P3A, actualizador de estadísticas |

## Instalar

Linux x86_64. Los tres formatos son el mismo navegador compilado desde el mismo
árbol; elige el que tu sistema instale de forma nativa. Los nombres de los assets
son estables, así que estos enlaces siguen funcionando entre releases.

Cada release incluye `checksums.txt` y un bundle de Sigstore. Los `.sha256`
comprueban la integridad; la firma ata los checksums al workflow de release de
este repositorio. El comando de verificación está en
[security.md](docs/security.md#downloads).

| Formato | Ideal para | Descarga |
| :--- | :--- | ---: |
| [`Velo-x86_64.AppImage`](https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage) | Cualquier distribución, sin root, sin instalar | 267 MB |
| [`velo_amd64.deb`](https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb) | Debian, Ubuntu, Mint, Pop!_OS | 212 MB |
| [`velo_x86_64.rpm`](https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm) | Fedora, RHEL, openSUSE | 212 MB |

La CI instala y comprueba los paquetes en Debian 12 y Fedora 43; el AppImage se
prueba en Arch Linux (Wayland).

### AppImage

Sin root, sin instalación:

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

¿No tienes FUSE 2? Ejecuta `./Velo-x86_64.AppImage --appimage-extract-and-run`.

El AppImage depende de los user namespaces no privilegiados: una imagen montada
no puede usar el helper setuid. Si tu sistema los bloquea, usa el `.deb` o el
`.rpm` (ver [sandbox.md](docs/sandbox.md)).

### Debian y Ubuntu (`.deb`)

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_amd64.deb.sha256
sha256sum -c velo_amd64.deb.sha256
sudo apt install ./velo_amd64.deb
```

### Fedora, RHEL y openSUSE (`.rpm`)

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/velo_x86_64.rpm.sha256
sha256sum -c velo_x86_64.rpm.sha256
sudo dnf install ./velo_x86_64.rpm
```

Los paquetes instalan en `/opt/velo`, añaden `/usr/bin/velo` y registran la
entrada de escritorio. Los contenedores no están firmados individualmente;
`checksums.txt` sí, así que integridad y origen se comprueban juntos. No hay
autoactualizador ni repositorio de distribución, así que una release nueva se
instala a mano. La guía completa —verificación, desinstalación, FUSE, las
librerías `t64` de Ubuntu, openSUSE— está en
[docs/installation.md](docs/installation.md).

## Estado actual

- **1.0.0**, compilado desde Brave `1.103.27` / Chromium `160.1.103.0`.
- Compilado **localmente por el mantenedor**. La CI valida el empaquetado y los
  parches; un workflow aparte instala y prueba los assets publicados. La
  compilación completa de Chromium necesita un runner con 80+ GB y no es algo que
  un runner alojado pueda hacer. Ver [build.md](docs/build.md#ci-and-runners).
- **Assets publicados verificados.** `verify-release` descarga los archivos de
  esta release, los instala en Debian 12 y Fedora 43, ejecuta `dpkg -V`/`rpm -V`,
  comprueba la entrada de escritorio y el helper del sandbox, prueba el bloqueo y
  los desinstala. Ver el
  [workflow](https://github.com/h73212653-code/Velo/actions/workflows/verify-release.yml).
- **Sin autoactualización.** Solo se soporta la última release; ver
  [maintenance.md](docs/maintenance.md).
- **Checksums firmados.** `checksums.txt` está firmado sin clave con Sigstore, y
  `verify-release` se niega a instalar sin un bundle válido. Ver
  [security.md](docs/security.md#downloads).

### Números verificados

| Comprobación | 1.0.0 |
| :--- | :--- |
| Parches | **39**, todos coinciden con el pin |
| Bloqueo | **3/3** URLs de anuncios de terceros bloqueadas, control cargado |
| Librerías | **31**, comparadas con `DT_NEEDED` |
| Paridad | **671** archivos y enlaces idénticos en `.deb` y `.rpm` |
| Base | **160** de Chromium |

La descarga es de **267 MB** para el AppImage y **212 MB** para cada paquete,
unos **810 MB** instalados. Son comprobaciones, no resultados comparativos de
rendimiento.

### Línea base medida

Cinco pasadas por navegador el 2026-12-14, con pestañas en blanco y la misma
sesión Wayland: Velo usó **327 MB** de PSS con una pestaña y **366 MB** con tres;
Brave `1.103.27` usó **401 MB** y **406 MB**. El número de procesos fue igual (9
y 11). Es una medida de huella en reposo, **no una afirmación de velocidad**; no
se publican cifras de arranque ni de carga de página. Método, hardware,
limitaciones y muestras crudas en
[benchmarks.md](docs/benchmarks.md#results-baseline-2026-12-14) (en inglés). Los
comandos detrás de cada fila verificada están en
[release-gates.md](docs/release-gates.md).

## Limitaciones

- **Sin Widevine / DRM**, así que Netflix, Spotify y servicios similares no
  reproducen contenido protegido de serie.
- **Sin sincronización en la nube** ni cuenta de Velo.
- **Sin actualizaciones automáticas** ni repositorio APT/DNF todavía.
- **El AppImage no tiene el respaldo del sandbox setuid.** Depende de los user
  namespaces no privilegiados; ver [sandbox.md](docs/sandbox.md).
- **Solo Linux x86_64.** Windows está planeado para después de que el proceso de
  releases de Linux sea rutinario.
- **Solo hay una línea base de memoria en reposo.** El arranque, la carga de
  página y las cargas reales todavía no se miden; la comparación de PSS en reposo
  está en [benchmarks.md](docs/benchmarks.md#results-baseline-2026-12-14).

## Preguntas frecuentes

**¿Qué es Velo?**
Un navegador Linux mínimo construido sobre `brave-core`: Chromium más Brave
Shields, sin las cripto, los anuncios, la IA y los servicios de Brave.

**¿Velo está afiliado a Brave?**
No. Es un overlay de compilación independiente. Brave, Brave Shields y Chromium
son proyectos upstream; Velo no está respaldado por ellos.

**¿Velo soporta extensiones de Chrome?**
Sí, las extensiones de Chromium se cargan. Velo no tiene su propia tienda ni una
lista curada.

**¿Velo incluye Widevine o sincronización?**
No. El vídeo con DRM y la sincronización en la nube no están incluidos.

**¿Velo se actualiza solo?**
No. Instala el nuevo asset a mano hasta que exista un repositorio o un remoto de
Flatpak. Solo se soporta la última release.

**¿Qué plataformas soporta?**
Solo Linux x86_64. Windows está planeado después de que el proceso de releases de
Linux sea rutinario; ver la [hoja de ruta](docs/roadmap.md).

## Documentación

| Documento | Qué responde |
| :--- | :--- |
| [Instalación](docs/installation.md) | Cada formato, verificación, actualizaciones, desinstalación. |
| [Mantenimiento](docs/maintenance.md) | Política de actualizaciones, plazos, coste por bump. |
| [Sandbox](docs/sandbox.md) | Qué sandbox usa cada formato y la limitación del AppImage. |
| [Privacidad](docs/privacy.md) | Qué se elimina y qué sigue usando la red. |
| [Seguridad](docs/security.md) | Versiones soportadas, divulgación, firmas. |
| [Benchmarks](docs/benchmarks.md) | Método, primeros resultados y muestras crudas. |
| [Compilación](docs/build.md) | Requisitos, parches, GN, empaquetado, runners. |
| [Release gates](docs/release-gates.md) | El comando detrás de cada afirmación de la release. |
| [Hoja de ruta](docs/roadmap.md) | Lo que viene y lo que deliberadamente no se planea. |

La documentación técnica está en inglés.

## Hoja de ruta

| Versión | Objetivo |
| :--- | :--- |
| **1.1** | AUR, Flatpak, distribución |
| **1.2** | Arranque, CPU y benchmarks con páginas reales |
| **1.3** | Documentación, contribuciones, plantillas de issue y PR |
| **Futuro** | Windows, si el proceso de Linux sigue siendo sostenible |

La verificación de releases ya está en verde para 1.0.0 y los checksums están
firmados; lo que queda de 1.1 es la distribución. El plan detallado, con un
"Hecho cuando" para cada punto, está en [docs/roadmap.md](docs/roadmap.md).

## Contribuir

Los parches son fragmentos exactos de upstream, no una rama. Antes de cambiar
uno, ejecuta:

```bash
python3 scripts/check-patches.py --replay --verbose
```

Lee [CONTRIBUTING.md](CONTRIBUTING.md) para el flujo completo. Para un problema
de seguridad, sigue [SECURITY.md](SECURITY.md) en vez de abrir un issue público.

## Créditos

Construido sobre [Brave](https://github.com/brave/brave-core) y
[Chromium](https://www.chromium.org/), con `adblock-rust` y listas de filtros de
los proyectos EasyList y uBlock. Sin afiliación ni respaldo de Brave Software.

## Licencia

Velo se publica bajo la [Mozilla Public License 2.0](LICENSE). *Less. But better.*
