# 사주 서비스 프로젝트 진행 현황 및 작업 재개 가이드 (2026-12-25)

## 1. 인수인계 요약

- 마지막 작업: Phase 1-B-3-4a 명리학 규칙 조사 및 설계. Codex 사용량 부족으로 오늘 작업 종료.
- B-3-4까지 구현 완료 및 로컬 검증 보고. B-3-4a는 조사 문서 작성만 완료했으며 설계 승인 대기. B-3-4b 이후 미착수.
- 사용자 확정 결정: 억부법 + 조후법, 7단계 길흉 등급(대길/중길/소길/평/소흉/흉/대흉), 판단 보류 별도. Python이 판단하고 Gemini는 설명한다. Gemini는 React-Spring 통합 전에 연동한다.
- 다음 작업은 두 조사 문서 검토 및 아래 4가지 승인 사항 결정이다. 승인 없이 구현하지 않는다.
- 기준 브랜치 refactor/phase1-b-3-4 @ 94fd975, 조사 브랜치 refactor/phase1-b-3-4a. 실제 HEAD 및 작업 트리는 재개 시 확인한다. main 병합 및 원격 push는 사용자 승인 전 금지.

## 2. 프로젝트 목적과 제약

개인 사주 웹 서비스를 실제 배포하고 초기 사용자 약 10명에게 제공한다. 포트폴리오에서 도메인 지식의 알고리즘화, API 설계, 운영 및 성능 측정, AI 활용을 경험한다. 무료 운영을 우선하며 자동 유료 전환은 하지 않는다. DB와 로그인은 제거한 상태를 유지한다. 사주는 전통적 해석 및 오락용이며 과학적으로 검증된 미래 예측이나 의료·금융 판단 도구가 아니다.

- React/Vite: 입력, 관심 분야, 결과 및 근거 표시.
- Spring Boot: 공개 REST API, 검증, Python 호출, 향후 Gemini 호출과 사용량 관리. Java 컴파일 목표 17 (기존 로컬 JDK21 사용 경험, 검증은 JDK17).
- Python/FastAPI: 달력, 절기, 명리학 계산 및 향후 길흉 평가. 외부 AI 없이 기본 기능 제공.
- 배포: React 빌드 결과를 Spring 정적 자산으로 포함, Spring 외부 포트와 Python 내부 HTTP(127.0.0.1:8000)를 하나의 Docker 컨테이너에서 운영하는 Render 우선 전략. 로컬 Docker 실행이 어려워 GitHub 기반 원격 빌드 예정. 필요하면 Spring+React와 Python(Koyeb)을 분리한다. 무료 정책과 실제 메모리 한도는 배포 직전 재확인.

## 3. 완료된 작업

| 단계 | 상태 | 핵심 결과 |
|---|---|---|
| Phase 0 | 계획 수립 | 무료 통합 배포 우선, 필요시 분리. 최신 요금/한도 재검증 필요 |
| Phase 1-A | 완료 | DB/JPA/Flyway/회원·로그인 제거, 기존 .env 보존 |
| B-1 | 완료 | FastAPI 사주 원국, 양력·음력·윤달, 절기, 오행·십성·대운·세운 |
| B-2 | 완료 | React → Spring → FastAPI HTTP 연결, v1 공개 API, 오류 처리 |
| B-3-1 | 완료 | EXACT/RANGE/UNKNOWN, 시간 후보의 공통·조건부 분석, 최적화 |
| B-3-2 | 완료 | 지장간, 천간오합·지지육합·육충, 월운·대운 근거, 11개 주제 해석 |
| B-3-3 | 완료 | 선택적 한글 이름 초성 오행(sound-v1), 원국과 분리 |
| B-3-4 | 완료 | 관심 분야 최대 2개, 결과 우선순위, UI/UX 및 모바일 개선 |
| B-3-4a | 조사 완료 / 승인 대기 | 억부·조후·길흉 설계 문서 2개. 코드 변경·신규 실측 없음 |

### 현재 기능과 규칙

