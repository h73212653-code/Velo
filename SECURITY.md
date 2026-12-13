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

Cada release incluye un `.sha256` por asset. Los nombres son estables:

```bash
sha256sum -c velo_amd64.deb.sha256
sha256sum -c velo_x86_64.rpm.sha256
sha256sum -c Velo-x86_64.AppImage.sha256
```

Los paquetes **no están firmados** todavía: el checksum prueba integridad, no
autoría. Una página de release comprometida podría sustituir el archivo y su
checksum. La firma criptográfica está en
[#2](https://github.com/h73212653-code/Velo/issues/2). Si eso te importa, compila
desde el código fuente o usa una distribución que aporte su propia firma.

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
