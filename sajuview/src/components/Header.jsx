import { Link } from "react-router-dom";

export default function Header() {
    return (
        <header className="header">
            <h2>사주 프로젝트</h2>

            <nav>
                <Link to="/">홈</Link>
            </nav>
        </header>
    );
}