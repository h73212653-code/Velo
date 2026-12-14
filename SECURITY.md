# Política de Seguridad

## Versiones soportadas

| Versión | Soportada |
| :--- | :--- |
| Última release (`v1.0.x`) | Sí |
| Releases anteriores | No |

Velo sigue el canal estable de Chromium. Las correcciones llegan al mover el pin
de `brave-core` y publicar una release nueva. Los plazos objetivo —14 días para
una corrección de seguridad estable, 7 si se está explotando activamente— están
en [`docs/maintenance.md`](docs/maintenance.md). Son objetivos, no garantías.

## Reportar una vulnerabilidad

No abras un Issue público. Usa **GitHub Security Advisories**:
**Security → Advisories → Report a vulnerability**.

Si el fallo está en Chromium o en Brave Shields, repórtalo también upstream; el
arreglo llega al actualizar la base. Para problemas específicos del overlay de
Velo (scripts, parches, empaquetado, inyección de `userContent.css`), el advisory
privado es el canal correcto.

## Verificación de descargas

Cada release incluye un `.sha256` por asset, y `checksums.txt` está firmado **sin
clave con Sigstore**. La firma la produce el workflow `sign-release` con su
identidad OIDC de GitHub; no hay ninguna clave privada en el repositorio. El
asset `checksums.txt.bundle` contiene la firma, el certificado y la prueba del
log de transparencia.

Instala [cosign](https://github.com/sigstore/cosign/releases) y verifica antes de
ejecutar:

```bash
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/checksums.txt
curl -fLO https://github.com/h73212653-code/Velo/releases/latest/download/checksums.txt.bundle
cosign verify-blob \
  --bundle checksums.txt.bundle \
  --certificate-identity-regexp '^https://github\.com/h73212653-code/Velo/\.github/workflows/sign-release\.yml@refs/(heads/main|tags/v[0-9]+\.[0-9]+\.[0-9]+)$' \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com \
  checksums.txt
```

Después comprueba el asset que hayas descargado contra los checksums firmados:

```bash
sha256sum -c checksums.txt --ignore-missing
```

1.0.0 se firmó desde `main` antes de que el workflow existiera en el tag. Las
releases siguientes se firman desde su tag, así que el certificado indica
`refs/tags/vX.Y.Z`. La expresión regular acepta ambas formas.

La firma prueba que los checksums los firmó el workflow de release de este
repositorio y que los assets coinciden con ellos. **No** prueba que el binario se
compilara desde el código público: la procedencia de compilación es otra
afirmación y todavía no se hace. Si comprometieran la página de una release, no
podrían sustituir un asset sin invalidar esta firma.

## Actualizaciones

Velo no se autoactualiza y todavía no está en un repositorio de distribución.
Instalar una release nueva es manual. Un navegador viejo es una decisión de
seguridad, así que se dice claramente: solo se soporta la última versión. Ver
[`docs/maintenance.md`](docs/maintenance.md).

## Sandbox

Los paquetes `.deb` y `.rpm` instalan `chrome-sandbox` setuid root como respaldo;
el AppImage depende solo de user namespaces. Detalles y limitaciones en
[`docs/sandbox.md`](docs/sandbox.md).

## Más información

- [`docs/security.md`](docs/security.md) — versión en inglés, con el mismo contenido.
- [`docs/privacy.md`](docs/privacy.md) — qué conexiones hace el navegador.
- [`docs/release-gates.md`](docs/release-gates.md) — qué prueba cada release.
