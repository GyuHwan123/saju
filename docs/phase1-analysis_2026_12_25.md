# Phase 1 사전 분석과 변경 계획 (2026-12-25)

2026-12-25 · main `f8d31e7` · 검토용, 구현 승인 대기

요청명 `saju-deployment-readmap.md`와 일치하는 파일이 없어 [배포 로드맵 2026-12-19](./saju-deployment-roadmap_2026_12_19.md)의 Phase 1 및 분리 원칙을 적용했다. Git 추적 파일과 로컬 디렉터리를 정적으로 조사했다. 실제 .env 값은 열람하지 않았고 기동, DB 접속, 빌드, 테스트는 수행하지 않았다. 아래 테스트는 승인 후 실행할 계획이다.

**DB를 제거하면 Spring의 기동 의존성은 해소할 수 있지만 사용자가 사주를 계산할 수 있는 상태까지는 추가 구현이 필요하다.** 현재 Python은 고정 문자열만 출력한다. React의 요청 코드, 계산 입력 검증, 실제 계산 엔진, Java–Python HTTP API가 모두 없다. 로드맵에서 유지 대상으로 전제한 기능과 저장소 상태가 다르다.

따라서 A단계에서 기존 프로그램의 무DB 기동과 익명 접근을 검증하고, B단계에서 계산 사양을 승인받아 실제 서비스를 연결하는 방안을 제안한다. A만 완료한 시점에는 사주 서비스 완성으로 판정하지 않는다. 프로젝트 재생성, React 정적 파일 통합(Phase 2), Docker, 클라우드 배포는 제외한다.

## 1. 디렉터리와 모듈

경로는 저장소 루트 기준이다. 생성물과 로컬 설정은 소스 목록에서 구분했다.

```text
├─ README.md, .gitignore
├─ docs/                       과거 상태 보고서, 후속 작업, 배포 계획과 로드맵
├─ sajuview/                   React 19, React Router 7, Vite 8
│  ├─ package.json, package-lock.json, vite.config.js, eslint.config.js, index.html, README.md
│  ├─ public/                  favicon 및 아이콘
│  └─ src/
│     ├─ main.jsx, App.jsx, index.css, App.css, assets/
│     ├─ layouts/              MainLayout, MainLyout.css
│     ├─ components/           Header, Footer 및 CSS
│     ├─ pages/                Home, Login
│     ├─ contexts/             AuthProvider
│     └─ hooks/                useAuth
├─ sajuspring/                 Spring Boot 3.5.15, Maven
│  ├─ pom.xml, mvnw, mvnw.cmd, .mvn/wrapper/, .env.example
│  ├─ AIVEN-DB.md, FLYWAY-*.md, SCHEMA-DESIGN.md
│  └─ src/
│     ├─ main/java/com/saju/
│     │  ├─ SajuspringApplication.java
│     │  ├─ config/            SecurityConfig
│     │  ├─ controller/        SajuController, UserController
│     │  ├─ service/           SajuService, PythonClient, PythonRunnerService, UserService
│     │  ├─ dto/               LoginDto, SignupDto, UserDto
│     │  ├─ entity/            UserEntity, Role, LoginType
│     │  └─ repository/        UserRepository
│     ├─ main/resources/       application.properties, db/migration/V1__initial_saju_schema.sql
│     └─ test/java/com/saju/   기동, Flyway 호환성, 스키마 계약 테스트
└─ sajupython/                 test.py 한 파일
```

로컬에는 Spring의 .env, IDE 설정, target과 React의 node_modules, dist도 있다. 기존 생성물을 현재 소스의 성공 근거로 사용하지 않는다. [pom.xml](../sajuspring/pom.xml)의 Java 설정은 17이고 로드맵 목표는 21이다. 의존성 제거 전후 비교에는 17을 유지하고 21 전환은 별도로 검증한다.

## 2. 현재 통신과 데이터 흐름

