import re
import unicodedata

from app.schemas.profile import (
    SkillGapResponse,
    SkillGroup,
    SkillMatch,
)


SPELLING_VARIANTS = {
    "visualization": "visualisation",
    "modeling": "modelling",
}


def normalize_skill(skill: str) -> str:
    """Normalize labels without inferring additional skills."""

    value = unicodedata.normalize("NFKC", skill)
    value = " ".join(value.casefold().split())

    return re.sub(
        r"\b(visualization|modeling)\b",
        lambda match: SPELLING_VARIANTS[match.group(0)],
        value,
    )


def unique_skills(skills: list[str]) -> dict[str, str]:
    result = {}

    for skill in skills:

        normalized = normalize_skill(skill)

        if normalized and normalized not in result:
            result[normalized] = skill

    return result


def build_skill_group(
    required: dict[str, str],
    declared: dict[str, str],
) -> SkillGroup:

    matched = []
    not_declared = []

    for key, label in required.items():

        if key in declared:
            matched.append(
                SkillMatch(
                    esco_skill=label,
                    declared_skill=declared[key],
                )
            )
        else:
            not_declared.append(label)

    total = len(required)

    coverage = (
        round(len(matched) / total * 100, 2)
        if total
        else None
    )

    return SkillGroup(
        total=total,
        matched=matched,
        not_declared=not_declared,
        coverage_percent=coverage,
    )


def calculate_skill_gap(
    occupation: dict,
    declared_skills: list[str],
) -> SkillGapResponse:

    declared = unique_skills(declared_skills)

    essential = unique_skills(
        occupation["essential_skills"]
    )

    all_optional = unique_skills(
        occupation["optional_skills"]
    )

    optional = {
        key: label
        for key, label in all_optional.items()
        if key not in essential
    }

    known_keys = set(essential) | set(optional)

    unmatched = [
        label
        for key, label in declared.items()
        if key not in known_keys
    ]

    return SkillGapResponse(
        occupation_uri=occupation["id"],
        occupation_title=occupation["title"],
        source=occupation["source"],
        matching_method="normalized_exact_v1",
        declared_skills=list(declared.values()),
        unmatched_declared_skills=unmatched,
        essential=build_skill_group(
            essential,
            declared,
        ),
        optional=build_skill_group(
            optional,
            declared,
        ),
    )
