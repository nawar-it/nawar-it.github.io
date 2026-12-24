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

## Adding a supplier: one file, no engine change

A supplier lives in `sync/vendors/<name>.json`. Nothing in `sync/price_sync.py` knows the name of
a vendor; it knows the shape of a read.

| field | what it holds |
|---|---|
| `name`, `display` | the key used on the command line, and the name a person sees |
| `currency`, `margin` | what the vendor quotes in, and the multiplier we sell at (1.5 = 50 percent) |
| `shape` | `plan_cards` for a page of priced cards, `table_rows` for a table of servers |
| `pages[]` | one entry per page: `url`, `kind`, and the `plan_prefix` our codes use |
| `extract_js` | the JS that pulls name, price and specs out of that page in a real browser |
| `specs_js` | the JS for the spec fields, when they are not already in the price read |

To add a vendor:

1. Write the file. Copy the closest existing one and change the URLs, the prefix and the JS.
2. Read the page in a browser and run `extract_js` there; save the JSON it returns.
3. `python3 sync/vendors.py merge <name> <kind> result.json` folds it into `sync/vendor-read.json`.
4. `python3 sync/price_sync.py --dry-run` shows what would change.

`python3 sync/vendors.py list` shows every configured supplier, its pages and its margin;
`python3 sync/vendors.py js <name> <kind>` prints the JS to run for that page.

The reading stays in a real browser on purpose: Contabo and ReliableSite both refuse GitHub's
runners, and a read that is blocked has to fail loudly rather than quietly publish nothing.
