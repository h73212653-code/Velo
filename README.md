# Velo

Un fork minimalista de **Brave (`brave-core`)** para Linux enfocado en **bajo consumo de RAM**, privacidad y rapidez: conserva **Chromium + Brave Shields** (bloqueador de anuncios y rastreadores) y elimina en compilación todo lo demás.

## Descarga rápida (Linux x86_64)

Descarga el **AppImage** desde la sección de [Releases](https://github.com/h73212653-code/Velo/releases):

```bash
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

---

## Qué incluye y qué se elimina

- **Se mantiene**:
  - Motor **Chromium** + **Brave Shields** (`adblock-rust`).
  - Perfil independiente en `~/.config/Velo/Velo-Browser`.
  - Soporte nativo para CSS personalizado en `~/.config/Velo/userContent.css` (páginas web e internas `chrome://*`).
- **Eliminado en compilación**:
  - **Crypto / Web3**: Brave Wallet, Rewards/BAT y Brave Ads.
  - **IA y extras**: Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback Machine, Containers y Stats Updater.
  - **Telemetría y avisos**: P3A, reportes de uso y avisos de actualización desactivados por defecto.

---

## Bajo consumo de RAM (política opcional)

Para activar *Memory Saver* y desactivar procesos en segundo plano y precarga de red a nivel de sistema:

```bash
sudo install -Dm644 policies/velo-low-ram.json /etc/brave/policies/managed/velo-low-ram.json
```

---

## CSS personalizado (`userContent.css`)

Puedes crear `~/.config/Velo/userContent.css` con tus propias reglas CSS y Velo las inyectará automáticamente al cargar páginas web y páginas internas (sin procesos ni extensiones extra).

---

## Compilar desde el código fuente (Linux)

Requisitos: `git`, `node`, `pnpm`, `python3`, `libcurl-gnutls` (en Arch Linux) y al menos **80 GB** libres en disco (y **24+ GB** entre RAM + swap para el enlazado).

```bash
./scripts/init.sh
./scripts/build-local.sh
./scripts/package-appimage.sh
```

El binario compilado queda en `src/out/Release/velo` y el AppImage en `dist/Velo-x86_64.AppImage`.

---

## Créditos

Basado en [Brave](https://github.com/brave/brave-core) y [Chromium](https://www.chromium.org/).
