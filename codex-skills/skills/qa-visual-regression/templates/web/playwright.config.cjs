const { defineConfig } = require('@playwright/test');
module.exports = defineConfig({
  testMatch: '**/*.spec.cjs',
  retries: 0,
  reporter: [['line'], ['junit', { outputFile: 'results.xml' }]],
  use: { locale: 'zh-CN', timezoneId: 'Asia/Shanghai',
    viewport: { width: 1024, height: 768 }, colorScheme: 'light',
    reducedMotion: 'reduce', screenshot: 'only-on-failure' },
  projects: [
    { name: 'chromium', use: { browserName: 'chromium' } },
    { name: 'firefox', use: { browserName: 'firefox' } },
    { name: 'webkit', use: { browserName: 'webkit' } }
  ]
});
