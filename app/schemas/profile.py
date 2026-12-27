from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

SkillLabel = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=200,
        strict=True,
    ),
]


class SkillGapRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    occupation_uri: str = Field(
        min_length=1,
        max_length=512,
    )

    skills: list[SkillLabel] = Field(
        max_length=100,
    )


class SkillMatch(BaseModel):
    esco_skill: str
    declared_skill: str


class SkillGroup(BaseModel):
    total: int = Field(ge=0)

    matched: list[SkillMatch]

    not_declared: list[str]

    coverage_percent: float | None = Field(
        ge=0,
        le=100,
    )


class SkillGapResponse(BaseModel):
    occupation_uri: str
    occupation_title: str
    source: str

    matching_method: Literal["normalized_exact_v1", "normalized_exact_bilingual_v2"]

    declared_skills: list[str]
    unmatched_declared_skills: list[str]

    essential: SkillGroup
    optional: SkillGroup
