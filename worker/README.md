# nawar-price-sync

Serves the shop's price file at `/prices.json`. The site's build reads that file,
so a price changes in one place and nowhere else.

- `GET /prices.json` — the published price file
- `GET /health` — when it was published and when the input was last read
- `POST /run` — recompute the published file from the inbox

Rules applied here: a price never jumps more than 30% in one run (the move is held
and reported), and a plan that stops arriving goes unavailable instead of vanishing.

Everything the worker needs lives in the `PRICE_STATE` KV namespace:

| key | contents |
| --- | --- |
| `inbox` | `{ read_at, rows: [{ code, price, name?, cores?, ram?, disk?, available? }] }` |
| `state` | the last published file and when it was published |
| `prices` | the published file, exactly what `/prices.json` serves |

The file carries what a customer sees and nothing else: a plan code, its price and
its specs.

Deployed by Cloudflare Workers Builds from this directory on every push.
