# Privacy and network connections

Velo removes Brave's data-collecting services, but it still contains Chromium.
This page states what is compiled out, what still talks to the network, and how
to check it yourself. It is a description of the build, not a promise of
anonymity: like any browser, Velo reveals your IP address to the sites you visit.

## Compiled out

These are build flags or patches in [`config/velo.gn`](../config/velo.gn) and
[`scripts/apply-velo.py`](../scripts/apply-velo.py), not settings a user has to
find:

- Brave stats updater (`enable_brave_stats_updater = false`).
- P3A and Brave's stats-reporting preference (patched to `false`).
- Chromium's enterprise reporting component (`enable_reporting = false`).
- Brave Rewards, Brave Ads, Brave Wallet.
- Leo AI, News, Talk, VPN, Tor, Playlist, Speedreader, Wayback Machine,
  Containers.

The crashpad handler binary is present, but Velo configures no crash-upload
endpoint or automatic crash reporting. There is no Velo account, no Velo server
and no Velo telemetry endpoint.

## What still uses the network

| Connection | When | Notes |
| :--- | :--- | :--- |
| The sites you visit | Always | Normal browsing traffic. |
| Filter-list refresh | Periodically after startup | The four default lists are fetched from `easylist.to`, `raw.githubusercontent.com/brave/adblock-lists` and `raw.githubusercontent.com/uBlockOrigin/uAssets`. A bundled copy is used before the first download. |
| Chromium component updates | Periodically | Certificate revocation data and other Chromium components. These go to Chromium's upstream endpoints, not to Velo. |
| Safe Browsing | According to Chromium's own setting | Check `chrome://settings/security`. |
| Search suggestions | According to your search-engine setting | If enabled, what you type is sent to the search engine. Check `chrome://settings/search`. |

Brave's own component server is not used: Velo builds carry no Brave services
key, so `go-updater.brave.com` answers 403. The filter lists are seeded from the
package and refreshed from the list authors' URLs instead.

## How to audit it

- `chrome://net-export` records every request the browser makes. Start a capture,
  browse for a minute, stop it, and read the JSON.
- `chrome://settings/privacy` and `chrome://settings/security` show the Chromium
  settings that are still active.
- `ss -tp` (or `lsof -i`) shows live connections while Velo runs.
- `strace -f -e trace=network -p <browser-pid>` shows connection attempts at the
  syscall level.

If you find a connection that is not explained here, open an issue with the
`net-export` capture. "No telemetry" should be a verifiable statement, not a
slogan.

## Related

- [`SECURITY.md`](../SECURITY.md)
- [Sandbox by format](sandbox.md)
- [Maintenance policy](maintenance.md)