1. 브라우저에서 [App.jsx](../sajuview/src/App.jsx)가 BrowserRouter와 AuthProvider로 화면을 감싼다. MainLayout의 Header와 Footer 사이에 Outlet이 페이지를 표시한다. 두 페이지 모두 제목만 렌더링한다. API 호출과 Vite 프록시는 없다.
2. Spring에 직접 요청하면 SajuController → SajuService → PythonClient → [PythonRunnerService](../sajuspring/src/main/java/com/saju/service/PythonRunnerService.java) 순으로 호출된다. 인자 없이 ProcessBuilder로 매번 `python ../sajupython/test.py`를 실행한다. 표준 출력 첫 줄을 String으로 돌려준다. HTTP 서버, JSON 변환, 출생 정보 전달은 없다.
3. 별도의 UserController → UserService → UserRepository.findAll() → MySQL 경로가 있다. 사주 호출 자체는 저장소를 참조하지 않는다. 다만 같은 Spring 컨텍스트에서 Flyway와 Hibernate가 DB에 접근하므로 DB 장애로 사주 경로도 기동 전에 막힐 수 있다.

## 3. 구현된 화면과 API 전체 목록

애플리케이션이 직접 선언한 경로 기준이다. 응답은 코드상 예상값이다.

| 주체 | 경로 | 입력과 동작 |
|---|---|---|
| React | `/` | 홈 제목과 공통 메뉴 |
| React | `/login` | 로그인 제목만 표시하는 클라이언트 라우트 |
| Spring | `GET /test` | 입력 없음. Python 실행 성공 시 일반 문자열 `hello python` |
| Spring | `GET /users` | 입력 없음. 전체 사용자 엔티티 목록 반환 |
| Python | HTTP 경로 없음 | [test.py](../sajupython/test.py)는 출력 확인용 스크립트 |

회원가입, 로그인, 소셜 계정 연결, 프로필 및 결과 저장·조회, 사주 계산용 POST는 선언되어 있지 않다. `/api` 접두사도 현재 없다. [SecurityConfig](../sajuspring/src/main/java/com/saju/config/SecurityConfig.java)는 CSRF를 끄고 모든 요청을 허용한다. 특히 /users는 UserDto를 거치지 않고 password getter가 있는 UserEntity를 반환해 민감 필드 노출 가능성이 있다. 실제 사용자 데이터로 응답을 수집하지 않고 경로 제거를 우선한다.

## 4. DB와 인증 의존성

| 위치 | 현재 결합과 영향 |
|---|---|
| pom.xml | spring-boot-starter-data-jpa가 Hibernate, Spring JDBC와 커넥션 풀을 전이 의존성으로 가져오는 구조다. 별도 JDBC 스타터 선언이나 직접 작성한 JDBC 쿼리는 없다. mysql-connector-j가 드라이버다. 실제 전이 목록은 dependency:tree로 검증한다. |
| [application.properties](../sajuspring/src/main/resources/application.properties) | spring-dotenv와 DB_HOST, DB_PORT, DB_NAME, DB_USERNAME, DB_PASSWORD를 사용하는 MySQL TLS 설정이 있다. SQL 초기화는 never지만 Flyway는 활성화되고 JPA ddl-auto는 validate다. 둘 중 하나만 꺼도 다른 경로가 남는다. |
| Flyway | flyway-core, flyway-mysql과 버전 속성 13.10.0 사용. 시작 시 이력을 검증하고 미적용 마이그레이션을 적용할 수 있다. clean 비활성화와 baseline-on-migrate=false가 설정돼 있다. |
| [V1 SQL](../sajuspring/src/main/resources/db/migration/V1__initial_saju_schema.sql) | users와 client_services를 external_user_links가 연결한다. saju_profiles는 사용자 및 외부 연결을 참조하고 saju_results는 프로필을 참조한다. Java 엔티티와 저장소는 users에만 있다. 계산 요청에 이 식별자들을 도입할 이유가 없다. |
| 회원 모델 | UserEntity는 이메일, 비밀번호, 닉네임, 권한, 로그인 방식, 일시 및 탈퇴 상태 등을 매핑한다. LoginDto는 이메일·비밀번호, SignupDto는 닉네임까지 받는다. UserDto는 공개용 필드 묶음이다. DTO를 소비하는 인증 처리나 비밀번호 해싱 구현은 없다. |
| React 인증 상태 | AuthProvider의 login/logout은 메모리 user만 변경한다. 같은 파일의 useAuth와 hooks/useAuth.js가 중복된다. 서버 세션이나 토큰과 연결되지 않는다. |

