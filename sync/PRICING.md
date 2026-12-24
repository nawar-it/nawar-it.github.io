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

## The four dedicated rows we sell, and the vendor row behind each

This is the only mapping between a vendor's row name and one of our plan codes. Anything that
prints a figure for ND 1 to ND 4 should read the pair from here or from `data/prices.json`, never
match vendor rows by name: the Ryzen rows in particular (3700X, 5600X, 5800X, 5950X) are four
different servers at four different prices, and pairing one row's price with another row's cost
invents a loss that does not exist.

| Plan | Vendor row on reliablesite.net | Cost (USD) | Our price (USD) |
|---|---|---|---|
| ND 1 | Server Intel Special | 59.00 | 88.50 |
| ND 2 | Server Intel Special 64GB | 119.00 | 178.50 |
| ND 3 | Server Intel Core i7 9700K | 139.00 | 208.50 |
| ND 4 | Server AMD Ryzen 3700X | 209.00 | 313.50 |

These four are the rows we sell. The costs and prices above are the last values the engine wrote;
`data/prices.json` is the live source and every other dedicated row on the vendor's page is
informational only, with no plan code behind it.

## Schedule

`.github/workflows/price-sync.yml` runs daily at 04:45 UTC (06:45 Cairo), after the morning browser
read has been committed: browser fetch, then the engine, then a commit. A read that could not get
through fails the run, and the engine refuses to run on a read that is missing or older than 36
hours. Each run writes `sync/last-report.md`.
