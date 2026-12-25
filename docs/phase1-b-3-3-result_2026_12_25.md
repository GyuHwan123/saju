# Phase 1-B-3-3 한글 발음오행 성명학 구현 결과 (2026-12-25)

기준은 refactor/phase1-b-3-2의 7b2b9bf이며 작업 브랜치는 refactor/phase1-b-3-3이다. [확장 분석](phase1-b-3-expanded-analysis_2026_12_25.md)의 선택 이름 기능만 구현했다. [규칙과 출처·학파별 차이](saju-name-analysis-rules-v1_2026_12_25.md), [이전 구현과 실행 환경](phase1-b-3-2-result_2026_12_25.md)을 참조한다.

## 1. 사용 흐름과 변경 파일

기존 출생 정보 아래에 선택 입력을 추가했다. 비워 두면 사주만 표시한다. 한글 이름을 넣으면 기존 11개 주제 다음에 별도 성명학 영역이 나타난다. 음절 위치, 표기 초성, 오행 구성과 상징, 이웃한 음절의 관계, 일간과 각 음절의 관계, 두 결과를 함께 읽는 질문과 근거를 표시한다. 한 음절은 이웃 관계가 없다고 안내한다. 입력을 바꾸면 이전 결과가 사라진다.

| 계층 | 변경 파일 | 역할 |
|---|---|---|
| Python | sajupython/saju/naming.py, api.py | 표준 라이브러리 NFC, 초성 분해, sound-v1 배속·집계, 기존 공통 일간 참조와 방향별 관계 계산 |
| Spring | sajuspring/src/main/java/com/saju 아래 dto/AnalysisV2.java, NameInput.java, NameAnalysis.java, Reading.java, controller/AnalysisController.java, service/CalculationClient.java | 기존 필수 입력 검증을 유지한 선택 필드, 이름 형식과 계산 응답·근거 무결성 검증, 공개 결과 조합 |
| React | sajuview/src/pages/Home.jsx, components/Chart.jsx, components/NamePanel.jsx, index.css | 입력 안내, 원문 없는 결과, 관계별 고정 문구와 통합 질문, 반응형 최소 화면 |
| 검증 | sajupython/tests/test_naming.py, tools/benchmark_ranges.py, sajuspring/src/test/java/com/saju 아래 AnalysisTests.java, ReadingTests.java, dto/NameAnalysisTests.java, dto/ReadingValidationTests.java, sajuview/tests/time-modes.mjs | 전 음절·관계·계약·개인정보·실제 브라우저 검증과 이름 포함 부하 측정 |

계산과 문구는 분리했다. 사주 계산 함수에는 이름을 넘기지 않는다. 사주와 시간 후보·월운·대운을 계산한 후 day PILLAR를 읽어 별도 결과를 만든다. 이름 길이 n에 대해 추가 계산과 결과 크기는 O(n)이고 n은 최대 10이다. 외부 라이브러리, 한자 사전, DB, 로그인, AI 또는 외부 API를 추가하지 않았다. AI_ENABLED=false 방침, aiAvailable=false와 remainingQuestions=0을 유지한다.

## 2. API와 개인정보

POST /api/v1/analyses, /internal/v1/calculate, /internal/v2/calculate는 유지한다. POST /api/v2/analyses와 /internal/v2/details에만 선택적 name을 추가했다. Spring에서 기존처럼 기준 시각과 규칙 버전을 붙여 내부 요청을 한 번 보낸다. 공개 요청 예시는 다음과 같다.

```json
{
  "birth": {
    "calendar": "SOLAR", "date": {"year": 2024, "month": 2, "day": 10},
    "leapMonth": false, "birthTime": null, "timeZone": "Asia/Seoul", "directionBasis": "OMIT"
  },
  "timeMode": "UNKNOWN", "timeBand": null,
  "name": {"hangul": "김민수"}
}
```

