<div align="center">
  <img src="branding/icons/product_logo_128.png" alt="Velo Logo" width="112" />
  <h1>Velo</h1>
  <p><strong>Navegador web ultraligero para Linux basado en Chromium + Brave Shields</strong></p>
  <p>Sin criptomonedas · Sin IA · Sin telemetría · Enfocado en bajo consumo de RAM</p>

  <p>
    <a href="https://github.com/h73212653-code/Velo/releases">
      <img src="https://img.shields.io/github/v/release/h73212653-code/Velo?style=for-the-badge&color=06B6D4&label=Descargar%20AppImage" alt="Release" />
    </a>
    <img src="https://img.shields.io/badge/Platform-Linux%20x86__64-0F172A?style=for-the-badge" alt="Linux x86_64" />
    <img src="https://img.shields.io/badge/Engine-Chromium%20%2B%20Rust-3B82F6?style=for-the-badge" alt="Chromium + Rust" />
  </p>
</div>

---

## ¿Qué es Velo?

**Velo** nace de una idea directa: quedarse únicamente con lo mejor de Brave (**Brave Shields** en Rust para bloquear anuncios y rastreadores) sobre la base de **Chromium** (C++), eliminando en compilación todo lo que añade peso, procesos en segundo plano o consumo extra de memoria.

> *Nota sobre el repositorio:* GitHub muestra Python/Shell en la barra de lenguajes porque este repositorio contiene únicamente el **overlay** de configuración y empaquetado. El navegador final se compila en **C++** (Chromium) y **Rust** (`adblock-rust`).

---

## Descarga rápida (Linux x86_64)

Descarga el **AppImage** desde [Releases](https://github.com/h73212653-code/Velo/releases):

```bash
chmod +x Velo-x86_64.AppImage
./Velo-x86_64.AppImage
```

---

## Qué se mantiene vs. qué se elimina

| Se mantiene | Eliminado en compilación |
| :--- | :--- |
| Motor **Chromium** | **Crypto / Web3** (Wallet, Rewards/BAT, Ads) |
| **Brave Shields** (`adblock-rust`) | **Leo AI** y servicios extra (News, Talk, VPN, Tor) |
| Perfil aislado (`~/.config/Velo/Velo-Browser`) | **Playlist, Speedreader, Wayback, Containers** |
| CSS personalizado (`~/.config/Velo/userContent.css`) | **Telemetría / P3A / Stats** y avisos de actualización |

---

## Bajo consumo de RAM (política opcional)

Para activar *Memory Saver* y desactivar procesos en segundo plano y precarga de red a nivel de sistema:

```bash
sudo install -Dm644 policies/velo-low-ram.json /etc/brave/policies/managed/velo-low-ram.json
```

---

## CSS personalizado (`userContent.css`)

Crea `~/.config/Velo/userContent.css` con tus propias reglas CSS y Velo las inyectará automáticamente al cargar páginas web y páginas internas (`chrome://*`), sin extensiones ni consumo extra de RAM.

---

## Compilar desde el código fuente

Requisitos: `git`, `node`, `pnpm`, `python3`, `libcurl-gnutls` (en Arch Linux), **80+ GB** libres en disco y **24+ GB** entre RAM y swap para el enlazado.

```bash
./scripts/init.sh
./scripts/build-local.sh
./scripts/package-appimage.sh
```

---

## Créditos

Basado en [Brave](https://github.com/brave/brave-core) y [Chromium](https://www.chromium.org/).
