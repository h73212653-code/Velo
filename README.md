# Velo

**Velo** es un fork minimalista de Brave diseñado para conservar únicamente el motor Chromium y **Brave Shields** (bloqueador de anuncios y trackers en Rust), eliminando por completo todo lo relacionado con criptomonedas, IA y servicios extra, y optimizando el consumo de memoria RAM.

## Qué se mantiene y qué se elimina

- **Se mantiene:**
  - Motor Chromium actualizado
  - **Brave Shields** (`adblock-rust`, bloqueo de anuncios, trackers y fingerprinting, HTTPS upgrades)
- **Se elimina en compilación (GN flags):**
  - Brave Wallet / Web3 (`enable_brave_wallet = false`)
  - Brave Rewards / BAT (`enable_brave_rewards = false`)
  - Brave Ads (`enable_brave_ads = false`)
  - Brave Leo AI (`enable_ai_chat = false`)
  - Brave News (`enable_brave_news = false`)
  - Brave Talk (`enable_brave_talk = false`)
  - Brave VPN (`enable_brave_vpn_v1 = false`, `enable_brave_vpn_v2 = false`)
  - Tor (`enable_tor = false`)
  - Playlist, Speedreader, Wayback Machine, Containers y Stats Updater
- **Optimizaciones de RAM:**
  - *Memory Saver* activado por defecto
  - Sin precarga especulativa de páginas ni procesos en segundo plano al cerrar
  - P3A y telemetría desactivados por defecto
  - Símbolos de depuración desactivados (`symbol_level = 0`) en compilación para binarios más ligeros

## Requisitos para compilar

- **Disco:** al menos **80–100 GB libres** (código fuente de Chromium + Brave + `out/Release`).
- **RAM:** mínimo **16 GB de RAM** (con **16–24 GB de swap** recomendado si compilas en local) o **32+ GB** en CI/servidor.

## Uso rápido

1. **Inicializar el código fuente** (descarga `brave-core` y Chromium, ~25–35 GB):
   ```bash
   ./scripts/init.sh
   ```

2. **Aplicar parches y configuración de Velo** (rebranding, flags sin crypto/bloat y ajustes de RAM):
   ```bash
   python3 ./scripts/apply-velo.py
   ```

3. **Compilar en local** (perfil optimizado para equipos con 16 GB de RAM):
   ```bash
   ./scripts/build-local.sh
   ```

4. *(Opcional)* **Compilar en GitHub Actions**: usa el workflow incluido en `.github/workflows/build-linux.yml` desde la pestaña *Actions* (`workflow_dispatch`).
