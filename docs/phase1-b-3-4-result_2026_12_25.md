# Phase 1-B-3-4 관심 분야 및 사용자 경험 개선 결과 (2026-12-25)

refactor/phase1-b-3-3의 bca529d에서 refactor/phase1-b-3-4를 만들었다. [확장 기획](phase1-b-3-expanded-analysis_2026_12_25.md)과 [B-3-3 결과](phase1-b-3-3-result_2026_12_25.md)를 기준으로 선택·정렬·문구·화면을 개선했다. Python 계산 엔진과 사주·성명학 규칙은 그대로다.

## 1. 주요 화면

합성 입력을 사용한 로컬 Edge 화면이다. 스크린샷은 문서 전용으로 프런트 번들에 포함되지 않는다.

![PC 입력 화면](screenshots/b-3-4_2026_12_25/input.png)

![종합 풀이와 먼저 선택한 관심 카드](screenshots/b-3-4_2026_12_25/reading.png)

| 모바일 입력 | 모바일 결과 | 월별 타임라인 |
|---|---|---|
| ![375px 입력 영역](screenshots/b-3-4_2026_12_25/mobile-input.png) | ![375px 결과](screenshots/b-3-4_2026_12_25/mobile-reading.png) | ![12월 절기 전환 사례](screenshots/b-3-4_2026_12_25/timeline.png) |

![전체 음절을 반영한 이름 풀이](screenshots/b-3-4_2026_12_25/name.png)

## 2. 화면과 콘텐츠 결정

- 입력은 생년월일과 시간, 선택하는 대운 기준·한글 이름, 관심 분야 순이다. 달력 전환 시 음력에서만 윤달을 노출한다. 정확한 시간을 모르면 대략적인 범위나 시간 모름을 선택할 수 있다. 이름과 대운 기준은 생략해도 된다. 전송 중 입력을 잠그고 같은 요청의 중복 제출을 막는다. 오류 후 입력은 유지하고 변경 시 예전 풀이를 지운다.
- 휴대폰은 한 열, 큰 화면은 그림과 폼을 좌우로 나눈다. 종이색 바탕과 짙은 녹색, 인장과 산수 풍경을 사용했다. 기존에 설치된 글꼴과 직접 만든 SVG만 사용한다. 오행은 목 녹색, 화 적갈색, 토 황갈색, 금 회청색, 수 파란색에 한글 표기를 함께 쓴다. 선택은 테두리·체크·aria-pressed로 구분한다.
- 결과를 받으면 렌더링 후 결과 제목으로 이동한다. 종합과 관심 카드는 열어 두고 나머지는 사용자가 펼친다. 성격·강약점과 분야별 풀이, 연운·월운·대운, 선택한 이름, 실천 조언, 전문 계산표 순이다. 선택한 주제는 앞으로 옮겨 한 번만 표시한다. 시간별 차이 링크는 접힌 계산표를 열며 기존 원국·십성·오행·세운·대운 및 시간별 후보 근거를 유지한다.
- 반복되던 십성 설명은 카드마다 다시 쓰지 않고 주제별 질문과 구체적인 행동 예시로 바꿨다. 해석의 기준은 [상세 해석 규칙](saju-interpretation-rules-v1_2026_12_25.md)의 공통 근거다. 조건부 근거는 따로 표시하고, 미확정·선택 생략 사유를 구별한다. 월·대운은 시간 순서대로 구간을 표시하며 오차대에는 해석을 보류한다.
- [성명학 규칙](saju-name-analysis-rules-v1_2026_12_25.md)의 첫 음절 중심 질문을 이번 화면에서 확장했다. dayLinks 전체를 같은 오행·상생·상극으로 묶고 실제로 나온 모든 음절의 상징을 첫 등장 순서로 중복 제거해 보여 준다. 각 방향과 근거는 펼침에 남겼다. 전체 이름을 수치로 평가하거나 개명을 권하지 않는다.
- 외부 AI 호출, DB·로그인·영속 저장은 없다. AI_ENABLED=false 방침과 aiAvailable=false, remainingQuestions=0을 유지한다. 개인정보 용도와 오락용 고지, 중요한 판단에 관한 주의를 화면에 표시한다.

