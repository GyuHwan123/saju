# Phase 1-A 구현 결과 (2026-12-25)

2026-12-25 · `refactor/phase1-a` · DB 없는 Spring 기동과 익명 Python 연결 확인 완료

## 구조와 파일 변경

[변경 전 상세 구조](phase1-analysis_2026_12_25.md)에서 세 모듈의 위치를 그대로 유지했다.

| 영역 | 변경 전 | 변경 후와 이유 |
|---|---|---|
| sajuspring/src/main/java/com/saju | 회원과 사주 경로 공존 | controller/UserController, service/UserService, repository/UserRepository, entity/{UserEntity,Role,LoginType}, dto/{LoginDto,SignupDto,UserDto} 삭제. 회원 조회와 인증 모델 의존성 제거 |
| 같은 패키지 | 모든 요청 허용, CSRF 비활성 | SajuspringApplication에서 기본 사용자 자동 생성 제외. config/SecurityConfig는 세션을 만들지 않고 GET /test와 내부 ERROR 디스패치만 허용. 나머지는 거부하고 CSRF 기본 보호 유지 |
| 사주 연결 | SajuController → SajuService → PythonClient → PythonRunnerService → sajupython/test.py | 모두 유지. 기존 로컬 프로세스 왕복을 검증하기 위한 경로 |
| sajuspring/src/main/resources | MySQL 및 Flyway 설정, db/migration/V1__initial_saju_schema.sql | application.properties에는 앱 이름만 유지. V1과 모듈 루트 .env.example 삭제. 과거 스키마는 백업 브랜치에 보존 |
| sajuspring/src/test/java/com/saju | 기동 및 DB 계약 4건 | FlywayCompatibilityTests와 SchemaMigrationContractTests 삭제. SajuspringApplicationTests를 DataSource 부재, 익명 연결, 사용자 매핑 제거와 접근 차단 3건으로 변경 |
| sajuview/src | 홈과 로그인, 인증 상태 관리 | App.jsx에서 Provider와 로그인 라우트 제거, components/Header.jsx에서 로그인 링크 제거. pages/Login.jsx, contexts/AuthProvider.jsx, hooks/useAuth.js 삭제. main.jsx, MainLayout, Home, Footer, CSS 및 라우터 유지 |
| 문서 | 배포 후보 검토 및 DB 운영 자료 | README에 실행 방법과 과거 DB 문서 구분 추가. AIVEN-DB, FLYWAY-*, SCHEMA-DESIGN 원본 유지. [로드맵](saju-deployment-roadmap_2026_12_19.md)에 Render 무료 단일 컨테이너 → 메모리·CPU·응답 시간 측정과 최적화 → 문제가 지속되면 Python만 Koyeb으로 분리하는 결정 반영 |

### 의존성

sajuspring/pom.xml에서 spring-boot-starter-data-jpa, mysql-connector-j, flyway-core, flyway-mysql, flyway.version, spring-dotenv 제거. 전이 의존성인 Spring JDBC, Hibernate ORM, HikariCP도 최종 트리에서 제외됐다. 별도 대체 DB를 추가하지 않았다. Java 17 대상, Spring Web, Security, DevTools, Lombok, 테스트 스타터와 security-test, Maven Wrapper는 유지했다. React 패키지 변경은 없다.

## 실행 결과 및 오류 처리

Windows PowerShell에서 각 모듈을 작업 디렉터리로 사용했다. DB_* 및 SPRING_DATASOURCE* 환경변수가 없음을 확인했다. 기존 로컬 .env는 그대로 두었고 로더를 제거했다. 원격 DB 접속과 데이터 조작은 수행하지 않았다.

