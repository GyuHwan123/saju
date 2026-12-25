# Phase 1-B-3-1 출생시간 범위 분석 구현 결과 (2026-12-25)

[확장 분석](phase1-b-3-expanded-analysis_2026_12_25.md) 중 B-3-1a·1b에 한정했다. 기준은 refactor/phase1-b-2의 ce1f9cb이며 작업 브랜치는 refactor/phase1-b-3-1이다. 기존 README 수정, 날짜 없는 문서 삭제 표시 6건과 날짜가 붙은 미추적 문서 9건은 커밋 대상에서 제외했다.

## 사용자가 확인할 수 있는 결과

정확한 분을 입력하면 [기존 결과](phase1-b-2-result_2026_12_25.md)를 유지한다. 대략적인 시간이나 시간 모름을 선택하면 유효 시간 전체에서 같은 기둥과 십성, 달라지는 기둥별 시간 구간과 십성, 오행별 개수 범위, 첫 대운 방향·시작 개월 후보, 현재 세운을 표시한다. 대운 기준을 선택하지 않아도 다른 결과는 표시한다. 시간 길이로 출생 확률을 추정하지 않는다.

## 변경 파일과 처리 순서

- sajupython/saju/engine.py의 calculate_with_day로 기존 차트와 환산일을 함께 얻고 luck.py의 순역 판정을 공유한다. api.py에 별도 v2 모델과 POST를 추가했다. time_candidates.py는 시간대 투영과 요약을 담당한다. 기존 역법·절입 표·오행·십성 규칙은 유지했다.
- sajuspring/src/main/java/com/saju 아래 dto/AnalysisV2.java, controller/AnalysisController.java, service/CalculationClient.java, config/SecurityConfig.java에서 입력 검증, UTC 기준 고정, 두 내부 경로 호출, 결과 검증 및 공개 POST 허용을 처리한다.
- sajuview/src/pages/Home.jsx, api.js, components/Chart.jsx, components/TimeSummary.jsx, index.css에서 모드별 폼과 결과를 분리했다. vite.config.js는 로컬 프록시 대상 SPRING_API_URL을 선택적으로 지원한다.
- 검증 파일은 sajupython/tests/test_api.py, test_ranges.py, sajupython/tools/benchmark_ranges.py, sajuspring/src/test/java/com/saju/AnalysisTests.java, sajuview/tests/time-modes.mjs다.

### 범위 계산

1. [v1](saju-calculation-rules-v1_2026_12_25.md)의 고정 Asia/Seoul 자료를 사용한다. 날짜 주변의 UTC 오프셋을 매시간 확인하고 변화 시 이진 탐색으로 전환 순간을 찾는다. 오프셋별 유효 구간을 현지 시간에 투영한다. 누락된 시각은 제외하고 반복된 시각은 양쪽 오프셋을 포함한다. 끝은 배타적이며 당일은 asOf + 1마이크로초에서 자른다. EXACT의 중복·공백 거절은 유지한다.
2. 검증용 reference=True는 현지 분 단위로, 운영 경로는 현지 정시 단위로 순회한다. 각 구간과 가능한 절입 인덱스의 유효 범위를 교차시킨다. EARLY부터 LATE 직전까지 두 해석을 보존하고 입춘 연월 조합은 같은 인덱스로 계산한다. 자시 전후 구간은 분리한다.
3. 각 교집합에서 순행은 다음 절, 역행은 직전 절까지의 최소·최대 거리를 기존 start_months로 반올림한다. 중간 정수 개월을 합집합으로 모으고 순행 절입 일치 시 0개월 가능성을 포함한다. 서로 떨어진 값은 화면에서 개별 표시한다. 확정되지 않은 시작 시점으로 8구간을 만들지 않는다.
4. 위치별 동일 간지의 인접 구간만 같은 UTC 오프셋 안에서 합친다. 단일값은 common, 복수값은 conditional로 보낸다. 원시 후보 목록은 저장하거나 반환하지 않는다. 세운은 기존 일간과 asOf 산출값을 사용한다.

## API 계약

