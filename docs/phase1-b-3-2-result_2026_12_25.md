# Phase 1-B-3-2 명리학 계산 및 규칙 기반 상세 해석 구현 결과 (2026-12-25)

기준 브랜치 refactor/phase1-b-3-1의 c27f65f에서 refactor/phase1-b-3-2를 생성했다. [확장 분석](phase1-b-3-expanded-analysis_2026_12_25.md)의 B-3-2 범위다. [채택한 해석 규칙·출처·학파 차이](saju-interpretation-rules-v1_2026_12_25.md)와 [시간 범위 분석 결과](phase1-b-3-1-result_2026_12_25.md)를 함께 참조한다.

## 기능과 변경 파일

- sajupython/saju/features.py에 12지 지장간과 십성, 천간오합·지지육합·육충, 연운·절월·대운과 원국 간 관계, 응답 단위의 근거 사전을 구현했다. time_candidates.py에서 실제 후보 처리 중에 근거와 대운 경로를 연결한다. api.py에 상세 응답 모델과 전용 내부 POST를 추가했다. tests/test_features.py에서 검증한다.
- sajuspring/src/main/java/com/saju의 dto/Reading.java가 기존 차트와 시간 요약, 근거의 형식과 순번, 연운·일지 본기 일치, 기간 연속성, 참조, 경로별 8구간과 기존 시작 개월·방향 집합을 검증하고 주제별 ID를 조합한다. service/CalculationClient.java와 controller/AnalysisController.java가 상세 경로 및 공개 응답을 담당한다. 테스트는 src/test/java/com/saju 아래 AnalysisTests.java, ReadingTests.java, dto/ReadingValidationTests.java다.
- sajuview/src/pages/Home.jsx와 components/Chart.jsx에 결과를 연결했다. components/FortuneCards.jsx, components/readingText.js, index.css에 한국어 고정 문구, 주제별 펼침, 근거, 월·대운 경로 선택을 추가했다. tests/time-modes.mjs에 Edge 통합 검증을 확장했다.

종합·성격·강약점·직업·재물·연애·관계·올해·월별·대운·실천과 전통 개운법의 11개 주제를 제공한다. 요약·설명·행동 예시와 근거를 함께 표시한다. 조건부 근거는 구분하며 미확정·생략 때는 이유를 안내한다. 신강·신약, 용신·희신, 합화는 계산하지 않는다. DB·로그인·성명학·외부 AI·궁합·상담·Docker·배포 변경은 없다. AI_ENABLED=false 운영 방침을 유지하며 현재도 API는 aiAvailable=false, remainingQuestions=0이고 외부 AI 클라이언트가 없다.

## API

기존 v1 공개·내부 경로, POST /internal/v2/calculate와 v2 요청은 유지한다. POST /api/v2/analyses는 기존 응답 필드를 유지하고 아래 네 필드를 추가한다. Spring이 POST /internal/v2/details에 기존 내부 요청을 보내며 기존 계산까지 한 번에 받는다. sections는 Spring에서만 생성한다. Python을 먼저 업데이트해야 한다.

```json
{
  "birth": {
    "calendar": "SOLAR", "date": {"year": 2024, "month": 2, "day": 4},
    "leapMonth": false, "birthTime": null, "timeZone": "Asia/Seoul", "directionBasis": "MALE"
  },
  "timeMode": "UNKNOWN", "timeBand": null
}
```

| 필드 | 구조와 읽는 법 |
|---|---|
| facts | [{id,rule,source,value,tenGod,status}]. id는 현재 응답 안에서만 유효한 0부터 시작하는 배열 인덱스다. source는 day, month/hour, day/monthly 같은 위치다. MAIN·HIDDEN의 value는 지지와 그 안의 천간 순서다. 합충은 비교한 두 글자다 |
| months | 서울 기준 올해 1~12월 [{month,segments:[{start,end,factIds}]}]. UTC ISO 구간은 시작 포함·끝 제외다. 첫 ID는 TRANSIT 또는 UNKNOWN인 BOUNDARY, 뒤는 원국과의 관계다. 출생 다음 날보다 앞선 구간은 제외한다 |
| cycleAnalysis | {status,routes:[{monthPillar,direction,starts,periods}],factIds}. starts는 출생 후 첫 시작 개월 배열이다. periods는 각 대운의 근거 ID 배열 8개다. 이후 시작은 120개월씩 더한다. 경로가 없으면 최상위 factIds에서 보류 또는 생략 이유를 찾는다 |
| sections | [{topic,factIds}]. 주제와 계산 근거를 연결한다. 월별·대운은 각 구간의 ID로 다시 좁힌다. 카드 고정 문구는 React에만 둔다 |

해석 기준은 COMMON, 조건부는 CONDITIONAL, 산출 불가는 UNKNOWN, 사용자 선택 생략은 OMITTED다. 기존 timeAnalysis의 독립 집합으로 대운을 재조합하지 않는다. 전체 후보와 생시 확률은 응답하지 않는다. 잘못된 내부 응답은 기존 502 INVALID_RESPONSE로 처리한다. 입력 오류와 연결·시간 초과 계약은 B-3-1을 따른다.

## 검증

