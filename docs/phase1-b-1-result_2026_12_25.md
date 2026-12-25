# Phase 1-B-1 결과 (2026-12-25)

2026-12-25 · Windows, Python 3.12.0 · [계산 규칙과 기준 사례](saju-calculation-rules-v1_2026_12_25.md)

**독립 Python 엔진과 POST /internal/v1/calculate를 구현했다.** pytest 45건, 지원 기간 47,117일 음양력 왕복, 절기 1,572건 교차 비교를 수행했다. 이 중 KASI 공표 자료와 직접 대조한 것은 음력·일진 5개 날짜와 2024·2026년의 절입 24개다. 모든 날짜를 공식 자료로 독립 검증한 것은 아니다.

## 1. 변경 범위

| 경로 (sajupython 기준) | 역할 |
|---|---|
| saju/calendar_kr.py | 요청별 한국 음력 변환, 윤달 역검사, 서울 시각 중복·공백 판정 |
| saju/terms.py, terms.txt | Python 패키지 내부의 오프라인 절입 표, 두 산출 시각에 대한 구간 검색 |
| saju/pillars.py, luck.py | 간지 순환, 오행·십성, 대운·세운, 원 생일 기준 월말 보정 함수 |
| saju/engine.py | 기준 순간과 입력을 받아 결과를 조합한다. FastAPI와 독립적이며 추후 두 명식을 계산할 때 재사용할 수 있다 |
| saju/api.py | Pydantic 입력·응답 모델, 오류 변환과 no-store 처리 |
| tools/ | 절기표 생성·대조, 음양력 전수 왕복, 성능 측정 |
| tests/ | 규칙 및 API 회귀 테스트 |

기존 test.py와 Spring GET /test 경로를 유지했다. 스크립트 단독 출력 hello python을 확인했다. 이번에는 Spring을 실행하지 않았다. Spring·React 소스, DB, Gemini, 궁합, Docker 및 배포 설정 변경은 없다.

## 2. 선정 근거와 의존성

