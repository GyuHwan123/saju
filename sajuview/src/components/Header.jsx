import { Link } from 'react-router-dom'

export default function Header() {
  return <header className="header">
    <Link to="/" aria-label="사주록 홈"><span>四</span> 사주록</Link>
    <a href="#birth">만세력</a>
  </header>
}
