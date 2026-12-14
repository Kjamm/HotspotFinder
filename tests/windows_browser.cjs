const assert = require('node:assert/strict');
const { chromium } = require('playwright-core');

(async () => {
  const browser = await chromium.launch({ channel: 'chrome' });
  try {
    const page = await browser.newPage();
    page.on('pageerror', error => console.error(error.message));
    await page.goto('http://127.0.0.1:8765/');
    const results = page.waitForResponse(response =>
      /\/api\/analyses\/[^/]+\/results(?:\?|$)/.test(response.url()) && response.ok());
    await page.getByRole('button', { name: /1JDH 결과 열기|Open 1JDH results/ }).click();
    const { rows } = await (await results).json();
    await page.getByRole('heading', { name: /잔기별 계산 결과|Per-residue results/ }).waitFor();
    const scored = rows.filter(row => Object.keys(row.scores).length);
    assert.equal(scored.length, 53);
    const values = scored.flatMap(row => Object.values(row.scores).map(score => score.value));
    assert.equal(values.filter(Number.isFinite).length, 159);
    console.log('Chrome opened 1JDH results with 53 scored residues and 159 scores.');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
