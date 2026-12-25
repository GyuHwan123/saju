import { useState } from 'react'
import { families, reading, theme, titles } from './readingText'

const positions = { year: '연주', month: '월주', day: '일주', hour: '시주',
  annual: '세운', monthly: '월운', cycle: '대운' }
const rules = { PILLAR: '간지', MAIN: '지장간 본기', HIDDEN: '지장간', STEM_JOIN: '천간오합',
  BRANCH_JOIN: '지지육합', CLASH: '지지육충', TRANSIT: '간지', BOUNDARY: '절입 경계', UNAVAILABLE: '산출 불가' }
const states = { COMMON: '공통', CONDITIONAL: '조건부', UNKNOWN: '미확정', OMITTED: '선택 생략' }
const local = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', month: 'numeric', day: 'numeric',
  hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23' })

function Evidence({ items }) {
  return <details className="evidence">
    <summary>계산 근거 보기</summary>
    {items.map(f => <p key={f.id} data-fact={f.id}>
      <b>{states[f.status]}</b> · {f.source.split('/').map(k => positions[k]).join(' ↔ ')} {rules[f.rule]} {
        ['MAIN', 'HIDDEN'].includes(f.rule) ? f.value[0] + ' 속 ' + f.value[1] : f.value}
      {f.tenGod && ' · ' + f.tenGod}
    </p>)}
  </details>
}

function Period({ ids, facts }) {
  const items = ids.map(id => facts[id])
  const f = items[0]
  const family = families[theme(f)]
  return <div className="period">
    {f.status === 'UNKNOWN' ? <p>두 절입 시각이 달라 이 구간의 월운은 보류합니다.</p> : <>
      <strong>{f.status === 'CONDITIONAL' && '이 경로라면 · '}{f.value} · {f.tenGod} · {family[1]}</strong>
      <p>{family[2]}에 주목해 보세요. {family[4]}</p>
    </>}
    <Evidence items={items} />
  </div>
}

function Months({ data }) {
  const [month, setMonth] = useState(() => Number(new Intl.DateTimeFormat('en-US',
    { timeZone: 'Asia/Seoul', month: 'numeric' }).format(new Date(data.chart.asOf))))
  const segments = data.months[month - 1].segments
  return <>
    <label>월별 흐름
      <select value={month} onChange={e => setMonth(Number(e.target.value))}>
        {data.months.map(m => <option key={m.month} value={m.month}>{m.month}월</option>)}
      </select>
    </label>
    {!segments.length && <p>출생 다음 날부터 월별 해석을 제공합니다.</p>}
    {segments.map(s => <div key={s.start}>
      <small>{local.format(new Date(s.start))} ~ {local.format(new Date(s.end))} 직전</small>
      <Period ids={s.factIds} facts={data.facts} />
    </div>)}
  </>
}

function Cycles({ data }) {
  const { routes, status, factIds } = data.cycleAnalysis
  const [index, setIndex] = useState(0)
  if (!routes.length) return <><p>{status === 'OMITTED'
    ? '계산 기준을 선택하지 않아 대운을 생략했어요. 원하면 입력에서 기준을 선택하세요.'
    : '출생 시각이 계산 경계에 걸려 대운을 확정할 수 없어요. 다른 공통 근거를 살펴보세요.'}</p>
    <Evidence items={factIds.map(id => data.facts[id])} /></>
  const route = routes[index]
  return <>
    <label>월주와 첫 대운 시작 시기
      <select value={index} onChange={e => setIndex(Number(e.target.value))}>
        {routes.map((r, i) => <option key={i} value={i}>
          {r.monthPillar} · {r.direction === 'FORWARD' ? '순행' : '역행'} · {r.starts.join(' 또는 ')}개월
        </option>)}
      </select>
    </label>
    {status === 'CONDITIONAL' && <p>선택한 조건에서 가능한 흐름입니다. 실제 출생 시각은 알 수 없어요.</p>}
    {route.periods.map((ids, i) => <div key={i}>
      <small>{i + 1}번째 대운 · 출생 후 {route.starts.map(a => a + 120 * i).join(' 또는 ')}개월부터 10년</small>
      <Period ids={ids} facts={data.facts} />
    </div>)}
  </>
}

function Card({ topic, items, data }) {
  if (topic === 'MONTHS') return <>
    <p>한 달 안에서도 절기가 바뀌면 살펴볼 주제가 달라져요. 서울 시각 기준으로 구간별 제안을 비교해 보세요.</p>
    <Months data={data} />
  </>
  if (topic === 'CYCLES') return <>
    <p>대운은 10년씩 나눠 읽는 전통적인 흐름입니다. 각 시기의 주제를 자신의 경험과 비교해 보세요.</p>
    <Cycles data={data} />
  </>
  const common = items.filter(f => f.status === 'COMMON')
  const anchor = common.find(f => f.rule === 'TRANSIT')
    || (topic === 'MONEY' && common.find(f => ['정재', '편재'].includes(f.tenGod)))
    || (['PERSONALITY', 'CAREER'].includes(topic) && common.find(f => f.rule === 'MAIN' && f.source === 'month'))
    || common.find(f => f.source === 'day' && f.rule === 'MAIN')
  const text = reading(topic, anchor, items)
  const conditional = items.find(f => f.status === 'CONDITIONAL' && f.tenGod)
  return <>
    {text ? <>
      <strong>{text[0]}</strong>
      <p>{text[1]}</p>
      <p className="action">해 볼 일 · {text[2]}</p>
    </> : <p>입춘 경계여서 올해의 간지를 확정할 수 없어요. 경계가 지난 뒤 다시 확인해 보세요.</p>}
    {conditional ? <p>조건부 · {positions[conditional.source]}에서 {rules[conditional.rule]} {
      ['MAIN', 'HIDDEN'].includes(conditional.rule) ? conditional.value[0] + ' 속 ' + conditional.value[1] : conditional.value
    }({conditional.tenGod})에 해당할 때만
      ‘{families[theme(conditional)][1]}’도 함께 살펴볼 수 있어요.</p>
      : items.some(f => f.status === 'CONDITIONAL') && <p>시간에 따라 달라지는 합과 충은 공통 해석에서 제외했어요.</p>}
    {text && items.some(f => f.status === 'UNKNOWN') && <p>경계에서 미확정인 기둥은 해석에 쓰지 않았어요.</p>}
    <Evidence items={items} />
  </>
}

export default function FortuneCards({ data }) {
  return <section className="readings">
    <h3>나의 사주 풀이</h3>
    <p>전통 명리학에 기반한 오락용 해석입니다. 미래를 예측하거나 의료·법률·투자 결정을 내리는 근거로 쓰지 마세요.</p>
    <p>지장간은 지지 안에 담겼다고 보는 천간입니다. 그중 대표인 본기를 풀이에 사용하며 오행 개수는 그대로 유지합니다.</p>
    {data.sections.map(({ topic, factIds }) => <details key={topic} data-topic={topic} open={topic === 'OVERVIEW'}>
      <summary>{titles[topic]}</summary>
      <Card topic={topic} items={factIds.map(id => data.facts[id])} data={data} />
    </details>)}
  </section>
}
