// Keep a real browser draining streamed frames until the preview probe finishes.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const readline = require('node:readline');
async function check() {
  const browser = await chromium.launch({headless: true, channel: process.env.BROWSER_CHANNEL || undefined});
  const errors = [];
  try {
    const page = await browser.newPage({viewport:{width:1360,height:850}});
    page.on('pageerror', error => errors.push(error.message));
    const done = new Promise(resolve => readline.createInterface({input:process.stdin}).once('close',resolve));
    const response = await page.goto(process.argv[2], {timeout:15000});
    assert(response.ok());
    await done;
    assert.deepEqual(errors, []);
    assert(await page.locator('canvas').count() > 0);
  } finally {
    await browser.close();
  }
}
check().catch(error => { console.error(error); process.exitCode = 1; });