| 항목 | 결과 |
|---|---|
| Python | 기존 75건 포함 86건 통과. 12지 표·본기·십성 100쌍·합충 순서와 중복, 절입 오차 구간, 1901·2024·2026·2029 월 구간, 입춘 방향 조합, 선택 생략 확인 |
| 기준 비교 | 입춘 미상, 1988년 공백·중복, 1908년 전환, 경칩 오전, 당일 미상에서 분 단위와 최적화 경로의 상세 응답 전체 일치. 같은 절입·기산 규칙을 공유하므로 독립 천문 검증은 아니다 |
| Spring | 기존 9건 포함 11건 통과. 11주제 참조와 조건부·미확정·생략, 잘못된 ID, 다른 운의 근거 및 경계와 확정 근거 혼합 거절 확인 |
| React | npm.cmd run lint와 npm.cmd run build 통과. 내장 브라우저 연결 불가로 기존 로컬 Edge를 헤드리스로 사용했다 |
| 실제 E2E | Vite → Spring → FastAPI. 정확 입력의 v1 대조, 11개 카드와 근거, 12개월 전환, 320px 4시간대·미상, 입춘 경로 전환, OMIT와 17:27 경계 확인. 페이지 예외와 브라우저 외부 HTTP 요청 없음. 서버에도 AI 호출 코드 없음 |

## 성능 비교

B-3-1과 같은 Windows 로컬 도구와 요청 조합을 사용했다. Spring HTTP부터 FastAPI 한 워커를 거쳐 JSON 확인까지 측정했다. 예열 10건 후 조건별 100건으로 입춘 미상, 경칩 오후, 일반일 정확, 윤달 미상, 중복 시각 새벽을 균등하게 섞었다. 메모리는 약 10ms 주기로 관측한 프로세스별 최대 RSS다.

| 동시 | p50 ms 이전 → 현재 | p95 ms 이전 → 현재 | Spring MiB 이전 → 현재 | Python MiB 이전 → 현재 | 현재 오류 |
|---:|---:|---:|---:|---:|---:|
| 1 | 31.64 → 31.82 | 46.11 → 43.31 | 165.48 → 152.37 | 47.04 → 47.90 | 0/100 |
| 2 | 35.79 → 41.97 | 45.41 → 54.35 | 166.88 → 152.79 | 47.14 → 48.20 | 0/100 |
| 10 | 128.92 → 150.23 | 170.24 → 199.16 | 177.37 → 151.96 | 47.57 → 49.60 | 0/100 |

본문 최소/중앙/최대 크기는 기존 1,329/1,931/3,622바이트에서 10,767/14,848/29,803바이트로 증가했다. 월운·대운별 근거와 ID, 여러 경로 계산·검증·직렬화가 추가됐다. 초기 입춘 미상 단독 측정 100회 평균은 기존 요약 약 2.71ms, 상세 계산 약 7.92ms, 상세 응답 모델 생성·JSON 변환 약 1.27ms였다. 부하 시험 중 별도 계측한 수치는 아니다.

예비 동시 10명 p95는 217.08ms였다. 중복되는 단일 위치 관계 계산을 요청 내에서 집계·재사용하고 60간지 인덱스와 Java 검증 정규식을 미리 준비했다. 최종 199.16ms로 로컬 2초 목표 안에 들지만 B-3-1보다 약 17% 길다. 프로세스 재시작과 시스템 부하 차이가 있어 최적화 효과와 JVM 메모리 차이의 원인을 수치만으로 확정할 수 없다.

## 실행 방법

[이전 실행 절차](phase1-b-3-1-result_2026_12_25.md)의 기존 Python 가상환경, JDK 17과 Maven 캐시, Node 설치 환경을 사용한다. 각 터미널을 저장소 루트에서 시작한다.

```powershell
Set-Location sajupython
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn saju.api:app --port 18002 --no-access-log
```

```powershell
Set-Location sajuspring
# JAVA_HOME은 JDK 17 경로로 설정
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

http://127.0.0.1:15173 에서 확인한다. 별도 sajuview 터미널에서 Edge와 playwright-core가 있을 때 node tests/time-modes.mjs http://127.0.0.1:15173 을 실행한다. 이번에는 NODE_PATH를 기존 임시 설치본의 node_modules로 지정했다. 부하 시험은 sajupython에서 .\.venv\Scripts\python.exe -m tools.benchmark_ranges 18082 <Spring_PID> <Python_PID> 형식으로 실제 프로세스 번호를 넣어 실행한다. 검증에 사용한 별도 서버는 종료했다.

## 남은 한계

- 선택한 상징과 고정 문구를 연결하므로 같은 십성 계열에서 표현이 반복될 수 있다. 본기 외 지장간과 관계 근거는 펼침으로 확인하며 모든 근거를 문장으로 풀지는 않는다.
- 출생 당일의 부분 월운은 생략한다. 올해의 요약은 현재 입춘 기준 세운을 사용한다. 12월 31일 출생 등 해당 연도에 남은 온전한 날이 없는 경우 월 카드는 사유만 표시한다.
- 실제 모바일 기기, 다른 브라우저, 장기 부하, 콜드 시작과 클라우드 전체 메모리는 미검증이다. 이번에는 로컬 구현과 시험까지만 진행했다.
- 기존 README 수정 및 날짜 없는 문서 삭제 표시 6건, 날짜가 붙은 기존 미추적 문서 9건을 보존했다. 다음 단계 작업과 main 병합·원격 push는 진행하지 않았다.
