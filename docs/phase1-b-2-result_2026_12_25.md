# Phase 1-B-2 기본 서비스 구현 결과 (2026-12-25)

2026-12-25 · refactor/phase1-b-2 · 기준 10c4e5a

로그인과 DB 없이 출생 정보를 입력하면 브라우저에서 사주팔자·십성·오행·대운·세운을 조회할 수 있다. 기존 [Python v1 규칙](saju-calculation-rules-v1_2026_12_25.md)과 [B-1 계산 엔진](phase1-b-1-result_2026_12_25.md)을 유지했다. AI, 궁합, 상담, 정적 파일 통합, Docker 및 배포는 포함하지 않았다.

## 1. 실행 방법

Windows PowerShell에서 저장소 루트 기준으로 **터미널 세 개**를 사용한다. Python 3.12, JDK 17, Node.js 22.17.1 환경에서 확인했다. 새 환경에서는 각 모듈의 의존성 설치가 필요하다.

첫 번째 터미널에서 Python을 실행한다. .venv가 없는 경우에만 생성한다.

```powershell
Set-Location sajupython
if (!(Test-Path .venv/Scripts/python.exe)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn saju.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

두 번째 터미널에서 JAVA_HOME을 JDK 17 경로로 설정하고 Maven이 표시하는 Java 버전을 확인한다. 테스트 당시에는 시스템 기본 JDK 21을 변경하지 않고 임시 경로의 Corretto 17을 사용했다.

```powershell
Set-Location sajuspring
.\mvnw.cmd -v
$env:PYTHON_API_URL = 'http://127.0.0.1:8000'
.\mvnw.cmd spring-boot:run
```

세 번째 터미널에서 개발 서버를 실행하고 http://127.0.0.1:5173 을 연다.

```powershell
Set-Location sajuview
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --strictPort
```

Vite는 /api 요청을 http://127.0.0.1:8080 으로 전달한다. Python 포트를 바꾸려면 Uvicorn의 --port와 Spring 프로세스의 PYTHON_API_URL을 함께 변경하고 재기동한다. React에 Python 주소나 API 키가 필요하지 않다. 세 프로세스는 각각 Ctrl+C로 종료한다.

## 2. 계약과 동작

React → POST /api/v1/analyses → Spring RestClient → POST /internal/v1/calculate → Python 순으로 호출한다. 브라우저는 application/json으로 아래와 같이 BirthInput만 보낸다.

```json
{
  "calendar": "SOLAR",
  "date": {"year": 2024, "month": 2, "day": 10},
  "leapMonth": false,
  "birthTime": "12:00",
  "timeZone": "Asia/Seoul",
  "directionBasis": "MALE"
}
```

- calendar는 SOLAR 또는 LUNAR다. 시간 미상은 birthTime을 명시적으로 null로 보내고 기준 미선택은 OMIT을 보낸다. 방향 기준은 MALE 또는 FEMALE이다. 한국 음력 2월 30일이 유효할 수 있어 날짜 필드를 분리했다. 양력 날짜·윤달 조합·시간 형식은 Spring에서 검사하고 실제 음력 및 과거 시간대의 유효성은 Python에서 최종 판정한다.
- Spring은 서버 Clock에서 UTC 초 단위 asOf를 한 번 읽고 rulesVersion=v1을 붙인다. 성공 응답의 chart에는 이 두 필드 및 pillars, elements, tenGods, luckCycles, annualLuck, warnings가 있다. analysisId, analysisToken, expiresAt은 null, aiAvailable은 false, remainingQuestions는 0이다.
- 예시의 기대 결과는 갑진년 병인월 갑진일 경오시, 목 3·화 2·토 2·금 1·수 0, 순행 첫 시작 96개월과 대운 8개다. 세운은 호출 시점에 따라 달라진다.
- UNKNOWN_TIME, TERM_AMBIGUOUS, DIRECTION_OMITTED, LUCK_AMBIGUOUS, ANNUAL_AMBIGUOUS는 각각 별도 안내를 표시한다. 미확정 기둥은 빈 값과 설명을 표시하고 오행 비율은 확정된 글자 수로 나눈다. 대운 배열이 비거나 세운이 null이어도 다른 값을 표시한다.
- 성공 및 처리한 오류에는 Cache-Control: no-store를 설정한다. 쿠키 인증과 서버 세션을 쓰지 않으며 JSON 분석 POST만 공개한다. CSRF 예외는 해당 POST에만 적용한다. 내부 오류 디스패치 이외에는 기본 거부한다. 본문, 외부 오류 원문, 스택 트레이스를 클라이언트에 전달하거나 애플리케이션에서 기록하지 않는다. 폼과 차트는 브라우저 메모리로만 관리하며 변경 시 이전 결과를 비운다.

| 상태 | 분류 및 처리 |
|---|---|
| 400 | INVALID_REQUEST. 필수 필드 누락, 타입·열거형·JSON 오류, 추가 필드 |
| 422 | INVALID_BIRTH. 잘못된 날짜, 윤달 또는 시간, Python이 거부한 출생 정보 |
| 502 | INVALID_RESPONSE. 잘못된 Python JSON, 필수 응답 누락, 계약 불일치 또는 기타 서버 오류 |
| 503 | UNAVAILABLE. Python 연결 실패 또는 서비스 이용 불가 |
| 504 | TIMEOUT. 연결 1초 또는 읽기 5초 제한 초과, 상위 서버의 504 |

## 3. 변경 파일과 전환 순서

| 모듈 | 변경 내용 |
|---|---|
| sajuspring/src/main | controller/AnalysisController.java, dto/BirthInput.java, dto/Chart.java, service/CalculationClient.java 추가. config/SecurityConfig.java와 resources/application.properties에 경로, Clock, JSON 검증, 오류 노출 제한, 서버 주소 반영 |
| sajuspring/src/test | BirthInputTests.java, AnalysisTests.java 추가. SajuspringApplicationTests.java는 DataSource 부재와 폐기 경로 미등록·차단 검증 유지 |
| sajuview | index.html, vite.config.js, src/pages/Home.jsx, src/components/Header.jsx·Footer.jsx, src/index.css 수정. src/api.js, src/components/Chart.jsx, src/assets/hills.svg 추가. 기존 App과 MainLayout 유지 |
| 전환 후 삭제 | 기존 문자열 호출 전용 SajuController.java, SajuService.java, PythonClient.java, PythonRunnerService.java, sajupython/test.py 및 성공 확인 테스트 제거 |
| 안내 | 루트 README의 이전 실행 안내를 이 문서로 연결 |

기존 /test가 200인 상태에서 먼저 브라우저 실연동 검사를 통과했다. 이후에만 임시 경로와 실행기를 삭제하고 clean 빌드 및 브라우저 테스트를 반복했다. Python 계산 엔진과 FastAPI 소스는 변경하지 않았다.

## 4. 실제 검증

| 검사 | 결과 |
|---|---|
| Java 런타임 | 임시 폴더에 Amazon Corretto 17 Windows x64 배포본을 받아 제공 SHA-256과 대조했다. java -version은 17.0.21.1이며 Maven과 실제 서버 JAR도 이 JDK로 실행했다 |
| Spring | 전환 전 `.\mvnw.cmd test` 9건 통과. 전환 후 `.\mvnw.cmd -B clean package dependency:tree "-DoutputFile=target/tree.txt"` 성공. 단위 2·HTTP 대역과 MockMvc 4·기동 및 접근 제어 2로 총 8건 통과, 실패·오류·건너뜀 0건 |
| 입력과 오류 | 잘못된 입력은 Python 미호출. 고정 Clock과 로컬 HTTP 대역으로 asOf, v1, ANNUAL_AMBIGUOUS 및 null 전파, 누락·깨진 응답, 지연, 입력·외부 오류 표식의 로그 미노출 확인 |
| DB | target/tree.txt에서 JDBC, JPA, Hibernate, HikariCP, Flyway, MySQL, H2, dotenv 검색 결과 없음. Spring DataSource 빈 0개 |
| Python | 검증 의존성이 설치된 sajupython에서 `.\.venv\Scripts\python.exe -m pytest -q` 삭제 전후 각 45건 통과 |
| React | 기존 node_modules에서 `npm.cmd run lint` 진단 없음, `npm.cmd run build` 성공. Vite 8.0.16, 모듈 30개 |
| 실제 HTTP | Vite 5173 → Spring JAR 8080 → 별도 운영 의존성 환경의 Uvicorn 18082. PYTHON_API_URL로 기본값 8000을 변경했다. 브라우저의 상대 경로 요청으로 200 확인 |
| 브라우저 | 헤드리스 Edge의 1366×900과 375×812에서 폼과 결과, 오행 5개 막대, 대운 행 수, 가로 넘침 여부를 확인했다. 2024-02-10 12:00 양력 갑진일, 2023-02-01 평달 기유일·윤달 기묘일, 없는 윤3월 422 확인 |
| 불확실성 | 2024-02-04 17:27 절입, 2024-02-10 시간 미상 총 6자, 같은 날 14:22 대운 미확정 확인. 세운 미확정은 실제 시계 대신 Spring 통합 테스트로 확인 |
| 장애 | Python 프로세스 종료 후 503, 동일 포트의 임시 HTTP 대역에서 깨진 JSON 502와 6.2초 지연 504 확인. 브라우저 로딩 표시, 중복 제출 비활성화, 오류 안내 확인 |
| 접근 제한 | /users 403 유지. /test는 삭제 전 200에서 삭제 후 403으로 변경. 두 경로가 MVC에 등록되지 않은 것도 별도 검증 |

내장 브라우저 연결이 불가능해 임시 폴더의 playwright-core와 설치된 Edge를 사용했다. 첫 검사에서 테스트 도구의 Fetch 상태값을 함수로 잘못 읽어 중단됐다. 도구를 수정한 뒤 삭제 전후 전체 흐름을 다시 통과했다. 테스트용 서버는 종료했다.

## 5. 제약과 Git 이력

- B-1과 동일하게 서울 기준 1901~2029년 asOf, 양력 환산 후 1901-01-01부터 기준일까지만 지원한다. 운영 시 서버 시간이 이 범위에 있어야 한다.
- 모바일은 브라우저 화면 폭을 조절해 검증했다. 실제 휴대폰의 시간 입력기, 다른 브라우저, 배포 환경과 장시간 부하 검사는 수행하지 않았다. Edge 자동화는 임시 검증용이며 프로젝트 의존성으로 추가하지 않았다.
- 시작 브랜치 refactor/phase1-b-1의 10c4e5a에서 refactor/phase1-b-2를 생성했다. 원래 미추적 상태인 phase1-b-analysis.md와 phase1-b-service-plan.md는 그대로 두었다. main 병합과 원격 push는 하지 않았다.
- d1214cb · Spring 분석 API, DTO, HTTP 클라이언트와 검증 테스트
- eed09af · 반응형 입력·결과 화면 및 Vite 프록시
- a82c4af · 실연동 검증 후 기존 프로세스 호출 및 임시 경로 제거
- 이 문서와 README의 커밋은 `git log -1 -- docs/phase1-b-2-result.md`로 확인할 수 있다.
