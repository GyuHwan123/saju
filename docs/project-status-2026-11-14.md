# 사주 프로젝트 진행상황

- 작성일: 2026-11-14 (Asia/Seoul)
- 기준: 현재 로컬 소스, Git 이력, 저장소 내 작업 보고서
- 최근 커밋: `3e91440` — 2026-10-11, `feat: Aiven MySQL 연동 및 Flyway 초기 DB 스키마 구축`
- 이번 조사에서는 애플리케이션 실행·테스트·원격 DB 조회를 수행하지 않았다. 아래 과거 검증 결과는 해당 문서의 기록이며 오늘 재검증한 결과가 아니다.

## 1. 현재 상태

**화면 구조와 서버·DB 기반을 마련한 초기 개발 단계다.** Aiven MySQL 연결과 초기 스키마 적용까지 완료된 기록이 있으며, 실제 사주 계산과 회원 인증, 입력부터 결과 표시까지의 사용자 흐름은 아직 구현되지 않았다.

이전 [2026-10-11 현황 보고서](project-status-2026-10-11.md)에 남아 있던 Maven Wrapper 실행 실패와 DB 마이그레이션 부재는 이후 작업에서 해결됐다. 해당 보고서의 백엔드 검증 실패 내용을 현재 상태로 해석하면 안 된다.

| 영역 | 진행상황 | 남은 핵심 작업 |
| --- | --- | --- |
| 프런트엔드 | React 라우팅, 공통 레이아웃, 인증 상태 Context 구성 | 실제 입력 폼, 인증 API 연동, 사주 결과 화면 |
| 백엔드 | Spring Boot 구조, 사용자 조회, Python 호출 테스트 경로 구성 | 회원 인증, 사주 계산 API, 입력 검증, 오류 응답 |
| Python | `hello python` 출력 스크립트 | 실제 사주 계산 엔진과 JSON 입출력 |
| DB | Aiven 연결 및 Flyway V1 적용 완료 기록 | 프로필·결과 저장 로직과 데이터 접근 권한 |
| 검증 | DB 적용 당시 서버 기동 및 백엔드 테스트 통과 기록 | 현재 환경 재검증, 기능·통합·사용자 흐름 테스트 |
| 문서 | DB 설계·마이그레이션 작업 기록 존재 | 실행 안내와 API 명세 정리 |

## 2. 구성과 구현된 기능

### 프런트엔드 — `sajuview/`

- React `^19.2.6`, React Router DOM `^7.18.1`, Vite `^8.0.12`를 선언한다.
- `/`, `/login` 경로와 Header·Footer·Outlet 공통 레이아웃이 있다.
- 홈과 로그인 페이지는 제목만 표시하며, 입력 폼과 서버 호출은 없다.
- `AuthProvider`는 메모리에서 사용자 상태와 `login`, `logout`, `isLogin`을 제공한다. 서버 인증이나 새로고침 후 세션 복원은 구현되지 않았다.
- `useAuth`가 Context 파일과 별도 hook 파일에 중복 정의돼 있다.
- 컴포넌트·레이아웃 CSS 파일은 존재하지만 관련 JSX에서 import하지 않는다. 현재 진입점에서는 `index.css`를 불러온다.
- Vite의 백엔드 프록시 설정은 없고, API 연동 방식을 정해야 한다.

### 백엔드 — `sajuspring/`

- Spring Boot `3.5.15`, Java 목표 버전 `17`, JPA·Security·MySQL·Flyway를 사용한다.
- `GET /users`: `UserRepository.findAll()`로 사용자 엔티티 목록을 반환한다.
- `GET /test`: `SajuService` → `PythonClient` → `PythonRunnerService`를 통해 Python 출력을 반환하는 테스트 경로다.
- 사용자 엔티티, 권한·로그인 방식 enum, 가입·로그인·사용자 응답 DTO가 있다.
- 회원가입·로그인·로그아웃·현재 사용자 조회 API와 비밀번호 해싱 로직은 아직 없다. DTO 및 enum 정의만으로 해당 기능이 동작하지는 않는다.
- 사주 프로필·결과 및 외부 서비스용 테이블에 대응하는 엔티티·Repository·서비스는 아직 없다.