POST /api/v1/analyses와 /internal/v1/calculate는 기존 형식이다. POST /api/v2/analyses 예시는 다음과 같다.

```json
{
  "birth": {
    "calendar": "SOLAR", "date": {"year": 2024, "month": 2, "day": 4},
    "leapMonth": false, "birthTime": null, "timeZone": "Asia/Seoul",
    "directionBasis": "MALE"
  },
  "timeMode": "RANGE", "timeBand": "AFTERNOON"
}
```

| timeMode | birth.birthTime | timeBand |
|---|---|---|
| EXACT | HH:mm | null |
| RANGE | null | DAWN [00,06), MORNING [06,12), AFTERNOON [12,18), EVENING [18,24) |
| UNKNOWN | null | null |

null 필드도 명시한다. 관심·이름 등 미구현 입력은 허용하지 않는다. Spring이 asOf(UTC 초)와 rulesVersion=v1을 더해 POST /internal/v2/calculate로 전달한다. 내부 응답은 chart와 timeAnalysis다. 외부는 analysisId, analysisToken, expiresAt을 null, aiAvailable을 false, remainingQuestions를 0으로 추가하고 no-store를 적용한다.

- EXACT의 timeAnalysis는 null이다. 범위와 미상에서 chart는 기존 하루 미상 계산을 보존한다. 선택 범위의 판정에는 timeAnalysis를 사용한다. 전체 하루의 UNKNOWN_TIME 경고를 범위 결과에 중복 표시하지 않는다.
- mode, band, coverageWarnings(GAP, OVERLAP, PARTIAL_DAY), common과 conditional이 있다. 키는 year/month/day/hour다. common의 값은 pillar와 tenGods 각각 {stem,branch}, conditional의 값은 이 쌍에 windows[{start,end,offsetSeconds}]를 추가한 배열이다. 시각은 서울 현지 HH:mm 또는 초·소수 초를 포함하며 다음 자정은 24:00이다.
- elementsByType은 wood/fire/earth/metal/water별 {min,max}다. directions는 FORWARD/REVERSE의 가능한 집합, startAgeMonthsOptions는 정렬된 출생 후 개월 배열이다. unresolved의 TERM_BOUNDARY, LUCK_DIRECTION, LUCK_START, ANNUAL_AMBIGUOUS, DIRECTION_OMITTED로 경계·복수 가능성·선택 생략을 구분한다.
- 공개 오류는 400 INVALID_REQUEST(형식·누락·잘못된 열거값), 422 INVALID_BIRTH(조합·역법·미래·유효 시간 없음), 502 INVALID_RESPONSE, 503 UNAVAILABLE, 504 TIMEOUT이다. 내부 422의 INVALID_TIME_MODE, FUTURE_BIRTH, NO_VALID_LOCAL_TIME 등은 공개 시 요약한다.

## 테스트 및 로컬 성능

| 검증 | 결과 |
|---|---|
| 수정 전 | Python 45건, Spring 8건 통과 |
| 최종 | Python 75건, Spring 9건 통과. React ESLint, Vite 프로덕션 빌드 성공 |
| 경계 | 일반일·입춘·경칩·과거 전환일의 4범위 합집합, 자정·시주 전환, 1908년 부분 시각, 1988년 공백·중복, 윤달·오입력, 당일 잘림, 대운 3시간 반올림과 기존 월말 보정 검증 |
| 알고리즘 | 12개 날짜와 별도 OMIT 사례에서 분 기준과 최적화 요약 전체 일치. 일반일 1,440분의 v1 기둥·십성 포함 여부 및 확정 시작 개월 집합 대조 |
| 브라우저 | 기존 playwright-core와 실제 Edge 헤드리스로 Vite → Spring → FastAPI 연결. 데스크톱 정확 입력 96개월·8구간 및 v1 대조(요청별 asOf 차이 제외), 320px 네 범위와 입춘일 미상 양방향·결과 폭·입력 변경 초기화 확인. 페이지 예외 없음 |