- 양력/음력/윤달, Asia/Seoul 역사적 시간대, 입춘 연주 및 절기 월주, 자정 일주 변경, 23시 당일 기준 유지. 절입 오차대와 역사적 중복/공백 시각을 명시적으로 처리.
- 출생시간 정확/6시간 범위/미상. 가능한 실제 경로를 보존하며 확률을 추정하지 않는다. 대운 방향 기준 생략 가능, 시작 개월 및 8개 대운.
- 표면 오행은 천간과 지지 대표 오행 집계이며 지장간은 별도. 합충은 관계 사실이지 자동 길흉이 아니다.
- 종합, 성격, 강약점, 직업, 재물, 연애, 관계, 올해, 월별, 대운, 실천 조언의 11개 카드. 관심 LIFE/CAREER/MONEY/LOVE/SOCIAL/GROWTH/YEAR 중 최대 2개, 기본 LIFE. 관심은 계산에 영향 없음.
- 한글 이름 NFC 1~10음절, sound-v1 초성 오행, 이름과 일간 관계. 한자 성명학 미구현. 이름은 출생시간을 보완하거나 추정하는 수단이 아니다.
- 공개 POST /api/v1/analyses, /api/v2/analyses; 내부 /internal/v1/calculate, /internal/v2/calculate, /internal/v2/details. 기존 계약 유지. no-store, 원시 개인정보 로그/영속 저장 금지. AI_ENABLED=false 방침, aiAvailable=false, remainingQuestions=0.

## 4. 마지막 조사 결과 및 다음 승인 사항

필독: `docs/phase1-b-3-4a-analysis_2026_12_25.md` 및 `docs/saju-fortune-assessment-rules-draft_2026_12_25.md`. 후자는 이번 대화에 첨부되지 않았으므로 재개 시 반드시 실제 파일을 확인한다. 세부 배점·원전·예시는 이 문서에서 확정하지 않는다.

조후 120개 키(10천간×12월지) 색인 설계 가능. 조사한 25개도 판본 및 예외 검수 전이다. 원국에서 필요한 요소와 운에서 나타나는 효과를 구분하고 각각 승인해야 기간 등급을 제공할 수 있다. 초기 등급 제공률이 0일 수도 있으며, 보류를 평으로 바꾸거나 임의 규칙으로 채우지 않는다.

| 승인 사항 | Codex 권고 | 사용자 승인 상태 |
|---|---|---|
| 배점·구조 검사·제한 취용 | 내부 실험으로 허용, 전통 근거와 자체 가중치 분리 | 미결정 |
| 조후 판본 및 검수 | 검수 책임자/기준 선정, 대조 검수된 일부 행부터 단계 승인 | 미결정 |
| 극단 등급 및 분야별 평가 | 대길·대흉 초기 비활성, 분야별 기존 해석 유지 | 미결정 |
| API 및 조회 연도 | 별도 v2 assessments 경로, 서울 현재 연도~2029 | 미결정 |

7단계 용어 사용 자체는 사용자 확정이지만 초기 극단 등급 비활성 여부는 별도 승인 대상이다. 7단계는 서비스 자체 규칙이며 명리학 공통 표준이 아니다. 신강·신약, 억부용신 후보, 조후용신 후보는 독립 모듈로 처리. 종격 가능성·규칙 부족·두 해석 충돌 시 보류. 격국·통관·병약·종격의 본격 구현은 이번 범위 제외.

### 설계안의 기술적 핵심 (미승인)