### Python — `sajupython/`

현재 `test.py`는 `print("hello python")`만 실행한다. 생년월일 입력, 양력·음력 변환, 절기와 간지 계산, 결과 해석은 구현되지 않았다.

Spring 호출은 `python ../sajupython/test.py`의 표준 출력 첫 줄을 읽는 방식이다. 작업 디렉터리와 PATH에 의존하며, 종료 코드 확인·표준 오류 처리·시간 제한·구조화된 결과 계약이 필요하다.

## 3. DB 기반 구축 현황

[V1 적용 결과](../sajuspring/FLYWAY-APPLIED.md)에 따르면 2026-10-11 Aiven MySQL에 다음 업무 테이블 5개와 `flyway_schema_history`를 생성했다.

| 테이블 | 역할 | 애플리케이션 연동 상태 |
| --- | --- | --- |
| `users` | 자체 회원 | 기존 JPA 엔티티 및 전체 조회 경로 존재 |
| `client_services` | 외부 서비스 등록 | 저장·조회 기능 미구현 |
| `external_user_links` | 서비스별 외부 사용자 식별 및 내부 회원 연결 | 저장·조회 기능 미구현 |
| `saju_profiles` | 소유자, 출생 정보, 달력·시간대 등 입력 | 저장·조회 기능 미구현 |
| `saju_results` | 계산 결과 JSON 및 엔진·결과 버전 | 저장·조회 기능 미구현 |

현재 설정은 Flyway `13.10.0`, `spring.flyway.enabled=true`, Hibernate `ddl-auto=validate`, SQL 초기화 `never`다. Flyway clean은 비활성화돼 있다. 적용된 V1을 수정하기보다 향후 변경을 새 버전 마이그레이션으로 관리해야 한다.

스키마에는 소유권 CHECK, 외래 키, 외부 서비스별 식별자 UNIQUE 등이 있다. 서비스별 조회 권한, 실제 달력 날짜 검증, 개인정보 보존·삭제, 결과 만료 처리는 애플리케이션에서 추가 구현해야 한다.

DB 문서는 작성 시점에 따라 내용이 다르다. `SCHEMA-DESIGN.md`, `FLYWAY-PREFLIGHT.md`, `FLYWAY-UPGRADE.md`의 적용 전 설명보다 최종 `FLYWAY-APPLIED.md`를 완료 여부 판단 기준으로 삼는다. 현재 DB의 가동 여부와 데이터 상태는 이번에 확인하지 않았다.

## 4. 확인된 검증 기록과 한계

| 항목 | 기존 기록 | 현재 해석 |
| --- | --- | --- |
| 프런트엔드 빌드 | 이전 현황 보고서에서 성공 | 오늘 실행하지 않음 |
| 프런트엔드 lint | 이전 현황 보고서에서 `react-refresh/only-export-components` 오류 2건 | 원인이 되는 Context·hook 동시 export 구조가 현재도 존재하며, 오늘 재실행하지 않음 |
| Python 출력 | 이전 현황 보고서에서 `hello python` 확인 | 실제 계산 검증은 아님 |
| Maven Wrapper | DB 연결 문서에서 실행 오류 수정 및 실행 성공 기록 | 이전 보고서의 Wrapper 실패는 후속 해결 기록 존재 |
| V1 마이그레이션 | 최종 적용 문서에서 1건 적용 성공 및 history 확인 | 오늘 원격 조회하지 않음 |
| 서버·JPA | 최종 적용 문서에서 웹 서버 기동·EntityManagerFactory 정상 확인 | 상시 운영·배포 상태를 뜻하지 않음 |
| 백엔드 전체 테스트 | 최종 적용 문서에서 4개 통과, 실패·오류 0 | 인증·계산·API 기능을 검증한 테스트는 아님 |