name을 생략하거나 null로 보내면 nameAnalysis는 null이다. 기존 birth, timeMode, timeBand 계약은 유지한다. 객체 형식 오류·누락된 hangul·추가 필드는 공개 400 INVALID_REQUEST, 지원하지 않는 문자·길이 또는 hangul이 null이면 422 INVALID_NAME이다. 내부 Pydantic 형식 오류는 422 INVALID_REQUEST다. 이름 요청 여부와 결과 존재가 다르거나 참조 검증에 실패하면 공개 502 INVALID_RESPONSE다. 내부 상세 응답에 nameAnalysis 필드가 필요하므로 로컬 재시작 순서는 Python, Spring, React다.

| nameAnalysis 필드 | 검증 및 표시 |
|---|---|
| ruleVersion | sound-v1 고정 |
| syllables | [{id, initial, element}]. N1부터 입력 순서대로 초성과 배속을 확인한다. 원음절은 반환하지 않는다 |
| elements | wood, fire, earth, metal, water의 개수다. 0개인 오행도 포함하며 기존 chart.elements와 분리한다 |
| adjacent | [{left,right,relation}]. N1→N2부터 연속한 n−1쌍이다. 한 음절은 빈 배열이다 |
| dayFactId, dayElement | 기존 facts의 숫자 ID와 일간 오행이다. 기존 일주·COMMON·PILLAR·day를 대조한다 |
| dayLinks | [{left,right,relation}]. 왼쪽은 S와 dayFactId를 이은 문자열, 오른쪽은 N1~Nn이다. 관계는 SAME, GENERATES, GENERATED_BY, CONTROLS, CONTROLLED_BY 중 하나다 |

이름은 브라우저에서 Spring과 내부 Python 계산 서버까지 JSON POST 본문으로만 전달한다. 서버 응답에는 입력 이름 필드가 없고 입력 DTO의 진단용 문자열을 가렸다. 기존 no-store, 본문 로깅 비활성화와 일반화된 오류 응답을 유지한다. 주소·앱 영속 저장소·외부 API에 기록하지 않는다. 폼은 자동 완성·맞춤법 검사를 끄고 현재 화면에서 재입력할 수 있도록 값을 유지한다. 초성 배열 등 파생 정보도 개인을 추정하는 단서가 될 수 있다.

## 3. 검증 결과

- Python 107건 통과. 기존 86건을 포함한다. 한글 11,172개를 Unicode NFD의 첫 자모와 대조하고 재조합을 검사했다. 초성 19개, 된소리·무음 ㅇ, 길이 1·10·11, 공백·한자·자모 등, 오행 관계 25쌍, 형식 오류를 확인했다. EXACT·RANGE·UNKNOWN 모두 같은 asOf에서 이름 생략과 null이 같고 서로 다른 이름 및 NFC·NFD 입력에서 nameAnalysis 외의 내부 결과 전체가 동일했다.
- Spring 13건 통과. 기존 11건을 포함한다. 이름 생략·null·NFD 전달과 잘못된 입력의 서버 호출 차단, 다른 일간 참조와 잘못된 음절 ID·관계 거절, 오류 응답 및 캡처 로그에 합성 이름 원문이 없는지 확인했다.
- React ESLint 및 프로덕션 빌드 통과. 내장 브라우저가 연결되지 않아 기존 로컬 Edge 헤드리스로 실제 Vite → Spring → FastAPI를 검증했다. 기존 11카드·12개월·대운 경로, 데스크톱 이름 생략·형식 오류·분해 자모·한 음절, 320px 네 시간대와 시간 미상에서 10음절, 변경·삭제 직후 초기화, 이름 영역 가로 넘침을 검사했다.
- 브라우저에서 합성 이름이 응답·요청 URL·localStorage·sessionStorage에 없고 외부 HTTP 요청이 없음을 확인했다. Python caplog, Spring CapturedOutput 및 로컬 검증 프로세스의 수집 출력에서도 합성 이름 노출을 발견하지 않았다. 운영 프록시, 브라우저 확장, 사용자가 직접 켠 본문 디버그 로깅은 검증 범위 밖이다.

## 4. 로컬 성능 비교

Windows에서 B-3-2와 같은 5종 출생 요청을 균등하게 섞어 Spring HTTP부터 FastAPI 한 워커와 JSON 확인까지 측정했다. 각 실행은 10회 예열 후 동시 1·2·10명 순으로 100건씩이다. 이름 입력, 생략, 입력 재측정 순으로 동일 프로세스에서 실행했다. 이름은 합성 예시 김민수다. RSS는 약 10ms 간격의 관측 최대값이다.

