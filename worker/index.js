/**
 * nawar-price-sync
 *
 * Holds the shop's price file and serves it at /prices.json, the file the site is
 * built from. Nothing here knows where a plan comes from or what we pay for it: the
 * inbox in KV carries a final price per plan, this worker applies the house rules
 * (a price never jumps more than 30% in one step, a plan that disappears goes
 * unavailable instead of vanishing) and publishes the result.
 *
 * Routes:
 *   GET  /prices.json   the public price file
 *   GET  /health        what is in KV, without the plan list
 *   POST /run           recompute the public file from the inbox
 *   cron (daily)        the same recompute
 *
 * KV keys:
 *   inbox   { read_at, rows: [{ code, price, name?, cores?, ram?, disk?, available? }] }
 *   state   { public: <last published file>, generated_at }
 *   prices  the published file, exactly what /prices.json serves
 */

const MAX_MOVE = 0.30; // a bigger jump in one step is held until the next run

const SECTIONS = ['plans', 'hosting', 'services', 'fixed_services', 'domains'];

const json = (body, status = 200) =>
  new Response(JSON.stringify(body, null, 1), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      'cache-control': 'public, max-age=300',
    },
  });

const emptyFile = () => ({ plans: {}, hosting: {}, services: {}, fixed_services: {}, domains: {} });

function buildPublic(state, inbox) {
  const previous = (state && state.public) || emptyFile();
  const out = emptyFile();
  for (const name of SECTIONS) if (name !== 'plans') out[name] = previous[name] || {};

  const moves = [];
  const rows = (inbox && inbox.rows) || [];

  for (const row of rows) {
    const code = row && row.code;
    if (!code) continue;
    const was = previous.plans[code] || null;

    if (row.available === false || row.price == null) {
      out.plans[code] = { available: false, price: null };
      if (was && was.available !== false) moves.push({ code, unavailable: true, was: was.price });
      continue;
    }

    const wanted = Number(row.price);
    let final = wanted;
    const wasPrice = was && was.price;
    if (wasPrice && Math.abs(wanted - wasPrice) / wasPrice > MAX_MOVE) {
      final = wasPrice;
      moves.push({ code, held: true, was: wasPrice, wanted });
    } else if (wasPrice && wasPrice !== wanted) {
      moves.push({ code, was: wasPrice, now: wanted });
    }

    const shown = {};
    if (!was || 'available' in was) shown.available = true;
    shown.price = final;
    // the published file keeps its shape: specs only on plans that already showed them
    if (!was || was.name) {
      if (row.name) shown.name = row.name;
      if (row.cores != null) shown.cores = row.cores;
      if (row.ram) shown.ram = row.ram;
      if (row.disk) shown.disk = row.disk;
    }
    out.plans[code] = shown;
  }

  // a plan we published before and no longer receive: unavailable, never deleted
  for (const [code, row] of Object.entries(previous.plans || {})) {
    if (out.plans[code]) continue;
    out.plans[code] = row && row.available === false ? row : { available: false, price: null };
    if (row && row.available !== false) moves.push({ code, unavailable: true, was: row.price });
  }

  return { public: out, moves };
}

async function runSync(env) {
  const [inboxRaw, stateRaw] = await Promise.all([
    env.PRICE_STATE.get('inbox'),
    env.PRICE_STATE.get('state'),
  ]);
  if (!inboxRaw) return { ok: false, why: 'no inbox in KV' };
  const inbox = JSON.parse(inboxRaw);
  const state = stateRaw ? JSON.parse(stateRaw) : {};
  const built = buildPublic(state, inbox);
  const generated_at = new Date().toISOString();
  await env.PRICE_STATE.put('state', JSON.stringify({ public: built.public, generated_at }));
  await env.PRICE_STATE.put('prices', JSON.stringify(built.public, null, 1));
  return {
    ok: true,
    generated_at,
    read_at: inbox.read_at || null,
    plans: Object.keys(built.public.plans).length,
    moves: built.moves,
  };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === '/prices.json') {
      const prices = await env.PRICE_STATE.get('prices');
      if (!prices) return json({ error: 'no prices yet' }, 404);
      return new Response(prices, {
        headers: {
          'content-type': 'application/json; charset=utf-8',
          'cache-control': 'public, max-age=300',
        },
      });
    }

    if (url.pathname === '/health') {
      const state = await env.PRICE_STATE.get('state');
      const inbox = await env.PRICE_STATE.get('inbox');
      return json({
        published_at: state ? JSON.parse(state).generated_at : null,
        read_at: inbox ? JSON.parse(inbox).read_at || null : null,
        has_inbox: Boolean(inbox),
      });
    }

    if (url.pathname === '/run') {
      if (request.method !== 'POST') return json({ error: 'POST only' }, 405);
      const out = await runSync(env);
      return json(out, out.ok ? 200 : 500);
    }

    return json({ service: 'nawar-price-sync', routes: ['/prices.json', '/health', '/run'] }, 404);
  },

  async scheduled(event, env, ctx) {
    ctx.waitUntil(runSync(env));
  },
};
