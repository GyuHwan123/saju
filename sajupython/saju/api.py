from typing import Annotated, Literal

from fastapi import FastAPI, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator

from .calendar_kr import InvalidBirth
from .engine import calculate
from .time_candidates import summarize
from .naming import NameAnalysis, NameInput, analyze_name


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class BirthDate(Model):
    year: int = Field(strict=True, ge=1900, le=2029)
    month: int = Field(strict=True, ge=1, le=12)
    day: int = Field(strict=True, ge=1, le=31)


class Birth(Model):
    calendar: Literal["SOLAR", "LUNAR"]
    date: BirthDate
    leapMonth: Annotated[bool, Field(strict=True)]
    birthTime: Annotated[str, Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")] | None
    timeZone: Literal["Asia/Seoul"]
    directionBasis: Literal["MALE", "FEMALE", "OMIT"]


class Request(Model):
    birth: Birth
    asOf: AwareDatetime
    rulesVersion: Literal["v1"]

    @field_validator("asOf", mode="before")
    @classmethod
    def require_iso(cls, value):
        if not isinstance(value, str) or "T" not in value or not value.endswith(("Z", "+00:00")):
            raise ValueError("UTC timestamp required")
        return value


class Pillar(Model):
    stem: str
    branch: str


class Pillars(Model):
    year: Pillar | None
    month: Pillar | None
    day: Pillar
    hour: Pillar | None


class Elements(Model):
    wood: int
    fire: int
    earth: int
    metal: int
    water: int
    total: int


class Luck(Pillar):
    startAgeMonths: int
    endAgeMonthsExclusive: int


class Annual(Pillar):
    year: int
    tenGod: str


class Chart(Model):
    rulesVersion: Literal["v1"]
    asOf: AwareDatetime
    pillars: Pillars
    elements: Elements
    tenGods: Pillars
    luckCycles: list[Luck]
    annualLuck: Annual | None
    warnings: list[Literal["UNKNOWN_TIME", "TERM_AMBIGUOUS", "DIRECTION_OMITTED",
                           "LUCK_AMBIGUOUS", "ANNUAL_AMBIGUOUS"]]


class Error(Model):
    code: str
    message: str


app = FastAPI(title="Saju calculation", version="1")


@app.exception_handler(RequestValidationError)
@app.exception_handler(InvalidBirth)
async def invalid(_, exc):
    code = str(exc) if isinstance(exc, InvalidBirth) else "INVALID_REQUEST"
    return JSONResponse({"code": code, "message": "입력값과 지원 범위를 확인하세요."},
                        status_code=422, headers={"Cache-Control": "no-store"})


@app.post("/internal/v1/calculate", responses={422: {"model": Error}})
def chart(payload: Request, response: Response) -> Chart:
    response.headers["Cache-Control"] = "no-store"
    return Chart(**calculate(payload.birth.model_dump(), payload.asOf, payload.rulesVersion))



class RequestV2(Request):
    timeMode: Literal["EXACT", "RANGE", "UNKNOWN"]
    timeBand: Literal["DAWN", "MORNING", "AFTERNOON", "EVENING"] | None


class Window(Model):
    start: str
    end: str
    offsetSeconds: int


class Fact(Model):
    pillar: Pillar
    tenGods: Pillar


class Option(Fact):
    windows: list[Window]


class Bounds(Model):
    min: int
    max: int


class TimeAnalysis(Model):
    mode: Literal["RANGE", "UNKNOWN"]
    band: str | None
    coverageWarnings: list[str]
    common: dict[str, Fact]
    conditional: dict[str, list[Option]]
    unresolved: list[str]
    elementsByType: dict[str, Bounds]
    directions: list[Literal["FORWARD", "REVERSE"]]
    startAgeMonthsOptions: list[int]


class ResultV2(Model):
    chart: Chart
    timeAnalysis: TimeAnalysis | None


@app.post("/internal/v2/calculate", responses={422: {"model": Error}})
def chart_v2(payload: RequestV2, response: Response) -> ResultV2:
    response.headers["Cache-Control"] = "no-store"
    return ResultV2(**summarize(payload.birth.model_dump(), payload.asOf,
                                payload.rulesVersion, payload.timeMode, payload.timeBand))



Status = Literal["COMMON", "CONDITIONAL", "UNKNOWN", "OMITTED"]


class EvidenceFact(Model):
    id: int
    rule: Literal["PILLAR", "MAIN", "HIDDEN", "STEM_JOIN", "BRANCH_JOIN", "CLASH",
                  "TRANSIT", "BOUNDARY", "UNAVAILABLE"]
    source: str
    value: str
    tenGod: str | None
    status: Status


class Segment(Model):
    start: AwareDatetime
    end: AwareDatetime
    factIds: list[int]


class Month(Model):
    month: int
    segments: list[Segment]


class Route(Model):
    monthPillar: str
    direction: Literal["FORWARD", "REVERSE"]
    starts: list[int]
    periods: list[list[int]]


class CycleAnalysis(Model):
    status: Status
    routes: list[Route]
    factIds: list[int]


class DetailsRequest(RequestV2):
    name: NameInput | None = None


class DetailedResult(ResultV2):
    nameAnalysis: NameAnalysis | None = None
    facts: list[EvidenceFact]
    months: list[Month]
    cycleAnalysis: CycleAnalysis


@app.post("/internal/v2/details", responses={422: {"model": Error}})
def details(payload: DetailsRequest, response: Response) -> DetailedResult:
    response.headers["Cache-Control"] = "no-store"
    result = summarize(payload.birth.model_dump(), payload.asOf, payload.rulesVersion,
                       payload.timeMode, payload.timeBand, detailed=True)
    if payload.name:
        result["nameAnalysis"] = analyze_name(payload.name, result["facts"])
    return DetailedResult(**result)
