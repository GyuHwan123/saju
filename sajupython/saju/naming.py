"""sound-v1: written initials only. No name text in output or exceptions."""
from typing import Literal
from unicodedata import normalize

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .pillars import ELEMENTS, STEMS

INITIALS = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ"
BY_INITIAL = {letter: element for group, element in zip(
    ("ㄱㄲㅋ", "ㄴㄷㄸㄹㅌ", "ㅇㅎ", "ㅅㅆㅈㅉㅊ", "ㅁㅂㅃㅍ"), ELEMENTS, strict=True)
    for letter in group}
RELATIONS = ("SAME", "GENERATES", "CONTROLS", "CONTROLLED_BY", "GENERATED_BY")


class NameInput(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    hangul: str = Field(strict=True, repr=False, max_length=30)

    @field_validator("hangul")
    @classmethod
    def canonical(cls, value):
        value = normalize("NFC", value)
        if not 1 <= len(value) <= 10 or not all("가" <= c <= "힣" for c in value):
            raise ValueError("INVALID_NAME")
        return value


def initial(syllable):
    return INITIALS[(ord(syllable) - 0xAC00) // 588]


def relation(left, right):
    return RELATIONS[(ELEMENTS.index(right) - ELEMENTS.index(left)) % 5]


class Sound(BaseModel):
    id: str
    initial: str
    element: str


class Link(BaseModel):
    left: str
    right: str
    relation: str


class NameAnalysis(BaseModel):
    ruleVersion: Literal["sound-v1"]
    syllables: list[Sound]
    elements: dict[str, int]
    adjacent: list[Link]
    dayFactId: int
    dayElement: str
    dayLinks: list[Link]


def analyze_name(name: NameInput, facts):
    day = next(f for f in facts if f["source"] == "day" and f["rule"] == "PILLAR"
               and f["status"] == "COMMON")
    day_element = ELEMENTS[STEMS.index(day["value"][0]) // 2]
    counts = dict.fromkeys(ELEMENTS, 0)
    sounds, adjacent, links = [], [], []
    for index, char in enumerate(name.hangul, 1):
        letter = initial(char)
        element = BY_INITIAL[letter]
        sound = Sound(id=f"N{index}", initial=letter, element=element)
        counts[element] += 1
        if sounds:
            prev = sounds[-1]
            adjacent.append(Link(left=prev.id, right=sound.id, relation=relation(prev.element, element)))
        links.append(Link(left=f"S{day['id']}", right=sound.id, relation=relation(day_element, element)))
        sounds.append(sound)
    return NameAnalysis(ruleVersion="sound-v1", syllables=sounds, elements=counts,
                        adjacent=adjacent, dayFactId=day["id"], dayElement=day_element, dayLinks=links)