- **운영** [requirements.txt](../sajupython/requirements.txt)에 [korean-lunar-calendar 0.4.0](https://pypi.org/project/korean-lunar-calendar/0.4.0/)(MIT), tzdata 2026.6, FastAPI 0.168.4, Pydantic 2.14.4, Uvicorn 0.58.0을 고정했다. 한국 음양력 변환기는 외부 의존성 없는 내장 표 방식이며 양력 1000-02-13~2050-12-31, 음력 1000-01-01~2050-11-18을 명시한다. 실제 서비스 범위는 전후 절기 확보 구간으로 제한한다. 리눅스와 Windows의 시스템 시간대 자료 차이를 줄이기 위해 tzdata 패키지의 서울 자료를 직접 읽는다.
- **검증** [requirements-verify.txt](../sajupython/requirements-verify.txt)는 운영 목록을 포함하고 [lunar-python 1.5.0](https://pypi.org/project/lunar-python/1.5.0/)(MIT, 외부 의존성 없음), [Skyfield 1.55](https://pypi.org/project/skyfield/1.55/)(MIT), skyfield-data 7.0.0, NumPy, jplephem, sgp4, pytest, httpx, psutil을 고정한다. Skyfield는 certifi도 사용한다. 직접 채택 버전은 고정했다. 모든 전이 패키지의 해시 잠금은 하지 않았다.
- lunar-python은 1900~2030년 12절 추출을 확인했다. [ShouXingUtil](https://github.com/6tail/lunar-python/blob/master/lunar_python/util/ShouXingUtil.py)의 일수 1/3 가산을 설치본에서 확인하고 UTC+8로 해석했다. 중국 음력을 한국 음력으로 사용하지 않는다. [Skyfield의 태양 황경 계산](https://rhodesmill.org/skyfield/almanac.html)과 독립 대조했다. 두 후보 모두 분 단위 KASI 표본과 일치하는지 검토하되 자동 단언은 Skyfield 표에 적용했다.
- **운영 결정** 경량 후보 하나에 의존하는 대신 Skyfield의 UTC 초와 lunar-python의 초 차이를 사전 계산해 함께 저장했다. 양쪽 시간에 따라 결과가 달라지면 확정하지 않는다. 두 천문 계산 라이브러리와 원본 천문력은 운영에서 불필요하다. 계산 함수는 네트워크 없이 동작한다.
- **천문력 출처·조건** 다운로드 전 [NASA/JPL SSD FAQ](https://ssd.jpl.nasa.gov/faq.html)의 공개 데이터 안내와 [skyfield-data 배포 정보](https://pypi.org/project/skyfield-data/7.0.0/)를 확인했다. PyPI wheel 표기 17.0 MB, 패키지 코드는 MIT다. JPL DE421 및 IERS 자료의 출처는 코드 라이선스와 구별했다. 검증에 사용한 DE421은 NASA/JPL Solar System Dynamics 제공, 2026-12-25 취득, 16,788,480바이트, SHA-256 `a20a7139da04cbc462454634918e9a9ca69127044e2cc9d4f9c16e238d2deedc`다. DE421의 2053년 10월까지의 범위 중 1900~2030년을 사용했다. 시간척도는 Skyfield 내장 자료를 사용했다. 원본 BSP·IERS 파일은 Git에 포함하지 않았다.

## 3. API 사용법

sajupython에서 가상환경을 활성화한 뒤 실행한다. 새 환경은 `python -m venv .venv` 후 Windows PowerShell에서 `.\.venv\Scripts\Activate.ps1`로 활성화할 수 있다.

```powershell
python -m pip install -r requirements.txt
python -m uvicorn saju.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

아래 JSON을 Content-Type application/json으로 POST /internal/v1/calculate에 보낸다. 모델은 로컬 /openapi.json에서도 확인할 수 있다.

```json
{
  "rulesVersion": "v1",
  "asOf": "2026-12-25T00:00:00Z",
  "birth": {
    "calendar": "SOLAR",
    "date": {"year": 2024, "month": 2, "day": 10},
    "leapMonth": false,
    "birthTime": "12:00",
    "timeZone": "Asia/Seoul",
    "directionBasis": "MALE"
  }
}
```

성공 200은 rulesVersion, asOf, pillars, elements, tenGods, luckCycles, annualLuck, warnings를 반환한다. 예제는 갑진·병인·갑진·경오, 오행 3/2/2/1/0(목화토금수), 대운 8개로 첫 시작은 96개월이다. 각 구간은 startAgeMonths 이상 endAgeMonthsExclusive 미만이다. 실제 날짜를 원하는 내부 호출자는 luck.cycle_date에 출생일과 각 월령을 전달할 수 있다. 인증을 구현하지 않은 내부 API이므로 외부 공개하지 않는다.

형식 오류와 미지원 값은 422와 code, message로 전달하고 요청 원문은 돌려주지 않는다. 예로 INVALID_REQUEST, INVALID_DATE, INVALID_LUNAR_DATE, INVALID_LEAP_MONTH, AS_OF_OUT_OF_RANGE, DATE_OUT_OF_RANGE, FUTURE_BIRTH, AMBIGUOUS_TIME, NONEXISTENT_TIME이 있다. 불확실한 결과는 200에서 해당 값만 null 또는 빈 배열로 두고 warnings를 제공한다. 자세한 규칙은 [v1 문서](saju-calculation-rules-v1_2026_12_25.md)에 있다.

## 4. 실행 및 검증 결과

아래 명령은 sajupython의 .venv Python 기준이다. 첫 설치는 후보를 설치한 다음 실제 버전을 확인해 파일에 고정했다.

| 실행 | 결과 |
|---|---|
| `python -m pip check` | 두 환경 모두 의존성 오류 없음. 별도 .venv/runtime에 requirements.txt만 새로 설치했다. Skyfield·NumPy·lunar_python·psutil·pytest·httpx가 없는 상태에서 API 핸들러에 윤2월 입력을 전달해 오행 합계 8 확인 |
| `python -m pytest -q` | 최종 45 passed, 2.57초. 시간 미상·평/윤달·윤일·절입·자정·시주·과거 시간대·오행·십성·대운 방향 및 반올림·월말·세운·입력 오류와 응답 모델 포함 |
| `python -m tools.check_calendar` | 1901-01-01~2029-12-31 총 47,117일 양력→음력→양력 일치. 동일 변환기의 내부 일관성 검사다 |
| `python tools/verify_terms.py --write` 후 `python tools/verify_terms.py` | 1900~2030년 1,572건 재계산 표와 저장 표 일치. 절대 차 평균 10.592초·최대 46초. 분의 바닥값이 달랐던 경우 276건 중 1972년 이후는 11건. --write는 표 재생성 시에만 사용 |
| KASI 표본 | 2023년 평·윤 2월 초하루, 2024년 설, 2026년 12월 1·2일의 일진·음력 일치. 2024·2026년 12절 각 12개는 Skyfield 초를 분 반올림해 모두 일치. 모든 서비스 연도의 절입 전후 구간 검사도 통과 |
| 동시성 | ASGI에서 평달·윤달·시각 미상·잘못된 윤달 4종을 총 64개 동시 제출. 개별 요청 응답과 모두 동일. no-store와 200/422 확인 |
| Uvicorn 실제 HTTP | 127.0.0.1 임시 포트에서 빈 요청 422, 위 정상 요청 200, 오행 총합 8 및 대운 8개 확인 후 종료 |

검증 도중 초기 가상환경 설치 완료 전에 실행해 Skyfield 모듈을 찾지 못했다. 설치 완료 후 실제 모듈명 almanac_east_asia를 사용해 해결했다. Starlette TestClient의 httpx 지원 중단 예고에 맞춰 테스트를 httpx.ASGITransport로 구성했다. pytest의 매개변수 이터레이터 경고는 리스트로 변경해 해결했다.

### 성능 측정

`python -m tools.benchmark calendar`, `lunar`, `sky`, `api`로 각각 별도 프로세스에서 측정했다. 초기화는 패키지 import 및 필요한 데이터 준비 시간이다. RSS는 측정 종료 시 프로세스 전체 상주 메모리로, 최대값이나 모듈만의 증가량이 아니다.

| 작업 | 횟수 | 초기화 ms | 중앙값 ms | p95 ms | RSS MiB |
|---|---:|---:|---:|---:|---:|
| 한국 달력 양력 1일 변환 | 500 | 6.16 | 3.97 | 9.29 | 23.81 |
| lunar-python 연간 절기표 조회 | 125 | 48.85 | 8.86 | 14.74 | 25.00 |
| Skyfield 연간 24절기 탐색 | 125 | 648.89 | 68.80 | 163.28 | 49.79 |
| FastAPI 윤달 계산, ASGI 순차 호출 | 500 | 1,249.79 | 11.79 | 17.52 | 48.32 |

API 첫 호출은 86.02ms로 통계에서 제외했다. 온라인 네트워크나 Render 환경의 성능 측정은 아니다. 전수 검사도 병행한 개발 PC의 단일 측정이며 연간 절기 계산과 단일 날짜 변환의 작업량은 다르다. 월말 보정 유틸리티 추가 전 API 측정이며 해당 함수는 API 경로에서 호출하지 않는다.

## 5. 한계 및 다음 승인 시 확인 사항

1. 고정 표에 따라 asOf의 서울 기준 연도는 1901~2029년이다. 기간 연장 시 천문력, 시간대와 윤초 변경을 검토하고 표를 재검증한다. 과거 한국 지역시와 현대 UTC 확립 이전의 초 단위 차이는 독립적으로 확정하지 못했다. 두 계산법이 일치해도 모든 역사적 경계의 정확성을 보장하지 않는다.
2. 승인된 절입 기준은 유지하되 두 계산이 다른 동안은 미확정으로 처리했다. 기존 초안의 annualLuck 객체도 이 구간에는 null일 수 있다. B-2 DTO가 ANNUAL_AMBIGUOUS와 LUCK_AMBIGUOUS를 포함한 누락 상태를 처리해야 한다. 한 시각으로 강제 통일하려면 별도의 신뢰 가능한 초 단위 기준을 확정해야 한다.
3. 시간 미상 또는 불확실한 항목은 임의로 채우지 않는다. 입력 시각이 분 단위이므로 절입과 정확히 같은 순간의 0개월 대운을 독립 입력할 수 없다. 전후 값이 다르면 표시를 보류한다.
4. 실제 공개 전 장시간 부하와 최대 메모리 측정은 남아 있다. 이번에는 B-2 이후 작업을 시작하지 않았다.

## 6. Git

기준 refactor/phase1-a의 a4d1a76에서 refactor/phase1-b-1을 만들었다. 시작 시 미추적이었던 docs/phase1-b-analysis.md와 docs/phase1-b-service-plan.md는 편집하거나 스테이징하지 않았다.

- 36f139b · 의존성, 검증 도구와 오프라인 절기표
- a93b752 · 계산 엔진과 규칙 테스트
- 831a10f · FastAPI 계약, 동시성 검증과 성능 도구
- 301760c · 대운 월말 보정과 추가 테스트
- 문서 커밋은 `git log -1 -- docs/phase1-b-1-result.md`로 확인할 수 있다. main 병합 및 원격 push는 하지 않았다.
