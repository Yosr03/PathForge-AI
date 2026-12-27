from app.services.skill_gap_service import calculate_skill_gap


def test_bilingual_exact_matching():
    occupation = {
        "id": "test",
        "title": "data analyst",
        "source": "ESCO v1.2.1",
        "essential_skills": ["statistics", "data mining"],
        "optional_skills": ["business intelligence"],
    }

    result = calculate_skill_gap(
        occupation,
        [
            "statistiques",
            "statistics",
            "exploration de donn\u00e9es",
            "informatique d\u00e9cisionnelle",
            "Python",
        ],
    )

    assert result.matching_method == "normalized_exact_bilingual_v2"
    assert result.essential.coverage_percent == 100
    assert len(result.essential.matched) == 2
    assert result.optional.coverage_percent == 100
    assert result.unmatched_declared_skills == ["Python"]

    assert any(
        match.declared_skill == "statistiques" for match in result.essential.matched
    )
