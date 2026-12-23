# How the site's prices are produced

## Resold vendor plans: derived, never typed by hand

`sync/price_sync.py` reads the vendor's own public page for every plan we resell and writes
`data/prices.json` from what it finds there.

- Contabo VPS and storage VPS: `https://contabo.com/en/vps/`, `https://contabo.com/en/storage-vps/`.
  The regular recurring monthly price is taken, not the "first 24 months" intro price, ex-VAT.
- ReliableSite dedicated: `https://www.reliablesite.net/dedicated-servers/`. Plan name, cores,
  RAM, disk and monthly price.

The margin is in code, not in the file: `OUR_MARGIN = 1.5` (50 percent), `EUR_USD = 1.20`,
`ROUND_TO = 0.05`. A price is written only when it clears cost. A plan whose margin would land
below cost is refused and marked unavailable rather than published. A mapped plan that disappears
from the vendor's catalogue becomes unavailable. A stale price is never carried forward.

Both vendors refuse GitHub's runners, so the read is taken in our own browser and lands in
`sync/vendor-read.json` as evidence. The engine refuses that evidence once it is more than
36 hours old rather than publish from a stale read.

## Our own prices: chosen by us, and that is correct

Hosting plans, the service price list and the managed plans are **our** prices. They are not a
vendor resale, so there is nothing to derive them from. They live in the engine's `OWN` table in
`sync/price_sync.py`, and they are the one place a number is chosen rather than derived. That is
deliberate and it is not a defect.

## Schedule

`.github/workflows/price-sync.yml` runs daily at 03:17 UTC (05:17 Cairo): browser fetch, then the
engine, then a commit when a number moved. Each run writes `sync/last-report.md`.
