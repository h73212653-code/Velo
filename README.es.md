<div align="center">

<img src="branding/icons/product_logo_128.png" alt="Velo" width="120" />

# Velo

**Chromium + Brave Shields. Nada innecesario.**

Un navegador mínimo y centrado en la privacidad para Linux.

`sin monedero` · `sin recompensas` · `sin Brave Ads` · `sin extras de IA` · `sin telemetría del proyecto`

[![release](https://img.shields.io/github/v/release/h73212653-code/Velo?style=flat-square&color=06B6D4&label=release)](https://github.com/h73212653-code/Velo/releases)
[![packages](https://img.shields.io/github/actions/workflow/status/h73212653-code/Velo/packages.yml?style=flat-square&label=deb%20%26%20rpm)](https://github.com/h73212653-code/Velo/actions/workflows/packages.yml)
![linux](https://img.shields.io/badge/Linux-x86__64-0F172A?style=flat-square)
![chromium](https://img.shields.io/badge/Chromium-160-3B82F6?style=flat-square)
![license](https://img.shields.io/badge/license-MPL--2.0-06B6D4?style=flat-square)

[Instalar](#instalar) · [Documentación](#documentación) · [Datos verificados](#datos-verificados-100) ·
[Preguntas](#preguntas-frecuentes) · [Hoja de ruta](#hoja-de-ruta) · [English](README.md)

</div>

![Velo 1.0 mostrando la página de la release](docs/screenshots/velo-release.png)

<p align="center"><sub>Velo 1.0 en Arch Linux (Wayland) · Chromium 160 · Brave Shields · una pestaña · sin extensiones</sub></p>

---

## ¿Qué es Velo?

Velo es un navegador mínimo construido sobre `brave-core`. Conserva el motor
Chromium y Brave Shields, y elimina el resto: monedero, recompensas, Brave Ads,
Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback Machine, Containers
y el actualizador de estadísticas. No están escondidos en un ajuste: no están en
el binario.

No es un motor nuevo ni un fork con su propio modelo de seguridad. Cada release
se compila desde un commit concreto de `brave-core`, así que las correcciones de
Chromium llegan con la base.

## ¿Por qué otro navegador?

Brave es un buen navegador envuelto en muchas cosas que la mayoría nunca pidió.
Todo eso viaja en el binario y ejecuta código, aunque esté desactivado.

Velo conserva las dos piezas que importan —el motor y el bloqueador— y quita el
ecosistema alrededor. Menos superficie, menos procesos y un navegador que se
aparta del camino.

## Características principales

| | |
| :--- | :--- |
| **Chromium** | Compatibilidad web, extensiones y el renderizador de siempre. |
| **Brave Shields** | El motor real `adblock-rust`, con EasyList, EasyPrivacy, filtros de uBlock y Brave Unbreak. |
| **Superficie mínima** | Sin monedero, sin recompensas, sin Brave Ads, sin extras de IA, sin servicios del fabricante. |
| **Perfil separado** | `~/.config/Velo/`, aislado de Brave y Chrome. |
| **Tu CSS** | `~/.config/Velo/userContent.css`, releído en cada carga. |
| **Tres formatos** | AppImage, `.deb` y `.rpm` desde una sola compilación. |

## Instalar

Linux x86_64. Elige el formato que encaje con tu sistema. Los nombres de los
assets son estables, así que estos enlaces siguen funcionando entre releases.

### AppImage

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/Velo-x86_64.AppImage.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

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

Los paquetes **no están firmados** todavía: el checksum prueba integridad, no
autoría. No hay autoactualizador ni repositorio de distribución, así que una
release nueva se instala a mano. La guía completa —verificación, desinstalación,
FUSE, las librerías `t64` de Ubuntu, openSUSE— está en
[docs/installation.md](docs/installation.md) (en inglés).

## Estado actual

- **1.0.0**, compilado desde Brave `1.103.27` / Chromium `160.1.103.0`.
- Compilado **localmente por el mantenedor**. La CI valida el empaquetado y los
  parches; un workflow aparte instala y prueba los assets publicados. La
  compilación completa de Chromium necesita un runner con 80+ GB y no es algo que
  un runner alojado pueda hacer. Ver
  [build.md](docs/build.md#ci-and-runners) (en inglés).
- **Sin autoactualización.** Solo se soporta la última release; ver
  [maintenance.md](docs/maintenance.md).
- **Artefactos sin firma.** Solo checksums; ver [security.md](docs/security.md).

## Limitaciones

- **Sin Widevine / DRM**, así que Netflix, Spotify y servicios similares no
  reproducen contenido protegido de serie.
- **Sin sincronización en la nube** ni cuenta de Velo.
- **Sin actualizaciones automáticas** ni repositorio APT/DNF todavía.
- **El AppImage no tiene el respaldo del sandbox setuid.** Depende de los
  user namespaces no privilegiados; ver [sandbox.md](docs/sandbox.md).
- **Solo Linux x86_64.** Windows llegará después, cuando el proceso de Linux sea
  rutinario.
- **Sin resultados de rendimiento publicados.** La metodología existe; los
  números no. Ver [benchmarks.md](docs/benchmarks.md).

## Datos verificados (1.0.0)

| **39** | **3/3** | **31** | **671** | **160** |
| :---: | :---: | :---: | :---: | :---: |
| parches comprobados contra el pin | URLs de anuncios de terceros bloqueadas, control cargado | librerías de runtime, comparadas con `DT_NEEDED` | archivos y enlaces idénticos en el `.deb` y el `.rpm` | base de Chromium |

La descarga es de **268 MB** para el AppImage y **212 MB** para cada paquete,
unos **810 MB** instalados. Son comprobaciones, no resultados comparativos de
rendimiento. No hay ninguna afirmación publicada de RAM o CPU hasta que
[benchmarks.md](docs/benchmarks.md) tenga números medidos. Los comandos detrás de
cada fila están en [release-gates.md](docs/release-gates.md) (en inglés).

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
| [Benchmarks](docs/benchmarks.md) | Método y reglas de comparación; resultados cuando se midan. |
| [Compilación](docs/build.md) | Requisitos, parches, GN, empaquetado, runners. |
| [Release gates](docs/release-gates.md) | El comando detrás de cada afirmación de la release. |
| [Hoja de ruta](docs/roadmap.md) | Lo que viene y lo que deliberadamente no se planea. |

La documentación técnica está en inglés.

## Hoja de ruta

| Versión | Objetivo |
| :--- | :--- |
| **1.1** | Firma, AUR, distribución, verificación de releases |
| **1.2** | Benchmarks medidos, con método y muestras crudas |
| **1.3** | Documentación, contribuciones, plantillas de issue y PR |
| **Futuro** | Windows, si el proceso de Linux sigue siendo sostenible |

El plan detallado, con un "Hecho cuando" para cada punto, está en
[docs/roadmap.md](docs/roadmap.md).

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

Licencia: [MPL-2.0](LICENSE). *Less. But better.*
