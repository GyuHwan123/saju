# 사주 API 프로젝트 배포 로드맵

## 1. 목표 및 제약 조건

- React(Vite), Spring Boot(Java 17), Python 기존 코드 최대한 유지. FastAPI는 Phase 1-B 승인 후 구축
- DB 및 회원가입·로그인 의존성을 제거하고 링크 하나로 이용 가능한 서비스 제공
- 초기 사용자 10명 확보를 목표로 무료 운영 시도
- 구형 노트북에서 Docker를 실행하지 않고 GitHub 연동 클라우드 빌드 활용
- Oracle Cloud 계정 확보를 전제로 하지 않음
- Render 무료 인스턴스에 React 정적 파일, Spring Boot, Python/FastAPI를 단일 Docker 컨테이너로 배포한다. 메모리, CPU, 응답 시간을 측정하고 최적화한 후에도 자원 부족이나 안정성 문제가 지속되면 Python만 Koyeb으로 분리한다.

## 2. 목표 아키텍처

```text
사용자 브라우저 (HTTPS)
        |
Render 무료 인스턴스 (단일 Docker 컨테이너)
        |
Spring Boot (외부 공개 포트)
  |-- React 빌드 결과물 (정적 파일)
  |-- REST API / 입력 검증 / 보안
        |
        | HTTP: 127.0.0.1:8000
        v
Python / FastAPI (내부 전용)
```

React는 빌드 후 Spring Boot의 정적 리소스로 제공한다. Node.js는 빌드 단계에서만 사용한다. Spring Boot와 Python은 독립 프로세스로 실행하고 Supervisor 등의 프로세스 관리 도구로 관리한다. Docker Compose나 별도 VM은 초기 배포의 필수 조건이 아니다.

## 3. 단계별 실행 계획

### Phase 0. 무료 배포 환경 확인

- [ ] Render, Koyeb의 최신 무료 RAM/CPU, 빌드 제한, 절전 정책, 트래픽 한도 확인
- [ ] GitHub 연동 및 Dockerfile 기반 원격 빌드 지원 확인
- [ ] 가입 조건, 결제수단 요구 여부, 초과 과금 정책 확인
- [x] 초기 배포 대상으로 Render 무료 인스턴스 선정

512MB는 검토용 가정이며 최신 제공 조건이나 실제 실행 가능성을 보장하지 않는다.

### Phase 1. 기존 코드 분석 및 DB 의존성 제거

#### Phase 1-A. DB 없이 연결 확인

- [x] [사전 분석](phase1-analysis.md) 및 변경 전 backup/pre-phase1 브랜치 보존
- [x] 회원 코드, DB 설정, JPA, JDBC, Flyway 및 활성 마이그레이션 제거
- [x] Spring Security와 GET /test의 Python 프로세스 호출 유지 및 회귀 테스트

#### Phase 1-B. 별도 승인 대기

- [ ] 서비스 기능, 계산 기준과 검증 사례 확정
- [ ] 계산 엔진, FastAPI, HTTP 연동, 입력 검증 및 React 화면 구현과 테스트

### Phase 2. React와 Spring Boot 통합

- [ ] `npm ci` 및 `npm run build`로 React dist 생성
- [ ] 빌드 결과물을 Spring Boot 정적 리소스에 포함하도록 빌드 자동화
- [ ] 프론트 API 주소를 `/api/...` 형태의 동일 출처 상대 경로로 구성
- [ ] SPA 라우팅을 사용하는 경우 새로고침 시 fallback 설정 (API 경로 제외)
- [ ] JAR 실행 후 첫 화면, 정적 파일, 사주 요청 정상 동작 확인

개발 환경은 기존처럼 React, Spring Boot, Python을 각각 실행해도 된다.

### Phase 3. 단일 Docker 이미지 구성

- [ ] 멀티 스테이지 Dockerfile 작성: Node 빌드 → Java 빌드 → Java/Python 실행 이미지
- [ ] Python 의존성 설치 및 버전 고정
- [ ] Supervisor 등으로 Spring Boot와 Uvicorn 실행 및 종료 신호 관리
- [ ] Spring Boot는 플랫폼이 요구하는 외부 포트에 바인딩
- [ ] Python은 통합 배포 시 127.0.0.1:8000에 바인딩
- [ ] 프로세스 장애 시 재시작 또는 컨테이너 실패 처리 정책 설정
- [ ] 로그를 stdout/stderr로 출력하고 헬스체크 구성
- [ ] 비밀값은 플랫폼 환경변수로 관리하고 이미지/Git에 포함하지 않음

Spring 설정 예시:

```yaml
python:
  api-url: ${PYTHON_API_URL:http://127.0.0.1:8000}
```

JVM 힙 제한과 Python 단일 워커는 필요할 때 실측을 바탕으로 적용한다. JVM 힙 제한은 전체 프로세스 메모리 제한이 아니다.

