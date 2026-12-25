import { useEffect, useRef, useState } from 'react'
import { analyze } from '../api'
import Chart from '../components/Chart'
import Symbol from '../components/Symbol'
import { interests } from '../components/readingText'

export default function Home() {
  const [lunar, setLunar] = useState(false)
  const [mode, setMode] = useState('EXACT')
  const [choices, setChoices] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState(null)
  const pending = useRef(false)

  useEffect(() => {
    if (!result) return
    const panel = document.getElementById('result')
    panel.focus({ preventScroll: true })
    panel.scrollIntoView({ block: 'start' })
  }, [result])

  function clearResult() {
    setResult(null)
    setError('')
  }

  function toggle(code) {
    clearResult()
    setChoices(prev => prev.includes(code) ? prev.filter(i => i !== code)
      : prev.length < 2 ? [...prev, code] : prev)
  }

  async function submit(event) {
    event.preventDefault()
    if (pending.current) return
    const data = new FormData(event.currentTarget)
    const hangul = event.currentTarget.elements.namedItem('hangul').value.normalize('NFC')
    if (hangul && !/^[가-힣]{1,10}$/u.test(hangul)) {
      setError('이름은 띄어쓰기 없이 한글 1~10음절로 입력하거나 비워 주세요.')
      document.getElementById('hangul').focus()
      return
    }
    const birth = {
      calendar: lunar ? 'LUNAR' : 'SOLAR',
      date: { year: +data.get('year'), month: +data.get('month'), day: +data.get('day') },
      leapMonth: lunar && data.has('leap'),
      birthTime: data.get('clock'), timeZone: 'Asia/Seoul', directionBasis: data.get('basis'),
    }
    clearResult()
    pending.current = true
    setLoading(true)
    try {
      setResult(await analyze({ birth, timeMode: mode, timeBand: data.get('band'),
        name: hangul ? { hangul } : undefined, interests: choices }))
    } catch (e) {
      setError(e.name === 'Error' ? e.message : '연결이 지연되고 있어요. 입력한 정보는 그대로 두었으니 다시 시도해 주세요.')
    } finally {
      pending.current = false
      setLoading(false)
    }
  }

  return <>
    <div className="start" id="birth">
      <div className="intro">
        <span className="eyebrow">四 柱 八 字</span>
        <h1>나의 사주 이야기</h1>
        <p>태어난 날에 담긴 나의 성향과<br/>관심 분야의 운을 살펴보세요.</p>
      </div>
      <form onSubmit={submit} onChange={clearResult} aria-busy={loading} autoComplete="off">
        <div className="title"><h2>출생 정보</h2><small>대한민국 출생 기준</small></div>
        <fieldset disabled={loading}>
          <div className="group">
            <div className="line"><label htmlFor="year">생년월일 <em>필수</em></label>
              <div className="switch" role="group" aria-label="달력 선택">
                {['양력', '음력'].map((label, i) => <button key={label} type="button"
                  aria-pressed={lunar === Boolean(i)}
                  onClick={() => { setLunar(Boolean(i)); clearResult() }}>{label}</button>)}
              </div>
            </div>
            <div className="date">
              <input id="year" name="year" aria-label="출생 연도" inputMode="numeric"
                pattern="[0-9]{4}" maxLength="4" placeholder="연도 4자리" required />
              <input name="month" aria-label="출생 월" inputMode="numeric"
                pattern="0?[1-9]|1[0-2]" maxLength="2" placeholder="월" required />
              <input name="day" aria-label="출생 일" inputMode="numeric"
                pattern="0?[1-9]|[12][0-9]|3[01]" maxLength="2" placeholder="일" required />
            </div>
            {lunar && <label className="leap"><input type="checkbox" name="leap" /> 윤달에 태어났어요</label>}
          </div>
          <div className="group">
            <div className="line"><label htmlFor="mode">출생 시간 <small>모름 가능</small></label></div>
            <div className="time">
              <select id="mode" value={mode} onChange={e => setMode(e.target.value)}>
                <option value="EXACT">정확한 시간</option>
                <option value="RANGE">대략적인 시간</option>
                <option value="UNKNOWN">시간 모름</option>
              </select>
              {mode === 'EXACT' && <input type="time" aria-label="출생 시각" name="clock" required />}
              {mode === 'RANGE' && <select aria-label="출생 시간대" name="band" required defaultValue="">
                <option disabled value="">시간대 선택</option>
                <option value="DAWN">새벽 · 00~06시 전</option>
                <option value="MORNING">오전 · 06~12시 전</option>
                <option value="AFTERNOON">오후 · 12~18시 전</option>
                <option value="EVENING">저녁 · 18~24시 전</option>
              </select>}
              {mode === 'UNKNOWN' && <small>하루 동안 공통인 특징을 찾아요.</small>}
            </div>
          </div>
          <div>
            <label htmlFor="basis">대운 계산 기준 <small>선택</small></label>
            <select name="basis" id="basis" defaultValue="OMIT" aria-describedby="basis-help">
              <option value="OMIT">선택 안 함</option>
              <option value="MALE">남성 기준</option>
              <option value="FEMALE">여성 기준</option>
            </select>
            <small id="basis-help">10년 단위 운의 방향을 정해요.</small>
          </div>
          <div>
            <label htmlFor="hangul">한글 이름 <small>선택</small></label>
            <input id="hangul" type="text" autoComplete="off" spellCheck={false}
              aria-describedby="name-help" placeholder="성 포함 한글 1~10음절" />
            <small id="name-help">띄어쓰기 없이 쓰면 초성도 풀어 드려요.</small>
          </div>
          <div className="pick" role="group" aria-labelledby="pick-title" aria-describedby="pick-hint">
            <div className="line">
              <h3 id="pick-title">무엇이 궁금하세요? <small>선택</small></h3>
              <small role="status">{choices.length} / 2</small>
            </div>
            <p id="pick-hint">{choices.length === 2 ? '두 가지를 골랐어요. 다른 분야를 고르려면 하나를 해제해 주세요.'
              : '두 개까지 먼저 볼 수 있어요. 비워 두면 전반적인 인생을 살펴봐요.'}</p>
            <div className="chips">
              {Object.entries(interests).map(([code, label]) => {
                const active = choices.includes(code)
                return <button key={code} type="button" data-interest={code} aria-pressed={active}
                  disabled={!active && choices.length === 2} onClick={() => toggle(code)}>
                  <Symbol name={active ? 'check' : code} />{label}
                </button>
              })}
            </div>
          </div>
          <button className="submit" type="submit">{loading ? '풀이를 준비하고 있어요…' : '나의 사주 보기'}
            {!loading && <Symbol name="arrow" />}</button>
        </fieldset>
        {error && <p role="alert">{error}</p>}
        <div className="privacy" role="status"><Symbol name="lock" />
          {loading ? '계산 중입니다. 잠시만 기다려 주세요.' : '입력 정보는 풀이에만 사용하고 저장하지 않아요.'}</div>
      </form>
    </div>
    {result && <Chart result={result} />}
    <details id="guide" onToggle={e => { if (e.currentTarget.open) e.currentTarget.scrollIntoView({ block: 'nearest' }) }}>
      <summary>계산 기준과 개인정보 안내</summary>
      <p>양력 1901년 1월 1일부터 오늘까지 한국 음력과 윤달을 지원합니다. 태어난 날은 세 기둥을, 시간은 네 번째 기둥을 구하는 데 씁니다. 출생 당시 한국 표준시를 적용하며 경도 보정은 하지 않습니다.</p>
      <p>연주와 세운은 입춘, 월주는 절입, 일주는 자정에 바뀝니다. 시간을 모르면 가능한 시간대의 공통점과 달라지는 부분을 나눠 보여 드립니다.</p>
      <p>이름은 초성 비교에, 관심 분야는 풀이 순서와 실천 제안에만 씁니다. 입력과 결과는 영속 저장하지 않으며 외부 AI로 보내지 않습니다. 전통 명리학·성명학을 활용한 오락용 풀이입니다.</p>
    </details>
  </>
}