| 실행 | 동시 | p50 ms | p95 ms | Spring MiB | Python MiB | 오류 |
|---|---:|---:|---:|---:|---:|---:|
| B-3-2 | 1 | 31.82 | 43.31 | 152.37 | 47.90 | 0/100 |
| B-3-3 입력 | 1 | 34.27 | 64.13 | 151.59 | 48.20 | 0/100 |
| B-3-3 생략 | 1 | 29.45 | 41.83 | 154.54 | 49.68 | 0/100 |
| B-3-3 입력 재측정 | 1 | 35.29 | 50.96 | 160.34 | 49.86 | 0/100 |
| B-3-2 | 2 | 41.97 | 54.35 | 152.79 | 48.20 | 0/100 |
| B-3-3 입력 | 2 | 43.54 | 53.34 | 151.09 | 48.50 | 0/100 |
| B-3-3 생략 | 2 | 42.12 | 54.68 | 154.99 | 49.68 | 0/100 |
| B-3-3 입력 재측정 | 2 | 43.34 | 54.14 | 160.34 | 49.89 | 0/100 |
| B-3-2 | 10 | 150.23 | 199.16 | 151.96 | 49.60 | 0/100 |
| B-3-3 입력 | 10 | 151.40 | 203.15 | 153.00 | 49.66 | 0/100 |
| B-3-3 생략 | 10 | 140.23 | 178.01 | 155.02 | 49.90 | 0/100 |
| B-3-3 입력 재측정 | 10 | 144.33 | 184.48 | 155.42 | 50.21 | 0/100 |

| 본문 크기 | 최소 B | 중앙 B | 최대 B |
|---|---:|---:|---:|
| B-3-2 | 10,767 | 14,848 | 29,803 |
| B-3-3 생략 | 10,787 | 14,868 | 29,823 |
| B-3-3 입력 두 실행 | 11,343 | 15,428 | 30,381 |

B-3-2 대비 중앙값은 이름 생략 시 null 필드 20바이트, 입력 시 580바이트 늘었다. 입력 시 동시 10명 p95는 첫 실행에서 약 2% 증가했고 재측정에서는 이전보다 낮았다. 단일 요청 p95 변동과 JVM·Python 상주 메모리는 실행 순서와 시스템 부하에도 영향을 받는다. 이름 계산만의 비용으로 해석할 수 없다. 로컬 목표 2초 이내이며 900건 모두 성공했다. 실제 모바일 기기, 장기 부하 및 클라우드 성능은 미확인이다.

## 5. 실행과 재현

기존 Python 3.12 가상환경, JDK 17의 JAVA_HOME, Maven 캐시와 Node 환경을 사용한다. 저장소 루트에서 서로 다른 세 터미널로 실행한다.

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

http://127.0.0.1:15173 에서 확인한다. 별도 sajuview 터미널에서 Edge와 playwright-core가 있을 때 node tests/time-modes.mjs http://127.0.0.1:15173 을 실행한다. 이번에는 NODE_PATH를 기존 임시 설치본의 node_modules로 지정했다. sajupython에서 .\.venv\Scripts\python.exe -m tools.benchmark_ranges 18082 <Spring_PID> <Python_PID> --name 형식으로 실제 서버 PID를 넣는다. --name을 빼면 이름 없는 조건이다. 검증용 서버는 종료했다.

## 6. 남은 범위

표기 초성만 사용하므로 실제 발음·연음·다른 학파의 풀이와 차이가 있다. 개별 음절과 일간 비교는 전부 표시하지만 종합 질문은 첫 음절만 예시로 쓴다. 이름의 우열이나 개명 필요성을 판정하지 않는다. 한자 성명학, 관심 선택과 화면 전면 개편, Gemini·궁합·상담, Docker·클라우드 배포는 진행하지 않았다. 기존 README 수정, 문서 삭제 표시 6건과 이전 미추적 문서 9건을 보존했다. main 병합과 원격 push는 하지 않았다.