- Python strength → balance, 독립 climate, 승인된 규칙만 통합. 기존 오행 개수만으로 강약을 판정하지 않는다. 규칙 버전, 출처, 적용 조건, 예외, 근거 ID 보존.
- 실제 시간 경로(시각 구간, UTC 오프셋, 절입 전후, 네 기둥, 순역, 시작 개월/일)를 유지한 채 집계 전에 평가. 독립 후보를 임의 재조합하지 않는다. 동일 원국만 요청 내 계산 공유.
- 기간 경계: 양력 월초, 입춘/절입 오차대, 대운 시작·종료일의 합집합. 실제 겹친 기간을 평가하고 등급 평균 금지. 공통 근거는 교집합, 나머지는 조건부. 관측 등급 집합과 보류 사유를 표시하며 비연속 등급을 채우지 않는다.
- 제안 API POST /api/v2/assessments: 기존 v2 본문을 analysis에 넣고 targetYear를 별도 전달. 내부 POST /internal/v2/assessments 한 번 호출. base 기존 응답 + assessment.rulesVersion, targetYear, scopes, periods, modules, evidence, facts, results. 기존 API 동결.
- 정상 HOLD는 HTTP 200, 등급 null. COMMON/CONDITIONAL/HOLD/OMITTED/NOT_APPLICABLE 구분. 잘못된 내부 응답 502, 타임아웃 504. Spring 참조 무결성 및 기간 검증. React 연도 변경 시 이전 요청 취소, 실패 시 기본 카드 유지.
- 절기 자료 1900~2030, 2030은 다음 경계 검증용. 지원 밖 외삽 금지. 조회 연도와 출생일 및 asOf 분리. 원국 자체에 인생 전체 길흉 등급을 붙이지 않는다.
- 대운·세운·월운 독립 평가 먼저. 종합운은 운 사이의 작용 규칙 승인 후. 직업·재물·연애·관계·자기계발은 근거가 충분할 때만 등급 제공. 이름·관심 분야는 길흉 계산에서 제외.

## 5. 앞으로의 진행 순서

아래는 작업 순서 및 종료 기준이며 확정 날짜나 Codex 소요시간 예측이 아니다. 사용량과 규칙 검수 결과에 따라 조정한다.

| 순서 | 작업 | 완료 기준 |
|---|---|---|
| 재개 1 | B-3-4a 검토 | 두 문서 확인, 4개 승인 사항 결정, 규칙 출처 및 범위 확정 |
| 재개 2 | B-3-4b | Python 강약·억부·조후 모듈, 120키 검증, 미승인 규칙 차단, 기준기 대조 |
| 재개 3 | B-3-4c | 운 연결 규칙, 독립 기간 평가, 7등급 및 보류, 반례·경계·제공률 검증 |
| 재개 4 | B-3-4d | Spring 신규 계약 및 검증, React 연도/등급/근거 화면, 로컬 E2E 및 부하 비교 |
| 재개 5 | B-3-5 | Gemini 연동: mock → 정책/무료 한도 확인 → 합성 데이터 실제 테스트 → 승인 후 활성화 |
| 이후 | B-4a | 궁합: 두 원국의 관계 분석, 근거 기반 설명, 임의 점수 금지 |
| 이후 | B-4b | 제한형 AI 상담: 프리셋 질문 우선, 자유 입력은 별도 검토 |
| 이후 | Phase 2 | React 빌드 → Spring static, 상대 /api, SPA fallback(API 제외), JAR 검증 |
| 이후 | Phase 3 | 멀티스테이지 Docker(Node→Java→runtime Java/Python), 프로세스 감독, health/log/secret |
| 이후 | Phase 4 | GitHub 원격 빌드, Render 배포, HTTPS, Python 비공개, 콜드 스타트 확인 |
| 이후 | Phase 5 | 실제 사용자 운영, 부하·메모리·오류·지연 측정, 제한 및 최적화 |
| 필요시 | Phase 6 | Render Spring+React / Koyeb Python 분리, HTTPS 인증, 환경변수, 롤백 |

B-4의 배포 전 구현 범위는 Gemini 무료 한도와 첫 배포 목표를 보고 다시 결정할 수 있다. Gemini를 React-Spring 통합 전에 연동하는 것은 확정 사항이다.

## 6. Gemini 연동 시 주의사항

