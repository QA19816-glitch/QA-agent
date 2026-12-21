const { test, expect } = require('@playwright/test');
const { AxeBuilder } = require('@axe-core/playwright');

test.beforeEach(async ({ page }) => {
  // Offline fixture. Replace the route and navigation with a controlled app fixture.
  await page.route('https://fixture.invalid/**', route => route.fulfill({
    contentType: 'text/html; charset=utf-8',
    body: '<!doctype html><html lang="zh-CN"><head><title>订单</title></head>' +
      '<body><main><h1>订单详情</h1><time data-dynamic>12:00</time>' +
      '<form onsubmit="return false"><label>订单号<input></label><button onclick="this.textContent=\'已确认\'">确认</button></form></main></body></html>'
  }));
  await page.goto('https://fixture.invalid/order');
});

test('visual', async ({ page }, info) => {
  await expect(page.getByRole('button')).toBeVisible();
  await expect(page).toHaveScreenshot('order.png', {
    timeout: 15000, animations: 'disabled', mask: [page.locator('[data-dynamic]')], maxDiffPixels: 0
  });
  await page.keyboard.press('Tab');
  await expect(page.getByRole('textbox')).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('button')).toHaveText('已确认');
});

test('accessibility', async ({ page }, info) => {
  const results = await new AxeBuilder({ page }).withTags(['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']).analyze();
  const issues = results.violations.map(({id,impact,nodes}) => ({id,impact,count:nodes.length}));
  await info.attach('violations', { body: JSON.stringify(issues), contentType: 'application/json' });
  expect(issues).toEqual([]);
});