| 명령 또는 검사 | 실제 결과 |
|---|---|
| Spring에서 `.\mvnw.cmd -B clean test dependency:tree package "-DoutputFile=target/tree.txt"` | BUILD SUCCESS. javac release 17. Surefire 3건, 실패·오류·건너뜀 각 0. MVC 테스트에서는 PythonClient 대역 사용 |
| `Select-String 'mysql\|flyway\|jdbc\|hibernate\|hikari\|dotenv\|jpa\|:h2:' target/tree.txt` | 일치 없음. 컨텍스트에서 DataSource 빈 0개 확인 |
| `java -jar target/sajuspring-0.0.1-SNAPSHOT.jar --server.address=127.0.0.1 --server.port=18081` | 10.372초에 기동 로그 확인. 실제 Python 3.12.0을 사용하는 별도 통합 확인 |
| `curl.exe -sS -w "%{http_code}" http://127.0.0.1:18081/test` | 200, 본문 `hello python` |
| 같은 명령의 경로를 `/users`로 변경 | 403 Forbidden. 오류 메타데이터만 반환. MVC 테스트에서도 매핑 부재 확인 |
| sajuview에서 `npm.cmd run lint`, `npm.cmd run build` | 기존 node_modules 사용. ESLint 진단 없음, Vite 8.0.16 빌드 성공, 28개 모듈 변환 |
| `node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 4173 --strictPort` 후 Edge `--headless --dump-dom http://127.0.0.1:4173/` | HTTP 200. 헤더, 홈 링크, 홈 화면 제목과 푸터 렌더링 확인. 로그인·회원가입 표시 없음. 테스트 서버 두 개 모두 종료 |
| 루트에서 `git grep -inE 'login\|signup\|useAuth\|authprovider\|회원가입\|로그인\|jdbc\|flyway\|mysql\|jpa' -- sajuspring/src sajuview/src sajuspring/pom.xml` | 일치 없음 |

- 첫 Maven 실행은 샌드박스에서 C:\.m2\repository 생성 실패. 사용자 Maven 캐시 접근 권한으로 재실행해 해결했다.
- 내장 브라우저 연결 실패로 임시 프로필의 Edge를 사용했다. 첫 출력 명령은 DOM이 보였지만 종료 코드 1이었다. 재실행에서 Edge 종료 코드 0과 DOM 조건 통과를 확인했다.
- Git의 LF → CRLF 변환 예고가 있었다. 줄바꿈 정책은 변경하지 않았다.

## 한계와 Phase 1-B 전 확인 사항

- 로컬 JDK 21.0.8로 Java 17 대상 빌드 및 실행을 검증했다. JDK 17 런타임 자체는 검증하지 못했다.
- /test는 Spring 모듈 기준 상대 경로와 PATH의 python에 의존한다. React 홈은 이 경로를 호출하지 않는다. 계산 기능 및 세 모듈 전체 사용자 흐름은 아직 없다.
- 별도 승인 전 기능 범위, 양력·음력·윤달, 출생 시간 미상, 시간대, 절기 경계, 기준 사례와 기대값을 확정해야 한다. HTTP 요청·응답과 오류 처리, 시간 제한, Python 주소 설정도 1-B에서 검토한다. FastAPI, 정적 파일 통합, Docker 및 실제 배포·성능 측정은 수행하지 않았다.

## Git 기록

시작 시 main과 origin/main은 f8d31e7이었다. 유일한 미추적 파일 phase1-analysis.md는 내용 그대로 작업 브랜치에 포함했다. backup/pre-phase1은 f8d31e7을 가리키며 V1 SQL의 존재를 git ls-tree로 확인했다. 과거 구현과 DB 이력은 해당 브랜치에서 조회할 수 있다. main 병합과 원격 push는 하지 않았다.

1. `9298f39` 사전 분석 보존 및 배포 전략 반영
2. `565e9df` Spring DB·회원 제거, 접근 통제와 테스트 및 README
3. `34131d3` React 로그인 경로와 인증 상태 제거
4. `docs: record phase 1-A verification results` 이 결과 문서. 해시는 `git log -1 -- docs/phase1-a-result.md`로 확인할 수 있다.
