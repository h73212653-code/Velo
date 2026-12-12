# Política de Seguridad

## Versiones soportadas

| Versión | Soportada |
| :--- | :--- |
| `v1.0.x` (última release) | Sí |

## Reportar una vulnerabilidad

Si encuentras un fallo de seguridad en **Velo** (especialmente en los scripts de overlay, empaquetado o en la inyección de `userContent.css`), por favor **no abras un Issue público**.

Repórtalo de forma privada a través de **GitHub Security Advisories** en este repositorio:
- Pestaña **Security** → **Advisories** → **Report a vulnerability**.

Para vulnerabilidades del motor **Chromium** o de **Brave Shields**, también se aplican los parches oficiales de seguridad de upstream al actualizar la base de `brave-core`.

## Verificación de descargas

Cada release incluye un archivo `.sha256` para verificar la integridad del AppImage antes de ejecutarlo:

```bash
sha256sum -c Velo-x86_64.AppImage.sha256
```