- Google AI Studio(https://aistudio.google.com/apikey)에서 사용자가 로그인·약관 확인·키 발급. 키를 채팅, 코드, 문서, Git에 넣지 않는다. Spring 실행 터미널 환경변수 GEMINI_API_KEY 또는 배포 환경 secret으로 관리.
- 무료 모델/가격/RPM/TPM/RPD 및 공개 소비자 서비스 허용 여부, 연령 조건, 데이터 이용·국외 처리 정책을 공식 문서에서 재확인. 키 발급만으로 무료 이용 가능성이 보장되지 않는다.
- Spring에서 호출하고 Python이 계산한 결과를 Gemini가 바꾸지 못하도록 구조화 출력과 근거 참조 검증. 원시 생년월일/시간/이름/성별/IP/토큰/전체 원국 및 민감한 정보 전송 금지. 파생 태그도 재식별 가능성 검토.
- 기존 계획: 통합 해석 1회, 궁합 1회, 후속 질문 최대 3회, 사용자 10명 기준 최대 50회/일 가정. 실제 무료 할당량 아님. 20% 여유 기준 약 63 RPD 필요(기존 추산). 모델과 정책에 맞춰 재산정.
- mock, timeout, 제한, JSON 검증, 오류 시 기존 해석 fallback. 자동 재시도 금지, 전송 이후 실패도 호출량에 포함. TTL 30분/최대 100개/32KiB 상태, 전역 동시 2 및 분석별 1은 이전 설계 제안이며 재검토 필요. 재시작 시 사용량 초기화 위험 고려. 승인 전 AI 비활성.

## 7. 로컬 실행 방법 (Windows PowerShell)

각각 저장소 루트에서 별도 터미널을 열고 순서대로 실행. 기존 가상환경과 Maven 캐시 및 Node 환경 사용. Java 환경은 JDK17 검증 기준이며 실제 JAVA_HOME 경로는 PC에서 확인한다.

터미널 1:

```powershell
Set-Location sajupython
.\.venv\Scripts\python.exe -m uvicorn saju.api:app --port 18002 --no-access-log
```

터미널 2:

```powershell
Set-Location sajuspring
$env:PYTHON_API_URL='http://127.0.0.1:18002'
$env:SERVER_ADDRESS='127.0.0.1'
$env:SERVER_PORT='18082'
.\mvnw.cmd -o "-Dmaven.repo.local=$HOME\.m2\repository" spring-boot:run
```

터미널 3:

```powershell
Set-Location sajuview
$env:SPRING_API_URL='http://127.0.0.1:18082'
npm.cmd run dev -- --host 127.0.0.1 --port 15173 --strictPort
```

접속: http://127.0.0.1:15173. 종료는 각 터미널 Ctrl+C. 캐시 누락 시 Maven 오프라인 옵션 제거를 검토하고, 가상환경/Node 의존성이 없을 때만 기존 requirements.txt/npm ci로 복원한다.

## 8. 성능 기준과 검증

B-3-4 보고서 기준 Python 107건, Spring 15건 통과, ESLint/Vite build 및 Edge 헤드리스 E2E 성공. 320/375/768/1440px 뷰포트 확인. 실제 휴대폰·다른 브라우저·스크린리더 미검증.

| 이름·관심 | 동시 요청 | p50 ms | p95 ms | Spring 최대 RSS MiB | Python 최대 RSS MiB |
|---|---:|---:|---:|---:|---:|
| 포함 | 1 | 34.62 | 54.52 | 167.87 | 47.93 |
| 포함 | 2 | 43.26 | 62.50 | 175.92 | 48.20 |
| 포함 | 10 | 139.59 | 203.13 | 177.39 | 49.14 |
| 생략 | 1 | 29.68 | 41.24 | 180.07 | 49.14 |
| 생략 | 2 | 41.33 | 59.88 | 180.07 | 49.14 |
| 생략 | 10 | 141.21 | 180.14 | 179.52 | 49.55 |

600건 오류 0. Windows 로컬 웜 HTTP, FastAPI 1워커, 각 조건 100건. RSS 단순 합은 컨테이너 전체 메모리나 동시 최대값이 아니다. B-3-4a는 실측 없음. 추가 연산 15.3ms 등 조사 문서 수치는 가정 기반 추산이며 실제 p95가 아니다.

목표: 동시 10명 웜 p95 2초 이내, 정상 입력 오류 0, 실제 배포 메모리 한도 80% 이내. 기존 Spring read timeout 5초, 화면 12초 유지. 기준/최적 시간 탐색 비교, 조후 120키 및 승인 행 정례·반례, 강약/등급 경계, 충돌/보류, 기간 경계, 참조 무결성, 회귀 및 개인정보 검증. 고전 사례 일치 여부는 미래 예측 능력 검증과 다르다.

검증 명령: Python `python -m pytest -q`(가상환경 실행 파일 사용), Spring `mvnw.cmd test`, React `npm.cmd run lint`, `npm.cmd run build`. Edge 테스트 `node tests/time-modes.mjs http://127.0.0.1:15173`, `node tests/experience.mjs http://127.0.0.1:15173` (기존 playwright-core 필요). Python `tools.benchmark_ranges`에 서버 포트/PID 및 `--name --interests` 옵션 사용. 신규 API 측정 도구 확장 예정.

## 9. Git 및 문서 관리

- 작업 전 `git status --short`, `git branch --show-current`, `git log -5 --oneline` 확인. 기존 README 수정, 날짜 없는 문서 삭제 표시 및 날짜 있는 미추적 문서 보존. 임의 reset/clean 금지.
- 다음 브랜치는 승인 후 refactor/phase1-b-3-4a 기반 refactor/phase1-b-3-4b 제안. 실제 상태 확인 후 생성. 한글 커밋 메시지 사용. main 병합 및 원격 push는 보류.
- 모든 신규 MD 파일명 끝 `_YYYY_MM_DD`, 내부 제목 `(YYYY-MM-DD)` 실제 작성일 사용.
- 이 문서는 기존 상세 보고서를 대체하지 않는다. 저장소 docs에 보관 권장.

### 우선 참고 문서

- saju-deployment-roadmap_2026_12_19.md
- phase1-b-3-expanded-analysis_2026_12_25.md
- phase1-b-2-result_2026_12_25.md
- phase1-b-3-1-result_2026_12_25.md
- phase1-b-3-2-result_2026_12_25.md
- phase1-b-3-3-result_2026_12_25.md
- phase1-b-3-4-result_2026_12_25.md
- phase1-b-3-4a-analysis_2026_12_25.md
- saju-fortune-assessment-rules-draft_2026_12_25.md (재개 시 반드시 확보)
- saju-calculation-rules-v1_2026_12_25.md, saju-interpretation-rules-v1_2026_12_25.md, saju-name-analysis-rules-v1_2026_12_25.md

## 10. 다음 대화에 붙여 넣을 요청

> 첨부한 프로젝트 재개 가이드와 B-3-4a 분석 및 규칙 초안 문서를 읽고 사주 프로젝트를 이어서 진행하자. B-3-4까지 구현 완료했고 B-3-4a는 조사만 완료한 상태야. 억부법과 조후법, 7단계 길흉 등급을 선택했지만 세부 설계의 네 가지 승인 사항은 아직 결정하지 않았어. 두 조사 문서의 규칙, 출처, 가중치, 예외 및 검증 범위를 비교해서 내가 승인할 수 있게 설명해줘. 승인한 다음 B-3-4b용 Codex 명령문을 작성해줘. Gemini는 길흉 엔진 이후, React-Spring 통합 전에 연동할 거야. main 병합 및 원격 push는 아직 하지 말고 기존 사용자 변경사항을 보존해줘.

## 11. 작성 범위 및 한계

2026-12-25까지의 대화, 기존 작업 보고서 및 이번 첨부 분석 문서를 기준으로 정리했다. 실제 저장소를 직접 검사하거나 테스트를 재실행한 것은 아니다. 규칙 초안 원문은 이번 첨부에 없어 세부 공식을 확정하지 않았다. 이후 단계와 기술 제안은 사용자 승인 및 검증 결과에 따라 바뀔 수 있다.