## 5. 무DB 익명 서비스 설계안

**A. 기존 실행 경로 보존** — 회원 경로와 DB 초기화를 함께 걷어낸다. 대체 DB, 임시 회원, 로그인 세션 없이 /test까지 도달하는지 확인한다. 이는 연결 확인용이다.

**B. 실제 계산 연결** — 기존 세 모듈에서 아래 계약을 추가한다. 경로와 필드는 검토안이며 현재 구현된 API가 아니다.

```text
Home → POST /api/saju → SajuController → SajuService → PythonClient
     ← 결과 또는 오류 JSON ←                         HTTP 구현체 → POST /calculate (FastAPI)
```

- React는 상대 경로로 Spring만 호출한다. 개발 시 Vite가 /api를 Spring으로 전달한다. 사용자 ID, 쿠키, 토큰 없이 요청하고 입력과 결과는 화면 상태에만 둔다. 새로고침 후 복원과 이력 조회는 제공하지 않는다.
- 예시 입력은 `{"birthDate":"2000-01-15","birthTime":"13:20","calendar":"SOLAR","timeZone":"Asia/Seoul"}`이다. 첫 범위를 양력·한국 시간·시각 필수로 제한할지는 승인 사항이다. 음력·윤달, 시각 미상, 지원 연도, 입춘·절기와 날짜 변경 경계, 시간 보정 규칙을 확정하고 지원 밖 입력은 명시적으로 거절한다.
- Spring은 요청 DTO와 검증 의존성을 추가해 필수값, 실재 날짜, 시간, 지원 범위를 검사한다. Python도 독립 검증한다. 정상 응답은 200과 year, month, day, hour 각각의 stem, branch를 담은 JSON을 제안한다. 문자열 인코딩과 한글·한자 표기는 기준 사례와 함께 고정한다.
- 기존 PythonClient의 무인자 String 계약을 요청·응답 타입으로 변경한다. Spring Web의 HTTP 클라이언트로 구현하고 기본 주소는 `python.api-url=${PYTHON_API_URL:http://127.0.0.1:8000}`으로 둔다. Python은 별도 프로세스로 실행한다. 런타임에 상대 경로, 공유 파일, 프로세스 실행, 공용 DB가 필요 없게 한다. 원격 분리 시 HTTPS와 서버 인증은 이 경계에서 처리한다.
- sajupython 안에서 계산 함수와 FastAPI 어댑터, 의존성 명세, 테스트를 분리한다. 별도 보관된 엔진이 있다면 먼저 기준 사례로 검증해 재사용한다. 현재 저장소만으로는 계산 정확도나 기존 결과와의 동등성을 보증할 수 없다. 엔진과 기대값 확보 전에는 테스트 대역만 사용하고 임의 결과를 사용자에게 반환하지 않는다.

## 6. 파일별 유지·삭제·수정 계획

