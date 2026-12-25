import Symbol from './Symbol'

export default function Header() {
  return <header className="header">
    <a href="#birth" aria-label="사주록 출생 정보"><span>四</span>사주록</a>
    <a href="#guide" onClick={() => { document.getElementById('guide').open = true }}><Symbol name="book" />이용 안내</a>
  </header>
}
