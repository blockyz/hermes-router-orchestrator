import { test } from 'node:test';
import assert from 'node:assert/strict';
import { chromium } from 'playwright-core';

for (const width of [320, 360, 768, 820, 1440]) {
  test(`RTL landing at ${width}`, async () => {
    const browser = await chromium.launch({channel: 'chrome'});
    try {
      const page = await browser.newPage({viewport:{width,height:900}});
      const errors = [];
      page.on('pageerror', e => errors.push(e.message));
      const res = await page.goto(process.env.TEST_URL || 'http://127.0.0.1:3174', {waitUntil:'networkidle'});
      assert.equal(res.status(),200);
      assert.match(await res.text(), /محمدپویا عیوضخانی/);
      assert.equal(await page.locator('html[lang=fa][dir=rtl]').count(),1);
      assert.match(await page.title(), /آجر پازلی/);
      assert.equal(await page.locator('h1').innerText(),'آجر پازلی');
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth),width);
      const data = JSON.parse(await page.locator('script[type="application/ld+json"]').textContent());
      assert.equal(data.inLanguage,'fa-IR');
      if (process.env.SITE_URL) assert.equal(await page.locator('link[rel=canonical]').getAttribute('href'),new URL(process.env.SITE_URL).href);
      else {
        assert.equal(await page.locator('link[rel=canonical]').count(),0);
        assert.match(await page.locator('meta[name=robots]').getAttribute('content'),/noindex/);
      }
      assert.ok(await page.evaluate(() => [...document.links].every(a => !a.hash || document.getElementById(a.hash.slice(1)))));
      if (process.env.SHOTS) await page.screenshot({path:`${process.env.SHOTS}/${width}.png`,fullPage:true});
      await page.locator('figure button').click();
      assert.equal(await page.locator('figure button').getAttribute('aria-pressed'),'true');
      await page.locator('summary').first().click();
      assert.equal(await page.locator('details[open]').count(),1);
      assert.deepEqual(errors,[]);
    } finally { await browser.close(); }
  });
}
