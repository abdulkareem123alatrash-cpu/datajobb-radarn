"""Tests for skill extraction: real phrases from Swedish job ads."""

import pytest

from extract_skills import compile_patterns, find_skills

PATTERNS = compile_patterns()


def skills_in(text: str) -> set[str]:
    return {skill for skill, _category in find_skills(text, PATTERNS)}


@pytest.mark.parametrize("text, expected", [
    ("Vi söker en Pythonutvecklare", "Python"),            # Swedish compound word
    ("Erfarenhet av Azuremiljö är meriterande", "Azure"),
    ("Goda SQL-kunskaper", "SQL"),
    ("Du kan T-SQL", "SQL"),
    ("Vi använder PowerBI och Power BI", "Power BI"),
    ("Kunskap i C# och .NET", "C#"),
    ("Erfarenhet av maskininlärning", "Machine learning"),
    ("Du har jobbat med dbt och Snowflake", "dbt"),
])
def test_finds_skill(text, expected):
    assert expected in skills_in(text)


@pytest.mark.parametrize("text, not_expected", [
    ("Erfarenhet av JavaScript", "Java"),        # JavaScript is not Java
    ("En skalbar och scalable plattform", "Scala"),
    ("Excellent kommunikationsförmåga", "Excel"),
    ("Läs mer på www.foretag.net", "C#"),         # a web address is not .NET
    ("Hon said that it works", "SAS"),           # case-sensitive: "said" is not SAS
    ("Vi är ett fair och snällt bolag", "AI"),    # "ai" inside words is not AI
])
def test_avoids_false_matches(text, not_expected):
    assert not_expected not in skills_in(text)


def test_empty_text_has_no_skills():
    assert skills_in("") == set()
