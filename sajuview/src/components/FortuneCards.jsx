import { useState } from 'react'
import { families, focusQuestions, focusTips, interests, reading, theme, titles } from './readingText'
import Symbol from './Symbol'
import NamePanel from './NamePanel'

const positions = { year: '연주', month: '월주', day: '일주', hour: '시주',
  annual: '세운', monthly: '월운', cycle: '대운' }
const rules = { PILLAR: '간지', MAIN: '지장간 본기', HIDDEN: '지장간', STEM_JOIN: '천간오합',
  BRANCH_JOIN: '지지육합', CLASH: '지지육충', TRANSIT: '간지', BOUNDARY: '절입 경계', UNAVAILABLE: '산출 불가' }
const states = { COMMON: '공통', CONDITIONAL: '조건부', UNKNOWN: '미확정', OMITTED: '선택 생략' }
const local = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', year: 'numeric', month: 'numeric', day: 'numeric',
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
    {f.status === 'UNKNOWN' ? <p>절기가 바뀌는 시각이 계산 방식에 따라 달라 이 구간은 풀이를 보류해요.</p> : <>
      <strong>{f.status === 'CONDITIONAL' && '이 경로라면 · '}{f.value} · {f.tenGod} · {family[1]}</strong>
      <p>{family[4]}</p>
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
    <div className="timeline">{segments.map(s => <div key={s.start}>
      <small>{local.format(new Date(s.start))} ~ {local.format(new Date(s.end))} 직전</small>
      <Period ids={s.factIds} facts={data.facts} />
    </div>)}</div>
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
    <label>첫 대운이 시작되는 조건
      <select value={index} onChange={e => setIndex(Number(e.target.value))}>
        {routes.map((r, i) => <option key={i} value={i}>
          {r.monthPillar} · {r.direction === 'FORWARD' ? '순행' : '역행'} · {r.starts.join(' 또는 ')}개월
        </option>)}
      </select>
    </label>
    {status === 'CONDITIONAL' && <p>선택한 조건에서 가능한 흐름입니다. 실제 출생 시각은 알 수 없어요.</p>}
    <div className="timeline">{route.periods.map((ids, i) => <div key={i}>
      <small>{i + 1}번째 대운 · 출생 후 {route.starts.map(a => Math.floor(a / 12) + 10 * i + '년 ' + a % 12 + '개월').join(' 또는 ')}부터 10년</small>
      <Period ids={ids} facts={data.facts} />
    </div>)}</div>
  </>
}

function Card({ topic, items, data, focus }) {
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
      <strong className="headline">{topic === 'STRENGTHS' && '강점 · '}{text[0]}</strong>
      <p>{text[1]} {focus && focusQuestions[focus]}</p>
      {text[3] && <p className="caution"><b>기억할 점</b> {text[3]}</p>}
      <div className="action"><b>{focus ? interests[focus] + ' 실천 제안' : '해 볼 일'}</b>
        <p>{focus ? focusTips[focus] : text[2]}</p>
        {focus && <p>{text[2]}</p>}
      </div>
    </> : <p>입춘 경계여서 올해의 간지를 확정할 수 없어요. 경계가 지난 뒤 다시 확인해 보세요.</p>}
    {conditional ? <p className="condition">조건부 · 일부 출생 시각에서는 ‘{families[theme(conditional)][1]}’도
      살펴볼 수 있어요. 해당하는 글자는 아래 근거에서 확인하세요.</p>
      : items.some(f => f.status === 'CONDITIONAL') && <p>시간에 따라 달라지는 합과 충은 공통 해석에서 제외했어요.</p>}
    {text && items.some(f => f.status === 'UNKNOWN') && <p>경계에서 미확정인 기둥은 해석에 쓰지 않았어요.</p>}
    <Evidence items={anchor ? [anchor, ...items.filter(f => f !== anchor)] : items} />
  </>
}

const icons = {
  OVERVIEW: 'LIFE', PERSONALITY: 'moon', STRENGTHS: 'GROWTH', MONTHS: 'YEAR',
  PRACTICE: 'GROWTH', CYCLES: 'moon',
}

export default function FortuneCards({ data }) {
  const selected = data.interests ?? ['LIFE']
  function panel({ topic, factIds }) {
    const icon = icons[topic] || topic
    const focus = !['MONTHS', 'PRACTICE'].includes(topic) && selected.includes(icon) ? icon : null
    return <details key={topic} data-topic={topic} className={focus ? 'focused' : ''}
      open={topic === 'OVERVIEW' || Boolean(focus)}>
      <summary><Symbol name={icon} />{titles[topic]}
        {focus && <small>{interests[focus]}</small>}
      </summary>
      <Card topic={topic} focus={focus} items={factIds.map(id => data.facts[id])} data={data} />
    </details>
  }
  const topics = data.sections.filter(s => s.topic !== 'PRACTICE')
  return <section className="readings">
    {panel(topics[0])}
    {data.timeAnalysis && <p className="context">출생 시간이 정확하지 않아 공통된 특징부터 풀었어요.
      시간에 따라 달라지는 부분에는 ‘조건부’를 표시했습니다. <a href="#calculations"
        onClick={() => { document.getElementById('calculations').open = true }}>시간별 차이 보기</a></p>}
    {data.chart.warnings.includes('TERM_AMBIGUOUS') && !data.timeAnalysis &&
      <p className="context">절기가 바뀌는 시점과 겹쳐요. 미확정인 기둥은 풀이에서 제외했습니다.</p>}
    <div className="topics">{topics.slice(1).map(panel)}</div>
    {data.nameAnalysis && <NamePanel analysis={data.nameAnalysis} facts={data.facts} />}
    {panel(data.sections.find(s => s.topic === 'PRACTICE'))}
  </section>
}
