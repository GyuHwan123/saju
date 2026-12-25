import TimeSummary from './TimeSummary'
import FortuneCards from './FortuneCards'

const positions = { year: '연주', month: '월주', day: '일주', hour: '시주' }
const warnings = {
  UNKNOWN_TIME: '출생 시간을 몰라 시주와 대운은 제외했습니다.',
  TERM_AMBIGUOUS: '절기가 바뀌는 시점과 겹쳐 확정할 수 없는 기둥과 대운은 비워 두었습니다.',
  DIRECTION_OMITTED: '대운 계산 기준을 선택하지 않아 대운을 생략했습니다.',
  LUCK_AMBIGUOUS: '출생 시각에 따라 대운 시작 월이 달라져 대운을 표시하지 않았습니다.',
  ANNUAL_AMBIGUOUS: '지금은 입춘 경계에 있어 세운을 확정할 수 없습니다.',
}
const elements = [
  ['wood', '목', '木'], ['fire', '화', '火'], ['earth', '토', '土'],
  ['metal', '금', '金'], ['water', '수', '水'],
]

function age(months) {
  return Math.floor(months / 12) + '년 ' + months % 12 + '개월'
}

export default function Chart({ result }) {
  const { chart, timeAnalysis } = result
  const { pillars, tenGods, elements: counts, annualLuck, luckCycles } = chart
  const date = new Date(chart.asOf).toLocaleString('ko-KR', { timeZone: 'Asia/Seoul' })
  return <article className="results" id="result" tabIndex="-1" aria-label="사주 분석 결과">
    <div className="title"><h2>나의 사주 풀이</h2><a href="#birth">입력 수정 ↑</a></div>
    <FortuneCards data={result} />
    <details id="calculations">
    <summary>사주 원국과 계산 결과{timeAnalysis && ' · 시간별 차이'}</summary>
    <small>{date} 기준 · {chart.rulesVersion}</small>
    <p>원국은 태어난 연·월·일·시를 나타낸 표예요. 지지에 담긴 천간을 지장간이라 하며, 그중 대표인 본기를 풀이에 씁니다. 오행 개수에는 다른 지장간을 더하지 않아요.</p>
    {timeAnalysis && <TimeSummary result={timeAnalysis} elements={elements} positions={positions} age={age} />}
    {!timeAnalysis && chart.warnings.length > 0 && <ul className="notice">
      {chart.warnings.map(w => <li key={w}>{warnings[w] || '일부 결과를 확정할 수 없습니다.'}</li>)}
    </ul>}
    {!timeAnalysis && <section>
      <h3>사주팔자와 십성</h3>
      <table>
        <thead><tr><th scope="col">구분</th>{Object.entries(positions).map(([key, label]) =>
          <th scope="col" key={key}>{label}</th>)}</tr></thead>
        <tbody>{['stem', 'branch'].map((part, i) =>
          <tr key={part}><th scope="row">{i ? '지지' : '천간'}<small>십성</small></th>
            {Object.keys(positions).map(key => <td key={key}>
              <strong>{pillars[key]?.[part] ?? '—'}</strong>
              <small>{tenGods[key]?.[part] ?? '미확정'}</small>
            </td>)}
          </tr>)}</tbody>
      </table>
      <p>십성은 일간을 중심으로 천간과 지지의 본기를 비교한 관계입니다.</p>
    </section>}
    <div className="summary">
      {!timeAnalysis && <section>
        <h3>오행 분포 <small>확정된 {counts.total}자 기준</small></h3>
        {elements.map(([key, name, glyph]) => <div className={'bar ' + key} key={key}>
          <span>{name} <b>{glyph}</b></span>
          <div><i style={{ width: (counts[key] / counts.total * 100) + '%' }} /></div>
          <span>{counts[key]}개</span>
        </div>)}
      </section>}
      <section className="annual">
        <h3>세운</h3>
        {annualLuck ? <>
          <small>입춘 기준 {annualLuck.year}년</small>
          <strong>{annualLuck.stem}{annualLuck.branch}</strong>
          <span>십성 · {annualLuck.tenGod}</span>
        </> : <p>입춘 경계 · 미확정</p>}
      </section>
    </div>
    {!timeAnalysis && <section>
      <h3>대운 흐름</h3>
      {luckCycles.length ? <>
        <p>출생 후 각 대운이 시작되는 시점입니다. 한 구간은 10년입니다.</p>
        <ol>{luckCycles.map(cycle => <li key={cycle.startAgeMonths}>
          <strong>{cycle.stem}{cycle.branch}</strong>
          <small>{age(cycle.startAgeMonths)}</small>
        </li>)}</ol>
      </> : <p>대운을 표시할 수 없습니다. 위의 계산 안내를 확인해 주세요.</p>}
    </section>}
    </details>
    <p className="disclaimer">전통 명리학과 성명학에 기반한 오락용 해석입니다. 의료·법률·투자 판단은 전문가와 상의하세요.</p>
    <a href="#birth">출생 정보로 돌아가기 ↑</a>
  </article>
}