| 구분 | 대상과 작업 |
|---|---|
| 유지 | 기존 Maven Wrapper, 애플리케이션 진입점, Web, Lombok, 기본 테스트 스타터, React 라우터·레이아웃·Footer·스타일 및 세 모듈 경계 |
| A 삭제 | UserController, UserService, UserRepository, UserEntity, Role, LoginType, 회원 DTO 3개. V1 SQL과 DB 전용 테스트는 기준 버전에 보존하고 활성 빌드에서 제거 |
| A 수정 | pom에서 JPA 스타터, MySQL 드라이버, Flyway 두 모듈과 버전, DB 전용 spring-dotenv 제거. properties의 datasource, jpa, sql.init, flyway 설정 제거. 앱 이름 유지. .env.example의 DB 항목과 실행 안내 정리 |
| A 보안 | Security 스타터와 security-test는 경로 통제 및 검증용으로 유지 제안. SecurityConfig에서 필요한 메서드·경로와 오류 디스패치만 허용하고 나머지는 차단한다. 세션 생성은 끄고 CSRF 예외는 인증 쿠키를 쓰지 않는 계산 POST에 한정한다. |
| A 화면 | App.jsx의 Provider와 로그인 라우트, Header 로그인 링크 제거 후 Login.jsx, AuthProvider.jsx, hooks/useAuth.js 삭제. 홈과 공통 레이아웃 유지 |
| B 수정·추가 | Home 입력·결과 UI, vite.config.js 프록시, 사주 컨트롤러·서비스·PythonClient, HTTP 구현체, DTO, 오류 처리, Python 엔진·API·테스트 추가 또는 변경 |
| B 전환 후 삭제 | 실제 HTTP 왕복 검증 후 /test, PythonRunnerService, 출력용 test.py 제거. 이전 구현과 새 구현이 동시에 빈으로 등록되지 않게 교체 |

기존 Aiven·Flyway 문서는 과거 운영 기록임을 표시한다. 로컬 .env, 원격 DB, 테이블, 데이터와 마이그레이션 이력은 삭제하거나 변경하지 않는다. 적용된 V1을 고쳐 재실행하지 않는다.

## 7. 테스트 영향

| 기존 테스트 | 승인 후 처리 |
|---|---|
| SajuspringApplicationTests.contextLoads | 유지. DB 환경변수와 .env 없이, Python이 꺼진 상태에서도 기동하고 DataSource 빈이 없는지 확인한다. |
| FlywayCompatibilityTests 2건 | 모의 DataSource와 마이그레이션 가로채기를 이용한 Boot 호환성 검사, MySQL 파서의 CREATE TABLE 5개 검사다. Flyway 삭제 시 테스트 컴파일도 실패하므로 같은 변경에서 제외한다. |
| SchemaMigrationContractTests 1건 | Hibernate 메타데이터와 V1 users 정의 비교다. 엔티티 및 V1과 함께 활성 테스트에서 제거한다. |
| React 및 Python | package.json에 test 스크립트가 없고 test.py에는 검증문이 없다. lint와 빌드 외에 화면 시나리오, Python 단위·API 테스트를 추가한다. |

기존 4개 테스트 중 3개는 DB 계약 전용이다. 남는 기동 테스트만으로는 요청 경로나 계산 결과를 검증할 수 없다. Spring MVC 테스트, HTTP 대역 테스트, 실제 세 모듈 연동 검사를 구분한다.

## 8. 예상 문제와 대응

| 문제 | 대응과 확인 기준 |
|---|---|
| 기존 기동 테스트가 실제 DB에 접근하거나 로컬 .env가 누락 설정을 가림 | 제거 전에는 전체 컨텍스트 실행을 피한다. 제거 후 깨끗한 작업 사본에서 DB 없이 clean test를 수행한다. |
| 상대 경로, python 실행 파일, 첫 줄만 읽는 방식, 종료 코드·표준 오류·시간 제한 미처리 | A에서만 Spring 디렉터리 기준으로 확인하고 B에서 HTTP로 교체한다. 연결·응답 제한 시간을 별도로 설정한다. |
| Python 중단, 지연, 잘못된 응답 | 연결 실패는 503, 시간 초과는 504, 비정상 응답은 502로 구분하는 안이다. 입력 오류는 400으로 통일하고 Python의 422는 사용자 입력 문제로 확인될 때만 400으로 변환한다. 화면에서 재시도 가능하게 한다. |
| 입력 노출과 중복 요청 | POST 본문 사용, 입력·원문 오류 로그 금지, 응답에 Cache-Control no-store 적용, 요청 중 버튼 비활성화. 서로 다른 동시 요청의 결과가 섞이지 않는지 확인한다. |
| 보안 필터가 삭제된 경로의 404를 가리거나 오류 응답을 바꿈 | 핸들러 매핑 부재와 외부 접근 차단을 각각 검사한다. /users는 403 또는 404이며 목록이 반환되지 않아야 한다. 허용된 계산 요청에는 로그인 리다이렉트가 없어야 한다. |
| 계산 기준 차이 | 승인된 독립 기대값으로 일반일, 윤일, 절기 직전·직후, 자정 전후를 검증한다. 같은 구현이 만든 결과를 기대값으로 재사용하지 않는다. |

