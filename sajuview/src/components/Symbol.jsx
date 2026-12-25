const paths = {
  LIFE: 'M12 2Q12 12 2 12Q12 12 12 22Q12 12 22 12Q12 12 12 2ZM4 3v4M2 5h4M20 17v4M18 19h4',
  CAREER: 'M3 7h18v13H3zM8 7V4h8v3M3 11l9 3 9-3M12 12v4',
  MONEY: 'M3 6l14-3v3M3 6h17v14H3zM21 11h-6a2 2 0 0 0 0 5h6zM16 13.5h.2',
  LOVE: 'M12 21L4 13C-3 5 8 1 12 8C16 1 27 5 20 13Z',
  SOCIAL: 'M9 13a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM2 21a7 7 0 0 1 14 0M16 5a4 4 0 0 1 0 8M17 15q5 1 5 6',
  GROWTH: 'M12 21V10Q2 10 3 3Q12 3 12 10ZM12 16Q12 7 22 7Q22 16 12 16ZM6 21h12',
  YEAR: 'M3 5h18v16H3zM7 3v5M17 3v5M3 10h18M8 14h2M14 14h2M8 17h2',
  lock: 'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 14v3',
  check: 'M4 12l5 5L20 6',
  arrow: 'M4 12h16M14 5l7 7-7 7',
  moon: 'M19 16A10 10 0 0 1 8 4a9 9 0 1 0 11 12Z',
  book: 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5Q17 3 12 6v14',
}

export default function Symbol({ name }) {
  return <svg className="symbol" viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={paths[name]}/>
  </svg>
}