## 3. API 계약

POST /api/v1/analyses 및 Python 내부 계약은 변경하지 않았다. POST /api/v2/analyses 요청에 선택적 interests를 추가했다.

```json
{
  "birth": {
    "calendar":"SOLAR", "date":{"year":2000,"month":2,"day":10},
    "leapMonth":false, "birthTime":null, "timeZone":"Asia/Seoul", "directionBasis":"FEMALE"
  },
  "timeMode":"UNKNOWN", "timeBand":null,
  "interests":["CAREER","LOVE"]
}
```

| 표시 | 코드 | 우선 카드 |
|---|---|---|
| 전반적인 인생 | LIFE | OVERVIEW |
| 취업 및 직업 | CAREER | CAREER |
| 재물 및 경제생활 | MONEY | MONEY |
| 연애 및 결혼 | LOVE | LOVE |
| 인간관계 | SOCIAL | SOCIAL |
| 자기계발 | GROWTH | STRENGTHS |
| 올해의 운세 | YEAR | YEAR |

생략 또는 빈 배열은 ["LIFE"]다. 대소문자를 구분하며 최대 2개다. 중복, 3개 이상, 배열 자체의 null, null 원소는 422 INVALID_INTERESTS다. 비배열·숫자·미등록 코드는 400 INVALID_REQUEST다. 잘못된 입력은 Python 호출 전에 거절한다. 기존 이름 선택과 필수 필드 검증은 유지한다.

Spring이 정규화된 interests를 응답하고 기존 sections의 종합을 첫 번째로 고정한다. 그 뒤에 선택 순서대로 관심 카드를 놓고 나머지의 상대 순서를 유지한다. LIFE는 종합에만 반영한다. 예시의 처음 세 카드는 OVERVIEW, CAREER, LOVE다. 관심은 내부 요청 DTO에 포함되지 않는다. React는 해당 카드에 추가 질문과 실천 제안을 붙인다. 주제 수 11개와 계산 참조는 유지한다. 예전 클라이언트가 배열 인덱스에 의존한다면 topic으로 조회하는 편이 안전하다.

## 4. 변경 파일

| 위치 | 파일 및 역할 |
|---|---|
| sajuspring/src/main/java/com/saju | dto/AnalysisV2.java 입력·코드, dto/Reading.java 안정 정렬, controller/AnalysisController.java 공개 응답, service/CalculationClient.java 오류 코드 |
| sajuspring/src/test/java/com/saju | AnalysisTests.java 입력 오류·내부 전달 제외, ReadingTests.java 42개 순서 조합 |
| sajuview/src | pages/Home.jsx, components/Header.jsx, Footer.jsx, Symbol.jsx, assets/dawn.svg, index.css 입력·안내·아이콘·반응형 스타일 |
| sajuview/src/components | Chart.jsx, FortuneCards.jsx, readingText.js, NamePanel.jsx, TimeSummary.jsx 결과 순서·문구·근거·타임라인 |
| 테스트 도구 | sajuview/tests/time-modes.mjs, experience.mjs, sajupython/tools/benchmark_ranges.py. Python 변경은 부하 측정 옵션에 한정 |

## 5. 검증과 대표 사례