## 9. 승인 후 작업 순서와 통과 조건

명령은 Windows PowerShell 기준이며 각 모듈 디렉터리에서 실행한다. 각 단계가 통과한 뒤 다음 단계로 진행한다.

1. **기준 보존** — 루트에서 `git status --short`와 `git rev-parse HEAD` 확인 후 승인 시점의 커밋에 `git branch backup/pre-phase1 HEAD`로 보존점을 만든다. 기존 동명 브랜치는 덮어쓰지 않는다. Spring에서 `.\mvnw.cmd -v`, `.\mvnw.cmd dependency:tree`, `python ../sajupython/test.py`로 도구와 출력을 기록한다. React에서 `npm ci`, `npm run lint`, `npm run build`로 기존 오류를 구분한다.
2. **A 회원·DB 제거** — 6절의 백엔드 삭제와 관련 테스트 정리를 함께 수행한다. Spring에서 `.\mvnw.cmd clean test`와 `.\mvnw.cmd dependency:tree`를 실행한다. JPA, Hibernate ORM, spring-jdbc, HikariCP, MySQL, Flyway, 대체 DB가 남지 않고 기동 테스트가 통과해야 한다.
3. **A 익명 접근 확인** — 인증 UI를 정리하고 lint와 build를 반복한다. `.\mvnw.cmd spring-boot:run` 후 별도 터미널에서 `curl.exe -i http://localhost:8080/test`로 200과 hello python을 확인한다. /users 차단, 홈 렌더링, 로그인 링크·라우트 제거를 확인한다. 여기까지가 무DB 전환 검수점이다.
4. **B 계약과 엔진 확정** — 입력 범위, 산출 기준, 검증 사례, 응답 형식을 확정한다. Python에서 제안 모듈 app.py와 테스트 구성 후 `python -m pytest -q`로 기준 사례와 잘못된 날짜·시각을 확인한다. `python -m uvicorn app:app --host 127.0.0.1 --port 8000`으로 실행해 /calculate 직접 호출 결과도 대조한다.
5. **B Spring 전환** — HTTP 구현체와 POST를 연결한다. MockMvc로 익명 성공, 누락 필드, 2월 30일, 24시 등 오류 시 Python 미호출을 확인한다. HTTP 대역으로 연결 실패·지연·깨진 JSON 및 오류 매핑을 검증한다. PYTHON_API_URL을 다른 포트로 바꿔 재기동하고 코드 변경 없이 동일 결과가 나오는지 본다.
6. **B 화면 연결 및 최종 회귀** — `npm run dev` 후 새 브라우저 세션에서 입력 → 로딩 → 결과 → 재입력을 확인한다. Python 중지·재시작, 동시 요청, 새로고침을 시험한다. 브라우저가 Spring 경로만 호출하고 입력·결과가 영속 저장되지 않아야 한다. 임시 /test와 실행기 제거 후 Spring clean test, Python pytest, React lint·build 및 실제 왕복을 다시 수행한다.

**승인 시 구분할 사항**은 A의 DB·회원 제거 범위와 B의 신규 계산 구현 범위다. A는 현재 코드로 시작할 수 있다. B의 정확성 검수에는 재사용할 엔진의 위치 또는 새 계산 방식, 지원할 달력·시간 규칙과 신뢰할 수 있는 기대값이 필요하다. 변경은 단계별 커밋으로 분리하고 실패 시 해당 변경을 되돌린다. 이전 DB 버전 재기동은 실제 연결 대상과 Flyway 동작을 확인한 후에만 수행한다.
