// The order follows the five relationship families, not a ranking.
export const families = [
  ['비견 겁재', '주도성', '스스로 결정하는 힘', '혼자 결론을 서두르는 습관', '내가 정할 일과 협의할 일을 나눠 보세요.'],
  ['식신 상관', '표현', '생각을 구체적으로 보여 주는 힘', '말이 앞서서 놓치는 부분', '아이디어 하나를 짧은 글이나 그림으로 남겨 보세요.'],
  ['편재 정재', '자원 관리', '시간과 물건의 쓰임을 살피는 힘', '실용성에만 집중하는 습관', '하루 동안 시간을 어디에 썼는지 적어 보세요.'],
  ['편관 정관', '책임', '약속을 꾸준히 지키는 힘', '혼자 부담을 떠안는 습관', '맡은 일 하나의 범위와 마감일을 다시 정해 보세요.'],
  ['편인 정인', '배움', '자료를 모아 맥락을 읽는 힘', '준비가 길어져 시작을 미루는 습관', '새로 배운 한 가지를 작은 과제에 적용해 보세요.'],
]

export const titles = {
  OVERVIEW: '종합 운세', PERSONALITY: '성격과 기질', STRENGTHS: '강점과 약점',
  CAREER: '직업운과 일하는 방식', MONEY: '재물운과 경제생활', LOVE: '연애운',
  SOCIAL: '인간관계운', YEAR: '올해의 운세', MONTHS: '월별 운세',
  CYCLES: '대운과 인생의 흐름', PRACTICE: '실천 조언과 전통 개운법',
}

export function theme(fact) {
  return families.findIndex(([names]) => names.split(' ').includes(fact?.tenGod))
}

const work = ['스스로 순서를 정할 수 있는 업무', '시제품이나 글로 결과를 보여 주는 업무',
  '시간과 물자를 배분하는 업무', '기준을 세우고 품질을 확인하는 업무', '조사하고 지식을 정리하는 업무']
const love = ['혼자만의 시간을 얼마나 원하는지', '애정을 어떤 말과 행동으로 표현하는지',
  '함께 보내는 시간에 어떤 의미를 두는지', '서로에게 기대하는 약속은 무엇인지', '어떤 방식으로 이야기를 들어 주길 원하는지']
const money = ['내 기준과 주변의 소비 기준을 구분', '기분에 따른 지출을 기록',
  '자주 쓰는 물건과 사 놓고 쓰지 않는 물건을 구분', '정기적으로 나가는 비용의 목적을 확인', '물건을 고를 때 참고하는 정보의 출처를 확인']
const social = ['서로 맡고 싶은 역할', '각자 편하게 의견을 말할 방법', '함께 쓸 수 있는 시간과 공간',
  '누구에게 어떤 책임이 있는지', '서로가 알고 있는 정보의 차이']
const ritual = ['책상에 나만의 작은 공간 만들기', '바라는 일을 종이에 써 보기', '오래 쓰지 않은 물건 정리하기',
  '하루를 시작할 때 주변 정돈하기', '조용한 곳에서 하루를 돌아보기']

export function reading(topic, anchor, facts) {
  const i = theme(anchor)
  if (i < 0) return null
  const [, name, strength, caution, action] = families[i]
  const position = { year: '연', month: '월', day: '일', hour: '시' }[anchor.source]
  const base = anchor.source === 'annual' ? '현재 세운의 천간'
    : position + ({ PILLAR: '간', MAIN: '지의 본기', HIDDEN: '지의 지장간' }[anchor.rule])
  const reason = base + '에서 확인한 십성은 ' + anchor.tenGod + '입니다. 전통적으로 ‘' + name + '’ 주제로 풀어볼 수 있어요.'
  const clash = facts.some(f => f.status === 'COMMON' && f.rule === 'CLASH')
  const join = facts.some(f => f.status === 'COMMON' && f.rule.endsWith('JOIN'))
  const relation = clash ? '충은 서로 다른 요구를 알아차리는 계기로 읽어 봅니다.'
    : join ? '합은 서로 맞춰 갈 부분을 찾는 상징으로 읽어 봅니다.' : '실제 관계는 상대의 생각과 상황에 따라 달라져요.'
  return {
    OVERVIEW: [name + '에 초점을 두고 일상을 돌아보세요.', reason + ' 일지는 태어난 날의 아래 글자로, 시간이 달라져도 이 풀이의 기준은 같아요.', action],
    PERSONALITY: [strength + '에 주목해 보세요.', reason + ' 익숙한 자리와 낯선 자리에서 이 모습이 어떻게 달라지는지 떠올려 보세요.', '최근에 편안했던 상황과 긴장했던 상황을 하나씩 적어 보세요.'],
    STRENGTHS: [strength + '도 때로는 조절이 필요해요.', reason + ' 반대로 ' + caution + '이 나타나는지도 살펴볼 수 있어요.', '잘한 일 한 가지와 다음에 다르게 해 볼 점 한 가지를 짝지어 보세요.'],
    CAREER: [work[i] + '를 탐색해 보세요.', reason + ' 직업을 정하는 기준으로 삼기보다 어떤 작업을 할 때 집중이 잘됐는지 돌아보세요.', '이번 주 업무 한 가지를 작은 실험으로 정하고 끝난 뒤 만족스러웠던 과정을 적어 보세요.'],
    MONEY: ['소비 습관을 ‘' + name + '’의 관점에서 살펴보세요.', reason + ' 재산이나 수익의 크기는 이 정보로 알 수 없어요.', money[i] + '해 보세요.'],
    LOVE: [love[i] + ' 이야기해 보세요.', reason + ' ' + relation, '자신의 답을 먼저 말하고 상대에게도 같은 질문을 건네 보세요.'],
    SOCIAL: ['함께 이야기할 주제는 ‘' + social[i] + '’입니다.', reason + ' ' + relation, '다음 모임에서 서로 이해한 내용을 한 문장씩 확인해 보세요.'],
    YEAR: ['올해의 점검 주제는 ' + name + '입니다.', reason + ' 연운은 입춘에 바뀌므로 양력 1월에는 전년도 흐름이 이어질 수 있어요.', action],
    PRACTICE: [ritual[i], reason + ' 전통 개운법의 취지를 일상 습관으로 풀어 본 예시예요. 운을 바꾸는 효과는 확인되지 않았어요.', '비용을 들이지 않고 오늘 5분만 해 본 뒤 어떤 기분이 들었는지 기록해 보세요.'],
  }[topic]
}
