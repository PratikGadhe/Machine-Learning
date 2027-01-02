// The whole application: real API, real database, real trained models.
// Nothing here expects a particular result; values are compared with the API.
import { expect, test } from '@playwright/test'

const API = 'http://localhost:8001/api/v1'
const wh = (value) =>
  `${new Intl.NumberFormat('en', { maximumFractionDigits: 1 }).format(value)} Wh`

// Each test continues from the forecasts made by the ones before it.
test.describe.configure({ mode: 'serial' })

const get = async (request, path) => (await request.get(API + path)).json()

test('a forecast loaded from history is saved with its inputs and model', async ({ page, request }) => {
  await page.goto('/')
  await expect(page.getByText('No forecasts yet')).toBeVisible()

  await page.getByRole('link', { name: 'Predict' }).click()
  await page.getByRole('button', { name: 'Load readings' }).click()
  await expect(page.getByLabel('10 minutes before')).not.toHaveValue('')
  await page.getByRole('button', { name: 'Forecast', exact: true }).click()
  await expect(page.getByText('Saved to history')).toBeVisible()
  await expect(page.getByText('Measured at that time')).toBeVisible()

  const [saved] = (await get(request, '/predictions')).items
  await expect(page.getByText(wh(saved.predicted_wh), { exact: true })).toBeVisible()

  await page.getByRole('link', { name: 'History' }).click()
  await page.getByRole('button', { name: `View forecast ${saved.id}` }).click()
  const detail = page.getByRole('dialog')
  await expect(detail).toContainText(wh(saved.predicted_wh))
  await expect(detail).toContainText('Loaded from history')
  await expect(detail).toContainText(saved.model.version)
  await page.keyboard.press('Escape')
  await expect(detail).toBeHidden()
})

test('a typed forecast appears on the dashboard and in history', async ({ page, request }) => {
  await page.goto('/predict')
  for (let minutes = 10; minutes <= 60; minutes += 10) {
    await page.getByLabel(`${minutes} minutes before`).fill(String(minutes))
  }
  await page.getByLabel('Forecast for').fill('2016-05-11T07:30')
  await page.getByRole('button', { name: 'Forecast', exact: true }).click()
  await expect(page.getByText('Saved to history')).toBeVisible()

  const [saved] = (await get(request, '/predictions')).items
  expect(saved.readings).toEqual([10, 20, 30, 40, 50, 60])
  expect(saved.source).toBe('manual')

  await page.getByRole('link', { name: 'Dashboard' }).click()
  const count = page.getByText('Forecasts made').locator('..')
  await expect(count).toContainText('2')
  await page.reload()
  await expect(count).toContainText('2')

  await page.getByRole('link', { name: 'History' }).click()
  await expect(page.getByText('1–2 of 2')).toBeVisible()
  const other = (await get(request, '/models')).find((m) => !m.is_selected)
  await page.getByLabel('Model').selectOption(String(other.id))
  await expect(page.getByText('No forecasts match these filters.')).toBeVisible()
})

test('an out-of-range reading is not sent', async ({ page, request }) => {
  const before = (await get(request, '/predictions')).total
  await page.goto('/predict')
  for (let minutes = 10; minutes <= 60; minutes += 10) {
    await page.getByLabel(`${minutes} minutes before`).fill('5000')
  }
  const sent = []
  page.on('request', (r) => r.method() === 'POST' && sent.push(r.url()))
  await page.getByRole('button', { name: 'Forecast', exact: true }).click()
  const blocked = await page.getByLabel('10 minutes before').evaluate((el) => el.validity.rangeOverflow)
  expect(blocked).toBe(true)
  await page.waitForTimeout(500) // time for a request to appear, if one were made
  expect(sent).toEqual([])
  expect((await get(request, '/predictions')).total).toBe(before)
})

test('comparison and model pages agree on the selected model', async ({ page, request }) => {
  const { models } = await get(request, '/models/comparison')
  const selected = models.find((m) => m.is_selected)

  await page.goto('/compare')
  const table = page.getByRole('table', { name: 'Validation metrics' })
  await expect(table.getByRole('row')).toHaveCount(1 + models.length + 2)
  await expect(table.getByRole('row', { name: /Selected/ })).toContainText(selected.name)

  await page.getByRole('link', { name: 'Model information' }).click()
  await expect(page.getByRole('heading', { name: `Selected model: ${selected.name}` })).toBeVisible()
})

test('no page scrolls sideways on a phone', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  for (const path of ['/', '/predict', '/compare', '/history', '/model']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await expect(page.getByRole('status')).toHaveCount(0)
    await expect(page.getByRole('alert')).toHaveCount(0)
    const width = await page.evaluate(() => document.documentElement.scrollWidth)
    expect(width, path).toBeLessThanOrEqual(375)
  }
})
