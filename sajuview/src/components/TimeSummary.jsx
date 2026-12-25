const flags = {
  GAP: '당시 시계가 앞으로 바뀌어 존재하지 않은 시간은 제외했어요.',
  OVERLAP: '시계를 뒤로 돌려 반복된 시각은 각각의 실제 시간으로 비교했어요.',
  PARTIAL_DAY: '오늘은 지금까지 지난 시간만 반영했어요.',
  TERM_BOUNDARY: '절기가 바뀌는 때라 두 계산 기준에 따라 시간이 겹칠 수 있어요.',
  ANNUAL_AMBIGUOUS: '현재 입춘 경계에 있어 세운을 확정할 수 없어요.',
}

function Pair({ item }) {
  return <span><b>{item.pillar.stem}{item.pillar.branch}</b> · {item.tenGods.stem} / {item.tenGods.branch}</span>
}

function windowText(w, overlap) {
  const offset = overlap ? ' (UTC+' + w.offsetSeconds / 3600 + ')' : ''
  return w.start + ' – ' + w.end.replace('.000001', '까지') + offset
}

export default function TimeSummary({ result, positions, elements, age }) {
  const { common, conditional, coverageWarnings, unresolved, elementsByType,
    directions, startAgeMonthsOptions: ages } = result
  const messages = [...coverageWarnings, ...unresolved].filter(key => flags[key])
  const overlap = coverageWarnings.includes('OVERLAP')
  const continuous = ages.at(-1) - ages[0] === ages.length - 1
  return <>
    <section>
      <h3>공통으로 확인되는 결과</h3>
      <p>{result.mode === 'RANGE' ? '선택한 시간대' : '이날'}에 언제 태어났어도 같은 기둥입니다.
        각 기둥 옆에는 천간과 지지의 십성을 순서대로 표시했어요.</p>
      <div className="facts">{Object.entries(common).map(([key, item]) =>
        <div key={key}><small>{positions[key]}</small><Pair item={item} /></div>)}</div>
    </section>
    <section>
      <h3>시간에 따라 달라지는 결과</h3>
      {messages.length > 0 && <ul className="notice">{messages.map(key =>
        <li key={key}>{flags[key]}</li>)}</ul>}
      <p>{Object.keys(conditional).length
        ? '출생 시각이 더 정확해야 다음 기둥을 확정할 수 있어요. 각 구간은 끝 시각 직전까지입니다.'
        : '비교할 수 있는 시간 안에서는 모든 기둥이 같아요.'}</p>
      {Object.entries(conditional).map(([key, items]) => <details key={key} open={items.length <= 4}>
        <summary>{positions[key]} · 시간별 기둥과 십성</summary>
        {items.map(item => <div className="option" key={item.pillar.stem + item.pillar.branch}>
          <Pair item={item} />
          <small>{item.windows.map(w => windowText(w, overlap)).join(', ')}</small>
        </div>)}
      </details>)}
    </section>
    <section>
      <h3>오행 분포 범위</h3>
      <p>여덟 글자에서 각 오행이 가장 적을 때와 많을 때입니다. 최댓값이 동시에 나타나지는 않을 수 있어요.</p>
      <div className="facts">{elements.map(([key, name, glyph]) => {
        const { min, max } = elementsByType[key]
        return <div className={key} key={key}><small>{name} {glyph}</small><b>{min === max ? min : min + '–' + max}개</b></div>
      })}</div>
    </section>
    <section>
      <h3>첫 대운의 시작</h3>
      {ages.length ? <>
        <p>대운이 흐르는 방향은 {directions.length > 1 ? '출생 시각에 따라 순행 또는 역행으로 달라져요.'
          : directions[0] === 'FORWARD' ? '순행(앞으로)입니다.' : '역행(거꾸로)입니다.'}</p>
        <strong>출생 후 {continuous && ages.length > 1
          ? age(ages[0]) + ' ~ ' + age(ages.at(-1)) : ages.map(age).join(' 또는 ')}</strong>
        {ages.length > 1 && <p>시각에 따라 시작 시기가 달라져 한 시점으로 확정할 수 없어요.</p>}
      </> : <p>대운 계산 기준을 선택하면 시작 시기를 확인할 수 있어요.</p>}
    </section>
  </>
}
