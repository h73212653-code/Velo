# Bundled filter lists

These are copies of the adblock filter lists Velo seeds as its default
subscriptions. The browser loads them from `velo-filter-lists/` next to the
binary the first time a profile starts, so ads are blocked on the very first
page load — before any download has run, and without Brave's component
updater (which rejects builds that do not carry a Brave services key).

After the first run the browser keeps its own copy in the profile
(`Default/FilterListSubscriptionCache/`) and refreshes it from the upstream
URLs, so these files only decide what a brand-new profile starts with.

| File | List | Refreshed from |
| --- | --- | --- |
| `easylist.txt` | EasyList | <https://easylist.to/easylist/easylist.txt> |
| `easyprivacy.txt` | EasyPrivacy | <https://easylist.to/easylist/easyprivacy.txt> |
| `brave-unbreak.txt` | Brave Unbreak | <https://raw.githubusercontent.com/brave/adblock-lists/master/brave-unbreak.txt> |
| `ublock-filters.txt` | uBlock Origin filters | <https://raw.githubusercontent.com/uBlockOrigin/uAssets/master/filters/filters.txt> |

Run `scripts/fetch-filter-lists.sh` to refresh them before packing a release,
and update the version dates in the table below in the same commit.

## Upstream versions in this checkout

| File | Upstream version |
| --- | --- |
| `easylist.txt` | 202612121216 |
| `easyprivacy.txt` | 202612121216 |
| `brave-unbreak.txt` | 2026-11 (see the file header) |
| `ublock-filters.txt` | template list, refreshed on load |

## Licences

The filter lists are third-party work, not part of the MPL-2.0 source of Velo:

- EasyList and EasyPrivacy — EasyList authors, dual licensed
  [GPL-3.0](https://www.gnu.org/licenses/gpl-3.0.txt) and
  [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/).
- uBlock Origin filters — uBlock Origin authors, GPL-3.0.
- Brave Unbreak — The Brave Authors, MPL-2.0.

Unmodified copies are redistributed with the browser; the browser also keeps
the list headers intact so each list identifies itself at runtime. See
[`../../NOTICE`](../../NOTICE).
