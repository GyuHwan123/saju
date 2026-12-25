const symbols = {
  wood: ['목', '나무 · 자라나는 힘', '새로운 시작'],
  fire: ['화', '불 · 밝음과 온기', '마음을 표현하는 일'],
  earth: ['토', '흙 · 중심과 바탕', '생활의 기반을 다지는 일'],
  metal: ['금', '쇠 · 단단함과 구분', '우선순위를 정하는 일'],
  water: ['수', '물 · 흐름과 유연함', '변화에 맞춰 조정하는 일'],
}
const labels = {
  SAME: '같은 오행', GENERATES: '앞이 뒤를 생함', GENERATED_BY: '뒤가 앞을 생함',
  CONTROLS: '앞이 뒤를 극함', CONTROLLED_BY: '뒤가 앞을 극함',
}

function explanation(link, sources) {
  const { left, right, relation } = link
  const a = symbols[sources[left]][0]
  const b = symbols[sources[right]][0]
  if (relation === 'SAME') return '두 위치에 같은 ' + a + '의 상징이 나타나요.'
  const reverse = relation === 'GENERATED_BY' || relation === 'CONTROLLED_BY'
  const [from, to] = reverse ? [b, a] : [a, b]
  return from + ' → ' + to + (relation.startsWith('GENERAT')
    ? ' · 상생은 한쪽이 다른 쪽의 성장을 돕는 모습에 빗대요.'
    : ' · 상극은 한쪽이 다른 쪽의 움직임을 조절하는 모습에 빗대요.')
}

function Links({ links, sources }) {
  return links.map((link, i) => <div key={link.right} className="sound-link">
    <b>{link.left.startsWith('S') ? '일간' : i + 1 + '번째'} · {link.right.slice(1)}번째 음절</b>
    <p>{explanation(link, sources)}</p>
    <small>{link.left} · {link.right} / {labels[link.relation]}</small>
  </div>)
}

export default function NamePanel({ analysis, facts }) {
  const { dayFactId, dayElement, syllables, elements, adjacent, dayLinks } = analysis
  const stem = facts[dayFactId].value[0]
  const sources = Object.fromEntries(syllables.map(s => [s.id, s.element]))
  sources['S' + dayFactId] = dayElement
  const first = syllables[0].element
  return <section className="readings name-panel" aria-label="성명학 풀이">
    <h2>이름의 발음오행</h2>
    <p>전통 성명학을 활용한 오락용 풀이입니다. 운해식 표기 초성 기준으로 받침과 연음 등 실제 발음 전체를 분석하지 않습니다.</p>
    <h3>이름 구성</h3>
    <div className="facts">{syllables.map((s, i) => <div key={s.id}>
      <small>{i + 1}번째 · {s.id}</small><b>{s.initial} · {symbols[s.element][0]}</b>
    </div>)}</div>
    {Object.entries(symbols).map(([key, [label, image]]) => <p key={key}>
      <b>{label} {elements[key]}개</b> · {image}
    </p>)}
    <details open>
      <summary>이웃한 음절의 관계</summary>
      {adjacent.length ? <Links links={adjacent} sources={sources} />
        : <p>한 음절이라 이웃한 음절끼리의 비교는 없어요.</p>}
    </details>
    <details open>
      <summary>사주와 이름 함께 보기</summary>
      <p>사주의 일간은 태어난 날의 천간입니다. 이 사주의 일간 글자 ‘{stem}’의 오행은 {symbols[dayElement][0]}입니다.</p>
      <p>{dayElement === first
        ? '일간과 첫 음절이 같은 상징을 담고 있어요. ‘' + symbols[first][2] + '’을 일상에서 어떻게 실천하는지 떠올려 보세요.'
        : '일간의 ‘' + symbols[dayElement][2] + '’과 첫 음절의 ‘' + symbols[first][2] + '’을 함께 떠올려 보세요. 두 가지가 모두 필요했던 때가 있었나요?'}</p>
      <Links links={dayLinks} sources={sources} />
    </details>
    <details>
      <summary>계산 근거와 한계</summary>
      <p>사주 근거 S{dayFactId} · 일주 {facts[dayFactId].value}의 첫 글자를 사용했어요.</p>
      <p>성명학 근거 N1부터 · {analysis.ruleVersion} 규칙에 따라 각 음절의 첫 자음을 분류해요. 된소리와 소리 나지 않는 ㅇ도 포함해요.</p>
      <p>관계 근거 · 두 번호는 비교한 위치입니다. 화살표는 생하거나 극하는 쪽에서 상대 쪽을 가리켜요.</p>
      <p>이름과 사주의 오행 개수는 따로 셉니다. 이 비교로 출생 시각, 운명의 변화, 이름의 우열이나 개명 필요성을 판단할 수 없어요.</p>
    </details>
  </section>
}