- Python 107건, Spring 15건 통과. ESLint와 Vite 프로덕션 빌드 성공. 신규 라이브러리 설치 없음.
- 내장 브라우저가 연결되지 않아 기존 playwright-core와 실제 Edge 헤드리스에서 Vite → Spring → FastAPI를 사용했다. 기존 시간 모드 회귀와 추가 UX 시나리오가 통과했다. 320·375·768·1440px에서 문서와 주요 컨테이너의 가로 넘침을 검사했다. Tab 이동, Space로 버튼 선택, Enter로 카드 열기, 제출 후 초점 이동, 음력 윤달 입력 노출, 두 개 선택 후 나머지 비활성 및 해제, 이름 유무, 12개월·대운 경로·경계·저장소 검사를 포함했다.
- 지연과 503은 브라우저에서 응답을 대기시킨 후 모의했다. 로딩 중 버튼 잠금과 두 번째 제출에도 실제 가로챈 요청이 한 건임을 확인했다. 오류 후 연도 유지와 재제출을 확인했다. 실제 API로 생략과 7개 단일 관심의 기본값·근거 동일성도 확인했다.
- 반복 시험에서 한 차례 재제출 직후 결과 초점 이동이 누락됐다. 단일 애니메이션 프레임에 기대던 코드를 결과 DOM이 준비된 뒤 실행하는 React effect로 바꾸고 UX 시나리오를 연속 두 번 통과했다.
- 단색 조합의 상대 휘도로 계산한 대비는 본문 12.71:1, 보조 글자 6.19:1, 주 버튼 9.93:1, 입력 예시 5.02:1이다. 전체 접근성 인증이나 모든 장치에서의 검증을 의미하지 않는다.

| 입력 사례 | 확인 결과와 남은 개선점 |
|---|---|
| 2000-02-10, 시간 미상, 여성 기준, 취업·연애 | 종합의 주도성, 업무 기준과 품질을 살피는 직업 풀이, 공고 비교 행동을 먼저 확인했다. 출생 시간에 따라 달라지는 정보는 분리했다 |
| 같은 입력에서 올해·자기계발 선택 | 올해와 강점 카드가 먼저 열리고 10분 연습 제안이 나타났다. 요청 시각만 맞춰 비교한 chart와 timeAnalysis, facts, months, cycleAnalysis가 일치했다 |
| 2024-02-10 12:00, 관심 생략, 이름 없음 → 김민수 | LIFE 기본값과 11개 카드, 기존 첫 대운 96개월 유지. 이름을 넣었을 때만 세 초성과 관계를 확인했다 |
| 2024-02-04 미상과 17:27, 대운 기준 생략 | 미상일 때 순·역행 경로가 모두 가능하고 해당 분의 미확정과 사용자 선택 생략은 서로 다른 안내로 나타났다 |
| 2000-02-10, 이름 김민수 | 일간 토와 세 음절 비교에서 상생 1개·상극 2개를 표시했다. 이름 전체의 세 상징과 음절별 근거를 확인했다 |

같은 십성 계열이 이어지면 월별·대운의 실천 문구가 반복될 수 있다. 연애와 관계 카드에서 공통 합충이 같으면 설명 일부가 겹친다. 신규 명리 판정을 추가하지 않고 생활 사례를 다양화하는 일이 남았다. 화면 폭은 브라우저 뷰포트로 모의했으며 실제 휴대폰, 다른 브라우저, 스크린 리더에서의 동작은 미확인이다.

## 6. 성능 및 번들

Windows 로컬, Spring HTTP부터 FastAPI 한 워커와 결과 JSON 확인까지 측정했다. 기존과 같은 5종 출생 요청을 섞어 실행별 10회 예열 후 조건별 100건씩 측정했다. 이름 김민수와 CAREER·GROWTH를 포함한 실행 후 이름과 관심을 모두 생략한 실행을 했다. 이전 수치는 B-3-3의 같은 이름 첫 실행 및 생략 실행이다.

