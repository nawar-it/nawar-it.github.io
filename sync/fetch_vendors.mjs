// Fetch the vendor pages that refuse a plain HTTP client.
// Playwright drives a real Chromium, waits for a Cloudflare challenge to clear,
// and writes the settled DOM to sync/cache/<name>.html for price_sync.py.
//
// Run in CI:  node sync/fetch_vendors.mjs
import { chromium } from 'playwright';
import { mkdirSync, writeFileSync } from 'node:fs';

const TARGETS = [
  { name: 'reliablesite', url: 'https://www.reliablesite.net/dedicated-servers/', waitFor: 'QTY' },
];

const BLOCKED = /just a moment|checking your browser|attention required|access denied/i;

mkdirSync('sync/cache', { recursive: true });

const browser = await chromium.launch({ args: ['--no-sandbox'] });
const context = await browser.newContext({
  userAgent: 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36',
  locale: 'en-GB',
});

let blocked = 0;
for (const t of TARGETS) {
  const page = await context.newPage();
  try {
    await page.goto(t.url, { waitUntil: 'domcontentloaded', timeout: 45000 });
    // give a managed challenge up to 20 seconds to clear, checking as we go
    let html = '';
    for (let i = 0; i < 10; i++) {
      await page.waitForTimeout(2000);
      html = await page.content();
      if (html.includes(t.waitFor) && !BLOCKED.test(html.slice(0, 4000))) break;
    }
    if (BLOCKED.test(html.slice(0, 4000)) || !html.includes(t.waitFor)) {
      console.log(`BLOCKED ${t.name}: page did not settle (no "${t.waitFor}" marker)`);
      blocked++;
    } else {
      writeFileSync(`sync/cache/${t.name}.html`, html);
      console.log(`OK ${t.name}: ${html.length} bytes saved`);
    }
  } catch (err) {
    console.log(`BLOCKED ${t.name}: ${err.message}`);
    blocked++;
  } finally {
    await page.close();
  }
}

await browser.close();

if (blocked > 0) {
  console.log(`FAILED: ${blocked} vendor page(s) could not be read`);
  process.exit(1);
}
console.log('all vendor pages read');
// Never fail the job on a block: the rest of the sync still has to run.
process.exit(0);
