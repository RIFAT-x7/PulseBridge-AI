import { defineConfig } from '@playwright/test'
import { existsSync } from 'node:fs'

const edge = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'
export default defineConfig({
  testDir: 'tests/browser',
  workers: 1,
  timeout: 100000,
  expect: { timeout: 12000 },
  outputDir: '../.runtime/browser-output',
  reporter: 'list',
  use: {
    actionTimeout: 12000,
    baseURL: process.env.PULSE_BROWSER_URL || 'http://127.0.0.1:8765',
    headless: true,
    viewport: { width: 1280, height: 850 },
    trace: 'off',
    screenshot: 'off',
    launchOptions: {
      executablePath: process.env.PULSE_BROWSER_BINARY || (existsSync(edge) ? edge : undefined),
    },
  },
})