| 조건 | 동시 | p50 ms 이전 → 현재 | p95 ms 이전 → 현재 | Spring 최대 RSS MiB 이전 → 현재 | Python 최대 RSS MiB 이전 → 현재 |
|---|---:|---:|---:|---:|---:|
| 이름·관심 2개 | 1 | 34.27 → 34.62 | 64.13 → 54.52 | 151.59 → 167.87 | 48.20 → 47.93 |
| 이름·관심 2개 | 2 | 43.54 → 43.26 | 53.34 → 62.50 | 151.09 → 175.92 | 48.50 → 48.20 |
| 이름·관심 2개 | 10 | 151.40 → 139.59 | 203.15 → 203.13 | 153.00 → 177.39 | 49.66 → 49.14 |
| 모두 생략 | 1 | 29.45 → 29.68 | 41.83 → 41.24 | 154.54 → 180.07 | 49.68 → 49.14 |
| 모두 생략 | 2 | 42.12 → 41.33 | 54.68 → 59.88 | 154.99 → 180.07 | 49.68 → 49.14 |
| 모두 생략 | 10 | 140.23 → 141.21 | 178.01 → 180.14 | 155.02 → 179.52 | 49.90 → 49.55 |

총 600건 오류 0건. 본문 최소/중앙/최대는 이름·관심 포함 11,375/15,460/30,413바이트, 생략 10,808/14,889/29,844바이트다. 중앙값은 각각 32·21바이트 늘었다. 로컬 p95는 모두 2초 이내다. 약 10ms 간격의 Spring 관측 RSS가 이전보다 높았다. JVM 상태와 실행 순서 영향이 있어 증가 원인은 이 표만으로 판정할 수 없다. 장기 부하·콜드 시작·클라우드 메모리는 미측정이다.

| 프로덕션 자산 | B-3-3 원본 / gzip kB | B-3-4 원본 / gzip kB |
|---|---:|---:|
| JS | 260.99 / 84.75 | 268.76 / 87.58 |
| CSS | 8.13 / 3.04 | 14.98 / 4.96 |

배경 SVG를 CSS 변수에 한 번만 넣어 반복 인라인된 중간 빌드의 CSS 28.92kB를 14.98kB로 줄였다. JS와 CSS gzip 합계 증가는 4.75kB다. 실제 네트워크와 기기별 초기 표시 시간은 별도 측정이 필요하다.

## 7. 실행 및 재현

기존 Python 가상환경, JDK 17 JAVA_HOME, Maven 캐시와 Node 환경에서 각각 저장소 루트 기준 별도 터미널을 사용한다.

```powershell
Set-Location sajupython
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn saju.api:app --port 18002 --no-access-log
```

```powershell
Set-Location sajuspring
$env:PYTHON_API_URL='http://127.0.0.1:18002'
$env:SERVER_ADDRESS='127.0.0.1'
$env:SERVER_PORT='18082'
.\mvnw.cmd -o "-Dmaven.repo.local=$HOME\.m2\repository" test
.\mvnw.cmd -o "-Dmaven.repo.local=$HOME\.m2\repository" spring-boot:run
```

```powershell
Set-Location sajuview
npm.cmd run lint
npm.cmd run build
$env:SPRING_API_URL='http://127.0.0.1:18082'
npm.cmd run dev -- --host 127.0.0.1 --port 15173 --strictPort
```

http://127.0.0.1:15173 에서 확인한다. 기존 Edge와 playwright-core가 있는 sajuview 터미널에서 다음을 실행한다. 외부 설치본이면 NODE_PATH에 해당 node_modules 경로를 지정한다.

```powershell
node tests/time-modes.mjs http://127.0.0.1:15173
node tests/experience.mjs http://127.0.0.1:15173
```

experience.mjs에 URL 다음 인자로 출력 폴더를 줄 때만 스크린샷이 생성된다. sajupython에서 .\.venv\Scripts\python.exe -m tools.benchmark_ranges 18082 <Spring_PID> <Python_PID> --name --interests 형태로 실제 서버 PID를 넣는다. 옵션 둘을 빼면 생략 조건이다. 검증 서버는 종료했다.

기존 README 수정 및 문서 삭제 표시 6건과 날짜가 있는 기존 미추적 문서 9건을 보존했다. Gemini·궁합·AI 상담·한자 성명학·Docker·클라우드 배포, main 병합 및 원격 push는 진행하지 않았다.
