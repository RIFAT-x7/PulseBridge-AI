import { test, expect, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

function credentials(role: 'patient' | 'reviewer') {
  const file = process.env.PULSE_BROWSER_ACCOUNTS || resolve('../.runtime/demo/demo-accounts.json')
  return JSON.parse(readFileSync(file, 'utf8'))[role] as { username: string; password: string }
}
async function signIn(page: Page, role: 'patient' | 'reviewer') {
  const account = credentials(role)
  await page.goto('/')
  await page.getByLabel('Username', { exact: true }).fill(account.username)
  await page.getByLabel('Password', { exact: true }).fill(account.password)
  await page.getByRole('button', { name: 'Sign in', exact: true }).click()
  if (role === 'patient') {
    await expect(
      page.getByRole('heading', { name: /Research consent|Examination overview/ }),
    ).toBeVisible()
    if (await page.getByRole('heading', { name: 'Research consent' }).isVisible()) {
      await page.getByRole('checkbox').check()
      await page.getByRole('button', { name: 'Confirm consent' }).click()
    }
    await expect(page.getByRole('heading', { name: 'Examination overview' })).toBeVisible()
  } else await expect(page.getByRole('heading', { name: 'Review queue' })).toBeVisible()
}
async function createCapture(page: Page, offline: boolean) {
  await page.getByRole('navigation').getByRole('button', { name: 'New examination' }).click()
  if (offline) {
    await page.getByRole('button', { name: 'Lung', exact: true }).click()
    await page.getByLabel('Placement site').selectOption('posterior-right')
    await page.getByRole('button', { name: '30 sec' }).click()
  }
  await page.getByRole('button', { name: 'Create examination' }).click()
  await expect(
    page.getByRole('heading', { name: offline ? 'Lung examination' : 'Heart examination' }),
  ).toBeVisible()
  if (offline) await page.getByLabel('Simulate an offline capture').check()
  await page.getByRole('button', { name: 'Start simulated capture' }).click()
  if (offline) {
    await expect(page.getByText('Saved offline', { exact: true })).toBeVisible()
    await page.reload()
    await page.getByRole('button', { name: 'Reconnect and upload' }).click()
  }
  await expect(page.getByText('Ready for review', { exact: true })).toBeVisible({ timeout: 60000 })
  await expect(page.getByRole('heading', { name: 'Recording quality' })).toBeVisible()
  return page.url()
}
test('keyboard sign-in recovers from an error after switching to Bangla', async ({ page }) => {
  const account = credentials('reviewer')
  const accessibility = await page.context().newCDPSession(page)
  async function expectAccessibleAlert(message: string) {
    await expect(page.getByRole('alert')).toHaveText(message)
    await expect.poll(async () => {
      const { nodes } = await accessibility.send('Accessibility.getFullAXTree')
      const alert = nodes.find(node => !node.ignored && node.role?.value === 'alert')
      return alert?.properties?.some(p => p.name === 'live' && p.value.value === 'assertive')
        && nodes.some(node => !node.ignored && node.parentId === alert.nodeId && node.name?.value === message)
    }).toBe(true)
  }
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Sign in' })).toBeVisible()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('link', { name: 'Skip to content' })).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('main')).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(page.getByLabel('Username', { exact: true })).toBeFocused()
  await page.keyboard.insertText(account.username)
  await page.keyboard.press('Tab')
  await expect(page.getByLabel('Password', { exact: true })).toBeFocused()
  await page.keyboard.insertText('intentionally-invalid-fixture')
  await page.keyboard.press('Enter')
  await expectAccessibleAlert('Check your username and password.')

  await page.keyboard.press('Shift+Tab')
  await page.keyboard.press('Shift+Tab')
  await expect(page.getByRole('combobox', { name: 'Language / ভাষা' })).toBeFocused()
  await page.keyboard.press('End')
  await expect(page.locator('html')).toHaveAttribute('lang', 'bn')
  await expectAccessibleAlert('ব্যবহারকারীর নাম ও পাসওয়ার্ড পরীক্ষা করুন।')
  await page.keyboard.press('Tab')
  await expect(page.getByLabel('ব্যবহারকারীর নাম', { exact: true })).toBeFocused()
  await page.keyboard.press('Tab')
  await expect(page.getByLabel('পাসওয়ার্ড', { exact: true })).toBeFocused()
  await page.keyboard.press('ControlOrMeta+a')
  await page.keyboard.insertText(account.password)
  await page.keyboard.press('Enter')
  await expect(page.getByRole('heading', { name: 'পর্যালোচনার তালিকা' })).toBeVisible()
})

test('online cardiac capture, waveform, filtered playback, research export and repeat request', async ({
  page,
  browser,
}) => {
  await signIn(page, 'patient')
  await expect(page.getByText('Available locally', { exact: true }).first()).toBeVisible()
  const url = await createCapture(page, false)
  const reviewer = await browser.newPage({ baseURL: new URL(url).origin })
  try {
    await signIn(reviewer, 'reviewer')
    await reviewer.goto(url)
    await expect(reviewer.getByRole('heading', { name: 'Research analysis' })).toBeVisible()
    await expect(reviewer.locator('canvas')).toBeVisible()
    await reviewer.getByRole('button', { name: 'Spectrogram' }).click()
    await expect(reviewer.locator('canvas')).toHaveAttribute('aria-label', /Frequency intensity/)
    await expect
      .poll(() => reviewer.locator('audio').evaluate((a: HTMLAudioElement) => a.duration))
      .toBe(20)
    await reviewer.getByLabel('Playback', { exact: true }).selectOption('processed')
    await expect
      .poll(() => reviewer.locator('audio').evaluate((a: HTMLAudioElement) => a.readyState))
      .toBeGreaterThan(0)
    await reviewer.locator('audio').evaluate(async (a: HTMLAudioElement) => {
      a.muted = true
      await a.play()
    })
    await expect
      .poll(() => reviewer.locator('audio').evaluate((a: HTMLAudioElement) => a.currentTime))
      .toBeGreaterThan(0)
    const download = reviewer.waitForEvent('download')
    await reviewer.getByRole('link', { name: 'Export summary' }).click()
    expect((await download).suggestedFilename()).toMatch(/^research-.*\.json$/)
    await reviewer
      .getByLabel('Written review')
      .fill('Synthetic study review. Please repeat the recording.')
    await reviewer.getByLabel('Request a repeat recording').check()
    await reviewer.getByRole('button', { name: 'Submit review' }).click()
    await expect(reviewer.getByText('Repeat recording requested', { exact: true })).toBeVisible()
    await page.bringToFront()
    await expect(
      page.getByText('Synthetic study review. Please repeat the recording.'),
    ).toBeVisible()
    await expect(page.getByText('Research analysis', { exact: true })).toHaveCount(0)
  } finally {
    await reviewer.close()
  }
})
test('mobile Bangla sign-in, interrupted lung upload and persisted language choice', async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 780 })
  await page.goto('/')
  await page.getByLabel('Language / ভাষা').selectOption('bn')
  await expect(page.getByRole('heading', { name: 'সাইন ইন' })).toBeVisible()
  await page.reload()
  await expect(page.locator('html')).toHaveAttribute('lang', 'bn')
  await page.getByLabel('Language / ভাষা').selectOption('en')
  await signIn(page, 'patient')
  const url = await createCapture(page, true)
  await expect(page.getByRole('heading', { name: 'Respiratory cycle analysis' })).toHaveCount(0)
  await page.getByLabel('Language / ভাষা').selectOption('bn')
  await expect(page.getByRole('heading', { name: 'ফুসফুস পরীক্ষা' })).toBeVisible()
  await expect(page.getByText('পর্যালোচনার জন্য প্রস্তুত', { exact: true })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(
    true,
  )
  await page.getByRole('button', { name: 'সাইন আউট' }).click()
  await expect(page.getByRole('heading', { name: 'সাইন ইন' })).toBeVisible()
  await page.getByLabel('Language / ভাষা').selectOption('en')
  await signIn(page, 'reviewer')
  await page.goto(url)
  await page.getByRole('button', { name: 'Mark start at playhead' }).click()
  await page.getByLabel('Cycle end (seconds)').fill('0.1')
  await expect(page.getByRole('button', { name: 'Analyze cycle' })).toBeDisabled()
  await page.getByLabel('Cycle end (seconds)').fill('2')
  await page.getByRole('button', { name: 'Analyze cycle' }).click()
  await expect(page.getByText('0–2 seconds')).toBeVisible()
  await page.reload()
  await expect(page.getByText('0–2 seconds')).toBeVisible()
})
