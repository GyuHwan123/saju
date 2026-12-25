import { createRequire } from 'node:module'
import assert from 'node:assert/strict'
import process from 'node:process'

const { chromium } = createRequire(import.meta.url)('playwright-core')
const browser = await chromium.launch({ channel: 'msedge', headless: true })
try {
  const page = await browser.newPage()
  page.setDefaultTimeout(8000)
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  await page.goto(process.argv[2] || 'http://127.0.0.1:5173')
  for (const [field, value] of Object.entries({ year: '2024', month: '02', day: '10', clock: '12:00' })) {
    await page.locator('[name=' + field + ']').fill(value)
  }
  await page.locator('#basis').selectOption('MALE')
  const result = page.locator('#result')
  async function submit() {
    const response = page.waitForResponse(r => r.url().endsWith('/api/v2/analyses'))
    await page.locator('.submit').click()
    const res = await response
    assert.equal(res.status(), 200)
    await result.waitFor()
    return res.json()
  }
  const exact = await submit()
  assert.equal(exact.chart.luckCycles[0].startAgeMonths, 96)
  assert.equal(exact.timeAnalysis, null)
  assert.equal(await result.locator('ol li').count(), 8)
  const v1 = await page.request.post(new URL('/api/v1/analyses', page.url()).href, {
    data: { calendar: 'SOLAR', date: { year: 2024, month: 2, day: 10 }, leapMonth: false,
      birthTime: '12:00', timeZone: 'Asia/Seoul', directionBasis: 'MALE' },
  })
  const original = (await v1.json()).chart
  assert.deepEqual({ ...original, asOf: exact.chart.asOf }, exact.chart)
  await page.setViewportSize({ width: 320, height: 800 })
  await page.locator('#mode').selectOption('RANGE')
  assert.equal(await result.count(), 0)
  for (const band of ['DAWN', 'MORNING', 'AFTERNOON', 'EVENING']) {
    await page.locator('[name=band]').selectOption(band)
    assert.equal((await submit()).timeAnalysis.band, band)
    assert.match(await result.innerText(), /오행 분포 범위/)
  }
  await page.locator('#mode').selectOption('UNKNOWN')
  await page.locator('[name=day]').fill('04')
  const all = await submit()
  assert.equal(all.timeAnalysis.directions.length, 2)
  assert.match(await result.innerText(), /순행 또는 역행/)
  assert.ok(await result.evaluate(el => el.scrollWidth <= el.clientWidth))
  assert.deepEqual(errors, [])
  console.log('Edge desktop exact, v1 parity, mobile four bands + unknown passed')
} finally {
  await browser.close()
}
