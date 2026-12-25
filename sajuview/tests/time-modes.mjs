import { createRequire } from 'node:module'
import assert from 'node:assert/strict'
import process from 'node:process'

const { chromium } = createRequire(import.meta.url)('playwright-core')
const browser = await chromium.launch({ channel: 'msedge', headless: true })
try {
  const page = await browser.newPage()
  page.setDefaultTimeout(8000)
  const errors = []
  const external = []
  const urls = []
  page.on('request', r => {
    urls.push(r.url())
    if (r.url().startsWith('http') && new URL(r.url()).hostname !== '127.0.0.1') external.push(r.url())
  })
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
    const data = await res.json()
    assert.equal(data.aiAvailable, false)
    assert.equal(data.sections.length, 11)
    assert.equal(await result.locator('[data-topic]').count(), 11)
    for (const s of data.sections) {
      assert.ok(s.factIds.every(id => data.facts[id]?.id === id))
    }
    return data
  }
  const exact = await submit()
  assert.deepEqual(exact.interests, ['LIFE'])
  assert.equal(exact.nameAnalysis, null)
  const panel = result.locator('.name-panel')
  const name = page.locator('#hangul')
  assert.equal(await panel.count(), 0)
  assert.equal(exact.chart.luckCycles[0].startAgeMonths, 96)
  assert.equal(exact.timeAnalysis, null)
  assert.equal(await result.locator('ol li').count(), 8)
  const card = topic => result.locator('[data-topic=' + topic + ']')
  for (const s of exact.sections) {
    const panel = card(s.topic)
    if (!await panel.evaluate(el => el.open)) await panel.locator(':scope > summary').click()
    assert.ok((await panel.innerText()).length > 30)
    assert.ok(await panel.locator('[data-fact]').count())
  }
  for (let month = 1; month <= 12; month++) {
    await card('MONTHS').locator('select').selectOption(String(month))
    assert.equal(await card('MONTHS').locator('.period').count(), exact.months[month - 1].segments.length)
  }
  assert.equal(await card('CYCLES').locator('.period').count(), 8)
  await name.fill('김 민수')
  assert.equal(await result.count(), 0)
  await page.locator('.submit').click()
  assert.match(await page.getByRole('alert').innerText(), /1~10음절/)
  await name.fill('김민수'.normalize('NFD'))
  const named = await submit()
  assert.deepEqual(named.nameAnalysis.syllables.map(s => s.initial), ['ㄱ', 'ㅁ', 'ㅅ'])
  assert.deepEqual(named.nameAnalysis.syllables.map(s => s.element), ['wood', 'water', 'metal'])
  assert.deepEqual(named.facts, exact.facts)
  assert.deepEqual(named.sections, exact.sections)
  assert.deepEqual({ ...named.chart, asOf: exact.chart.asOf }, exact.chart)
  assert.ok(!JSON.stringify(named).includes('김민수'))
  assert.match(await panel.innerText(), /사주와 이름 함께 보기/)
  assert.equal(await panel.locator('.sound-link').count(), 5)
  await name.fill('이')
  assert.equal(await result.count(), 0)
  await submit()
  assert.match(await panel.innerText(), /한 음절/)
  await name.fill('까따빠싸짜아김민수이')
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
    assert.equal(await panel.locator('.sound-link').count(), 19)
    assert.ok(await panel.evaluate(el => el.scrollWidth <= el.clientWidth))
    await result.locator('#calculations > summary').click()
    assert.match(await result.innerText(), /오행 분포 범위/)
  }
  await page.locator('#mode').selectOption('UNKNOWN')
  await page.locator('[name=day]').fill('04')
  const all = await submit()
  assert.equal(all.nameAnalysis.dayLinks.length, 10)
  assert.equal(all.timeAnalysis.directions.length, 2)
  await result.locator('.context a').click()
  assert.match(await result.innerText(), /순행 또는 역행/)
  await card('CYCLES').locator(':scope > summary').click()
  for (const [i, route] of all.cycleAnalysis.routes.entries()) {
    await card('CYCLES').locator('select').selectOption(String(i))
    assert.ok((await card('CYCLES').locator('.period').first().innerText())
      .includes(all.facts[route.periods[0][0]].value))
  }
  assert.ok(await result.evaluate(el => el.scrollWidth <= el.clientWidth))
  await name.fill('')
  assert.equal(await result.count(), 0)
  await page.locator('#basis').selectOption('OMIT')
  assert.equal((await submit()).cycleAnalysis.status, 'OMITTED')
  assert.equal(await panel.count(), 0)
  await card('CYCLES').locator(':scope > summary').click()
  assert.match(await card('CYCLES').innerText(), /생략/)
  await page.locator('#basis').selectOption('MALE')
  await page.locator('#mode').selectOption('EXACT')
  await page.locator('[name=clock]').fill('17:27')
  assert.equal((await submit()).cycleAnalysis.status, 'UNKNOWN')
  await card('CYCLES').locator(':scope > summary').click()
  assert.match(await card('CYCLES').innerText(), /확정할 수 없어요/)
  assert.deepEqual(external, [])
  assert.ok(urls.every(url => !decodeURIComponent(url).normalize('NFC').includes('김민수')))
  assert.ok(await page.evaluate(() => !JSON.stringify([localStorage, sessionStorage]).normalize('NFC').includes('김민수')))
  assert.deepEqual(errors, [])
  console.log('Edge desktop exact, v1 parity, mobile four bands + unknown passed')
} finally {
  await browser.close()
}
