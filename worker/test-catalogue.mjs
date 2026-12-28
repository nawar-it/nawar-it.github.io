// Proves the worker publishes the repo's catalogue instead of copying its last publication forward.
// Run: node worker/test-catalogue.mjs   (no network: the catalogue fetch is stubbed)
import fs from 'node:fs';
import assert from 'node:assert';
import path from 'node:path';

const root = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const mod = await import(path.join(root, 'worker', 'index.js') + '?v=' + Date.now());
const repo = JSON.parse(fs.readFileSync(path.join(root, 'data', 'prices.json'), 'utf8'));

// the stale publication: the repo's own file, with the three managed entry plans wound back to 200
const stale = JSON.parse(JSON.stringify(repo));
for (const code of ['infrastructure-management', 'managed-infrastructure-starter', 'managed-it-support-essential']) {
  stale.services[code].price = 200;
}

const store = new Map([
  ['state', JSON.stringify({ public: stale, generated_at: '2026-12-25T00:00:00Z' })],
  ['inbox', JSON.stringify({
    read_at: '2026-12-28T04:45:00Z',
    rows: Object.entries(stale.plans).map(([code, rec]) => ({
      code, price: rec.price, available: rec.available !== false,
      name: rec.name, cores: rec.cores, ram: rec.ram, disk: rec.disk,
    })),
  })],
]);
const env = { PRICE_STATE: { get: async (k) => (store.has(k) ? store.get(k) : null), put: async (k, v) => { store.set(k, v); } } };

const realFetch = globalThis.fetch;
globalThis.fetch = async (url, opts) => {
  if (String(url).includes('raw.githubusercontent.com')) {
    return new Response(JSON.stringify(repo), { status: 200, headers: { 'content-type': 'application/json' } });
  }
  return realFetch(url, opts);
};

const out = await (await mod.default.fetch(new Request('https://w/run', { method: 'POST' }), env)).json();
assert.equal(out.ok, true, JSON.stringify(out));
assert.equal(out.catalogue, true, 'the catalogue was not read');
const published = JSON.parse(store.get('prices'));
for (const section of ['services', 'hosting', 'fixed_services', 'domains']) {
  assert.deepEqual(published[section], repo[section], section + ' does not match data/prices.json');
}
for (const code of ['infrastructure-management', 'managed-infrastructure-starter', 'managed-it-support-essential']) {
  assert.equal(published.services[code].price, 278, code);
}
assert.equal(out.moves.filter((m) => m.section === 'services').length, 3, 'expected three reported moves');

globalThis.fetch = async () => { throw new Error('offline'); };
const out2 = await (await mod.default.fetch(new Request('https://w/run', { method: 'POST' }), env)).json();
assert.equal(out2.catalogue, false);
assert.equal(JSON.parse(store.get('prices')).services['managed-it-support-essential'].price, 278, 'fallback emptied a section');
console.log('worker publishes the repo catalogue; a failed fetch keeps the last publication');