입춘일 2024-02-04 하루 계산을 timeit으로 10회씩 3세트 측정했다. 가장 빠른 세트의 회당 평균은 분 기준 59.9ms, 정시 단위 2.91ms였다. 같은 시간대·절입·반올림 함수를 공유하므로 이 비교만으로 모든 규칙의 독립 검증이 되지는 않는다.

아래는 Windows 로컬 HTTP에서 Spring → FastAPI 한 워커를 포함한 웜 요청이다. 예열 10회 후 조건별 100회, 동시 수만큼 묶어 실행했다. 입춘 미상, 경칩 오후, 일반일 정확, 음력 윤달 미상, 1988년 중복 새벽을 균등하게 섞었다. 시간은 응답 JSON 확인까지다. 메모리는 약 10ms 간격으로 관측한 각 프로세스 최대 RSS다.

| 동시 요청 | p50 ms | p95 ms | Spring MiB | Python MiB | 본문 최소/중앙/최대 B | 오류율 |
|---:|---:|---:|---:|---:|---|---:|
| 1 | 31.64 | 46.11 | 165.48 | 47.04 | 1329 / 1931 / 3622 | 0/100 |
| 2 | 35.79 | 45.41 | 166.88 | 47.14 | 1329 / 1931 / 3622 | 0/100 |
| 10 | 128.92 | 170.24 | 177.37 | 47.57 | 1329 / 1931 / 3622 | 0/100 |

로컬 p95는 목표 2초 이내다. 브라우저 렌더링·인터넷·콜드 시작·컨테이너 전체 메모리·장기 부하·클라우드 실측은 포함하지 않는다. 프로세스별 피크는 같은 순간의 값이라는 보장이 없다.

## 실행 및 재현

기존 Python 3.12 가상환경, JDK 17 및 Maven 캐시, Node와 설치된 의존성을 전제로 한다. [B-2 실행 안내](phase1-b-2-result_2026_12_25.md)의 기본 포트도 쓸 수 있다. 이번에는 기존 실행 서비스와 분리하려고 아래 세 터미널을 각각 저장소 루트에서 시작했다.

```powershell
Set-Location sajupython
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn saju.api:app --port 18002 --no-access-log
```

```powershell
Set-Location sajuspring
# JAVA_HOME은 로컬 JDK 17 경로로 설정
$env:PYTHON_API_URL='http://127.0.0.1:18002'
$env:SERVER_PORT='18082'
$env:SERVER_ADDRESS='127.0.0.1'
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

http://127.0.0.1:15173 에서 확인한다. sajuview에서 Edge와 playwright-core가 있을 때 node tests/time-modes.mjs http://127.0.0.1:15173 로 브라우저 시험을 실행한다. 외부 설치본은 NODE_PATH에 해당 node_modules를 지정한다. 이번에는 기존 임시 설치본을 사용했다. sajupython에서 .\.venv\Scripts\python.exe -m tools.benchmark_ranges 18082 <Spring_PID> <Python_PID> 형식으로 두 서비스의 실제 PID를 넣어 측정한다.

## 한계와 후속 검토

- 서울 고정 시간대 자료에서 한 시간 안에 두 번 전환하지 않는다는 전제가 있다. 지역·시간대 데이터 변경 시 다시 확인한다. 모든 역사적 출생 시각을 독립 천문 자료로 검증한 것은 아니다.
- 시작 개월과 방향은 각각의 가능 집합이다. 임의 조합이 동시에 가능하다는 뜻은 아니다. 범위별 전체 대운 타임라인이나 실제 생시 추정은 제공하지 않는다.
- 내장 브라우저 연결이 불가능해 로컬 Edge를 사용했다. 다른 브라우저와 실제 모바일 기기는 미검증이다. 검증용 별도 포트의 서버는 종료했다.
- 추가 명리 규칙, 성명학, Gemini, 궁합, 상담, Docker 및 배포는 진행하지 않았다. AI 비활성 상태다. B-3-4 완료 후 AI 도입 전에 기본 서비스를 Render에 먼저 통합 배포하는 안을 검토한다. 운영 메모리 측정과 최적화 후 필요하면 Python의 Koyeb 분리를 검토한다.
