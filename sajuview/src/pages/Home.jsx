import { useState } from 'react'
import { analyze } from '../api'
import Chart from '../components/Chart'

export default function Home() {
  const [lunar, setLunar] = useState(false)
  const [unknown, setUnknown] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [chart, setChart] = useState(null)

  function clearResult() {
    setChart(null)
    setError('')
  }

  async function submit(event) {
    event.preventDefault()
    if (loading) return
    const data = new FormData(event.currentTarget)
    const birth = {
      calendar: lunar ? 'LUNAR' : 'SOLAR',
      date: { year: +data.get('year'), month: +data.get('month'), day: +data.get('day') },
      leapMonth: lunar && data.has('leap'),
      birthTime: unknown ? null : data.get('clock'),
      timeZone: 'Asia/Seoul',
      directionBasis: data.get('basis'),
    }
    clearResult()
    setLoading(true)
    try {
      setChart(await analyze(birth))
      requestAnimationFrame(() => document.getElementById('result')?.focus())
    } catch (e) {
      setError(e.name === 'Error' ? e.message : '서비스 연결을 확인한 뒤 다시 시도해 주세요.')
    } finally {
      setLoading(false)
    }
  }

  return <>
    <div className="intro">
      <span>四 柱 八 字</span>
      <h1>나의 사주팔자</h1>
      <p>태어난 날과 시간으로 오행과 운의 흐름을 살펴보세요.</p>
    </div>
    <form id="birth" onSubmit={submit} onChange={clearResult} aria-busy={loading}>
      <div className="title"><h2>출생 정보</h2><small>대한민국 출생 기준</small></div>
      <fieldset disabled={loading}>
        <div className="group">
          <div className="line"><label htmlFor="year">생년월일</label>
            <div className="switch" role="group" aria-label="달력 선택">
              {lunar && <label><input type="checkbox" name="leap" /> 윤달</label>}
              {['양력', '음력'].map((label, i) => <button key={label} type="button"
                aria-pressed={lunar === Boolean(i)}
                onClick={() => { setLunar(Boolean(i)); clearResult() }}>{label}</button>)}
            </div>
          </div>
          <div className="date">
            <input id="year" name="year" aria-label="출생 연도" inputMode="numeric"
              pattern="[0-9]{4}" maxLength="4" placeholder="YYYY" required />
            <input name="month" aria-label="출생 월" inputMode="numeric"
              pattern="0?[1-9]|1[0-2]" maxLength="2" placeholder="MM" required />
            <input name="day" aria-label="출생 일" inputMode="numeric"
              pattern="0?[1-9]|[12][0-9]|3[01]" maxLength="2" placeholder="DD" required />
          </div>
        </div>
        <div className="group">
          <div className="line"><label htmlFor="clock">출생 시간</label>
            <label><input type="checkbox" name="unknown" checked={unknown}
              onChange={e => setUnknown(e.target.checked)} /> 시간 모름</label>
          </div>
          <input type="time" id="clock" name="clock" disabled={unknown} required={!unknown} />
        </div>
        <div className="basis">
          <label htmlFor="basis">대운 계산 기준 <small>선택</small></label>
          <select name="basis" id="basis" defaultValue="OMIT">
            <option value="OMIT">선택 안 함</option>
            <option value="MALE">남성 기준</option>
            <option value="FEMALE">여성 기준</option>
          </select>
        </div>
        <p className="hint">출생 시간과 계산 기준을 모두 선택하면 10년 단위의 대운도 볼 수 있어요.</p>
        <button className="submit" type="submit">{loading ? '계산 중…' : '사주 계산하기'} <span aria-hidden="true">→</span></button>
      </fieldset>
      {error && <p role="alert">{error}</p>}
    </form>
    {chart && <Chart chart={chart} />}
    <details>
      <summary>계산 기준과 개인정보 안내</summary>
      <p>양력 1901년 1월 1일부터 오늘까지, 한국 음력과 윤달을 지원합니다. 출생 당시 한국 표준시를 적용하며 경도 보정은 하지 않습니다.</p>
      <p>연주와 세운은 입춘, 월주는 절입, 일주는 자정에 바뀝니다. 시간이 없거나 경계에 걸리면 확정된 부분만 표시합니다.</p>
      <p>입력과 결과를 저장하지 않습니다. 전통적인 사주 규칙을 바탕으로 한 참고용 결과입니다.</p>
    </details>
  </>
}