현재 백엔드 테스트 코드는 스키마 매핑 계약 1개, Flyway 호환성·SQL 파싱 2개, Spring 컨텍스트 로드 1개로 구성된다. 스키마 계약 및 Flyway 호환성 검사는 DB에 연결하지 않지만, 전체 컨텍스트 테스트는 실제 설정의 DB에 의존한다.

## 5. 우선 해결할 작업

| 우선순위 | 작업 | 완료 기준 |
| --- | --- | --- |
| 높음 | 사용자 조회 응답과 접근 권한 수정 | 엔티티 직접 반환을 DTO로 바꾸고 사용자 조회 권한을 검증 |
| 높음 | 사주 계산 입력·출력 계약 확정 | 양력·음력, 윤달, 출생 시각 미상, 시간대, 지원 연도와 JSON 결과 형식 정의 |
| 높음 | 실제 계산 엔진 및 Spring API 구현 | 기준 사례와 일치하는 계산 결과를 API로 반환 |
| 높음 | 입력·결과 화면 연결 | 사용자가 생년월일을 입력하고 결과 및 오류를 확인 가능 |
| 중간 | 회원 인증 구현 | 가입·로그인·로그아웃, 비밀번호 해싱, 인증 유지 및 권한 검사 |
| 중간 | 프로필·결과 저장 기능 구현 | 소유권에 따라 저장·조회하고 다른 사용자·서비스 접근 차단 |
| 중간 | 프런트엔드 정리 | Context·hook export 정리, lint 통과, CSS 연결 |
| 중간 | Python 실행 안정화 | 실행 경로 설정, 시간 제한, 실패 처리와 결과 검증 |
| 중간 | 문서 정리 | 실행 절차, 환경변수 예시, API 명세 및 과거 DB 문서 상태 갱신 |

현재 `SecurityConfig`는 모든 요청을 허용하고 `/users`는 비밀번호 필드를 가진 `UserEntity`를 직접 반환한다. 데이터가 존재하면 비밀번호 값이 응답에 포함될 수 있는 구조이므로 API 공개 전에 응답 DTO와 접근 제어를 우선 정리해야 한다. 실제 HTTP 응답은 이번 조사에서 확인하지 않았다.

## 6. 다음 개발 목표

다음 목표는 **생년월일 입력 → Spring 계산 API → Python 계산 → 결과 화면 표시** 흐름을 완성하는 것이다.

1. 비회원 계산 허용 여부와 필수 입력·결과 범위를 결정한다.
2. 계산 기준과 검증용 사례를 정하고 Python 엔진을 구현한다.
3. 입력 DTO·검증·오류 응답을 포함한 계산 API를 만든다.
4. 프런트엔드 입력 폼과 결과 화면을 연결한다.
5. 회원 기능과 프로필·결과 저장을 연결하고 소유권 검사를 적용한다.
6. 정상 입력·달력 경계·시간 미상·계산 실패·권한 거부를 포함한 통합 검증을 진행한다.

완료율이나 예상 완료일은 현재 확정된 요구사항과 일정 근거가 없어 수치로 산정하지 않았다.

## 7. 주요 근거

- [프런트엔드 라우팅](../sajuview/src/App.jsx), [인증 상태](../sajuview/src/contexts/AuthProvider.jsx)
- [사용자 API](../sajuspring/src/main/java/com/saju/controller/UserController.java), [보안 설정](../sajuspring/src/main/java/com/saju/config/SecurityConfig.java)
- [Python 호출](../sajuspring/src/main/java/com/saju/service/PythonRunnerService.java), [Python 스크립트](../sajupython/test.py)
- [DB 및 Flyway 설정](../sajuspring/src/main/resources/application.properties), [초기 스키마](../sajuspring/src/main/resources/db/migration/V1__initial_saju_schema.sql)
- [스키마 설계](../sajuspring/SCHEMA-DESIGN.md), [최종 DB 적용·검증 기록](../sajuspring/FLYWAY-APPLIED.md)

이번 작업에서는 이 진행상황 문서 1개만 추가했다. 비밀 환경변수와 DB 접속 정보는 문서에 포함하지 않았다.
