const { defineConfig } = require('@playwright/test')
const { randomBytes } = require('node:crypto')
const path = require('node:path')
process.env.E2E_PASSWORD ||= randomBytes(32).toString('hex')
const python =
  '"' +
  path.resolve(
    __dirname,
    process.platform === 'win32' ? '../.venv/Scripts/python.exe' : '../.venv/bin/python',
  ) +
  '"'
module.exports = defineConfig({
  testDir: '.',
  outputDir: '../.private/playwright',
  retries: 0,
  workers: 1,
  use: { baseURL: 'http://127.0.0.1:5187', channel: 'chrome', headless: true, trace: 'off' },
  timeout: 90000,
  expect: { timeout: 15000 },
  webServer: [
    { command: python + ' serve.py', url: 'http://127.0.0.1:8097/api/csrf/', timeout: 120000 },
    {
      command: 'node node_modules/vite/bin/vite.js --port 5187 --strictPort',
      cwd: path.resolve(__dirname, '../frontend'),
      env: { GASHTO_PROXY_TARGET: 'http://127.0.0.1:8097' },
      url: 'http://127.0.0.1:5187',
      timeout: 90000,
    },
  ],
})