### Phase 4. Render 무료 인스턴스 배포

- [ ] GitHub에 변경사항과 Dockerfile push
- [ ] 선택한 플랫폼에서 저장소, 브랜치, Dockerfile 경로 지정
- [ ] 원격 빌드 및 실행 로그 확인
- [ ] 공개 HTTPS URL 접속 및 사주 결과 확인
- [ ] Python 포트가 외부에 공개되지 않는지 확인
- [ ] 절전 후 첫 요청, 재시작, 오류 응답 확인

### Phase 5. 자원 측정 및 안정화

- [ ] 시작 직후/유휴/요청 처리 중 RAM 및 CPU 측정
- [ ] 첫 요청과 정상 가동 중 응답 시간 구분 측정
- [ ] 동시 요청 1 → 5 → 10 등 소규모 부하 테스트 (플랫폼 정책 준수)
- [ ] 응답 시간 p50/p95, 오류율, OOM 및 재시작 여부 기록
- [ ] 불필요한 라이브러리, JVM 설정, Python 워커 수 최적화
- [ ] 요청 크기 제한, 타임아웃, 입력 검증, 요청 빈도 제한 검토
- [ ] 생년월일·출생시간 등 개인 입력값이 로그에 불필요하게 남지 않도록 처리

판단 기준: 정상적인 예상 사용량에서 반복적인 OOM, 재시작, CPU 포화 또는 허용하기 어려운 응답 지연이 최적화 이후에도 발생하면 분리 배포를 검토한다. 구체적인 성능 목표는 초기 실측 후 결정한다.

### Phase 6. 최적화 후에도 자원 부족 또는 불안정이 지속되면 Python을 Koyeb으로 분리

```text
사용자 → Render: Spring Boot + React
                  |
                  | HTTPS + 서버 간 인증
                  v
         Koyeb: Python / FastAPI
```

- [ ] 통합 Dockerfile에서 Python 실행 부분을 제거하고 개별 배포 설정 작성
- [ ] Python을 Koyeb에 배포하고 플랫폼 포트에 바인딩
- [ ] `PYTHON_API_URL`을 새 서버 주소로 변경
- [ ] 서버 간 인증, HTTPS, 타임아웃 및 오류 처리 확인
- [ ] 새 Python 서버 정상 동작 확인 후 Spring 전환
- [ ] 분리 전후 메모리, 응답 시간, 오류율 비교 및 롤백 가능 상태 유지
- [ ] 첫 화면의 절전 지연이 문제라면 React만 별도 정적 호스팅하는 방안 검토

## 4. 분리 가능성을 유지하는 설계 원칙

- Java와 Python의 소스, 의존성 및 테스트는 독립적으로 유지한다.
- 통신은 HTTP API 계약을 통해서만 수행한다.
- 상대 프로세스의 파일, 메모리, 로컬 경로에 직접 의존하지 않는다.
- 서버 주소와 인증 정보는 환경변수로 관리한다.
- 개별 Dockerfile은 실제 분리가 필요할 때 작성해도 된다.
- API 계약을 유지하면 배포 구조가 바뀌어도 핵심 비즈니스 로직 변경을 최소화할 수 있다.

## 5. Codex 작업 요청 시 전달할 원칙

기존 프로젝트를 먼저 분석하고 변경 계획을 제시한다. 새 프로젝트를 처음부터 생성하지 않는다. 기존 사주 계산 및 React-Spring-Python 연동 코드를 최대한 유지한다. DB 제거, 정적 파일 통합, Docker 구성은 단계별로 진행하고 각 단계의 테스트 결과를 확인한 뒤 다음 단계로 넘어간다. 실제 저장소 구조와 빌드 도구를 확인하기 전 경로나 파일명을 확정하지 않는다.

## 6. 완료 기준 및 포트폴리오 기록

- 공개 URL 하나로 로그인 없이 사주 서비스를 이용할 수 있음
- 로컬 Docker 없이 GitHub 기반 클라우드 빌드 및 배포 성공
- 정상 요청, 잘못된 입력, Python 장애 및 절전 복귀 테스트 완료
- 무료 자원 범위에서 운영 가능 여부를 실측으로 판단
- 배포 구조 선택 이유, 제약 조건, 성능 측정 및 개선 결과 문서화
- 필요 시 분리 배포할 수 있는 구조 유지

## 7. GitHub에 문서 추가

프로젝트 루트의 `docs/saju-deployment-roadmap.md`에 이 파일을 저장한 후:

```bash
git status
git branch --show-current
git add docs/saju-deployment-roadmap.md
git diff --cached
git commit -m "docs: add saju deployment roadmap"
git push
```

현재 브랜치에 upstream이 없다면 `git push -u origin <현재 브랜치명>`을 사용한다. 기존에 스테이징한 변경사항이 있다면 커밋 전에 확인한다.
