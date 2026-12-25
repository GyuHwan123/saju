import { createRequire } from 'node:module'
import assert from 'node:assert/strict'
import process from 'node:process'
import { mkdir } from 'node:fs/promises'

const { chromium } = createRequire(import.meta.url)('playwright-core')
const browser = await chromium.launch({ channel: 'msedge', headless: true })
const base = process.argv[2] || 'http://127.0.0.1:5173'
const dir = process.argv[3]
const url = new URL('/api/v2/analyses', base).href
try {
  const page = await browser.newPage()
  page.setDefaultTimeout(8000)
  const errors = []
  page.on('pageerror', e => errors.push(e.message))
  await page.goto(base)
  const form = page.locator('form')
  const result = page.locator('#result')
  const chip = id => page.locator('[data-interest=' + id + ']')
  const calc = page.locator('.submit')
  await page.locator('.header a').last().click()
  assert.ok(await page.locator('#guide').evaluate(el => el.open))
  await page.locator('#guide summary').click()
  await page.goto(base)
  await page.reload()
  async function size(width) {
    await page.setViewportSize({ width, height: width > 1000 ? 900 : 812 })
  }
  async function fits() {
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth))
    const overflow = await page.locator('form, #result, .chips, .readings, .timeline, .facts, .action, details, .intro')
      .evaluateAll(nodes => nodes.filter(el => el.clientWidth && el.scrollWidth > el.clientWidth + 1)
        .map(el => el.className || el.nodeName))
    assert.deepEqual(overflow, [])
  }
  async function capture(file, locator) {
    if (!dir) return
    await mkdir(dir, { recursive: true })
    const options = { path: dir + '/' + file + '.png', animations: 'disabled' }
    if (locator) await locator.screenshot(options)
    else await page.screenshot(options)
  }

  await page.keyboard.press('Tab')
  assert.ok(await page.locator('.header a').first().evaluate(el => el === document.activeElement))
  await form.locator('.switch button').last().focus()
  await page.keyboard.press('Space')
  assert.ok(await page.locator('[name=leap]').isVisible())
  await form.locator('.switch button').first().click()
  await page.locator('#mode').selectOption('UNKNOWN')
  for (const [key, value] of Object.entries({ year: '2000', month: '02', day: '10' })) {
    await page.locator('[name=' + key + ']').fill(value)
  }
  await page.locator('#basis').selectOption('FEMALE')
  await chip('GROWTH').focus()
  await page.keyboard.press('Space')
  await chip('CAREER').click()
  assert.equal(await page.locator('[data-interest]:disabled').count(), 5)
  await chip('GROWTH').click()
  assert.ok(await chip('SOCIAL').isEnabled())
  await chip('LOVE').click()
  await chip('LOVE').blur()
  for (const width of [320, 375, 768, 1440]) {
    await size(width)
    await fits()
    await page.evaluate(() => scrollTo(0, 0))
    if (width === 1440) await capture('input')
    if (width === 375) await capture('mobile-input', page.locator('#birth'))
  }

  let hits = 0
  let release
  const hold = new Promise(resolve => { release = resolve })
  await page.route(url, async route => {
    hits++
    await hold
    await route.fulfill({ status: 503, json: { message: '잠시 후 다시 시도해 주세요.' } })
  })
  await calc.click()
  await page.locator('[aria-busy=true]').waitFor()
  assert.ok(await calc.isDisabled())
  await form.evaluate(f => f.requestSubmit())
  release()
  await page.getByRole('alert').waitFor()
  assert.equal(hits, 1)
  assert.ok(await calc.isEnabled())
  assert.equal(await page.locator('#year').inputValue(), '2000')
  await page.unroute(url)
  async function submit() {
    const response = page.waitForResponse(r => r.url() === url)
    await calc.click()
    const r = await response
    assert.equal(r.status(), 200)
    await result.waitFor()
    await page.waitForFunction(() => document.activeElement.id === 'result')
    return r.json()
  }
  const data = await submit()
  assert.deepEqual(data.interests, ['CAREER', 'LOVE'])
  assert.deepEqual(data.sections.slice(0,3).map(s => s.topic), ['OVERVIEW', 'CAREER', 'LOVE'])
  assert.equal(await result.locator('.focused[open]').count(), 2)
  assert.equal(await result.locator('.name-panel').count(), 0)
  await capture('reading')
  const growth = page.locator('[data-topic=STRENGTHS] > summary')
  await growth.focus()
  await page.keyboard.press('Enter')
  assert.ok(await page.locator('[data-topic=STRENGTHS]').evaluate(el => el.open))
  for (const width of [320, 375, 768, 1440]) {
    await size(width)
    await result.evaluate(el => el.scrollIntoView())
    await fits()
    if (width === 375) await capture('mobile-reading')
  }
  await page.locator('[data-topic=MONTHS] > summary').click()
  await page.locator('[data-topic=CYCLES] > summary').click()
  await page.locator('#calculations > summary').click()
  for (const width of [320, 375, 768, 1440]) {
    await size(width)
    await fits()
    if (width === 375) await capture('timeline', page.locator('[data-topic=MONTHS]'))
  }
  await chip('LOVE').click()
  await chip('CAREER').click()
  await chip('YEAR').click()
  await chip('GROWTH').click()
  assert.equal(await result.count(), 0)
  const next = await submit()
  assert.deepEqual(next.sections.slice(0,3).map(s => s.topic), ['OVERVIEW', 'YEAR', 'STRENGTHS'])
  assert.deepEqual({ ...next.chart, asOf: data.chart.asOf }, data.chart)
  for (const key of ['timeAnalysis','facts','months','cycleAnalysis']) assert.deepEqual(next[key], data[key])
  assert.match(await result.innerText(), /자기계발 실천 제안/)
  await page.locator('#hangul').fill('김민수')
  await submit()
  const name = page.locator('.name-panel')
  assert.match(await name.innerText(), /이름 3음절/)
  assert.match(await name.innerText(), /이름 전체/)
  for (const width of [320, 375, 768, 1440]) {
    await size(width)
    await fits()
    if (width === 768) await capture('name', name)
  }
  const birth = { calendar:'SOLAR', date:{year:2000,month:2,day:10}, leapMonth:false, birthTime:null,
    timeZone:'Asia/Seoul', directionBasis:'FEMALE' }
  const request = { birth, timeMode:'UNKNOWN', timeBand:null }
  for (const code of [undefined,'LIFE','CAREER','MONEY','LOVE','SOCIAL','GROWTH','YEAR']) {
    const response = await page.request.post(url, { data: code ? { ...request, interests:[code] } : request })
    const current = await response.json()
    assert.deepEqual(current.interests, [code || 'LIFE'])
    assert.deepEqual(current.facts, data.facts)
    assert.deepEqual(current.sections.map(s => s.topic).sort(), data.sections.map(s => s.topic).sort())
  }
  assert.deepEqual(errors, [])
  console.log('Interest order, API invariance, error recovery, keyboard and four sizes passed')
} finally {
  await browser.close()
}
