import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import look
from matcher import MatchResult
from matcher.scorer import RequirementMatch
from matcher.skills import Skill


def result(**changes):
    values = dict(
        score=56, skill_score=0.64, semantic_score=0.46,
        matched_skills=[Skill("Python", "language")],
        missing_required=[Skill("AWS", "cloud")],
        missing_preferred=[Skill("RAG", "ml")],
        extra_skills=[],
        requirement_matches=[
            RequirementMatch("Knows Python", False, "Built it in Python", 0.7, 1.0),
            RequirementMatch("Knows AWS", True, "Something else", 0.3, 0.0),
        ],
    )
    return MatchResult(**{**values, **changes})


@pytest.mark.parametrize("score, color", [(75, "green"), (74, "blue"), (55, "blue"), (54, "amber"),
                                          (35, "amber"), (34, "red"), (0, "red")])
def test_pen_color_follows_verdict(score, color):
    assert look.pen(score) == f"pen-{color}"


def test_text_from_the_user_is_escaped():
    bad = "<img src=x onerror=alert(1)>"
    r = result(warnings=[bad], requirement_matches=[RequirementMatch(bad, False, bad, 0.7, 1.0)])
    html = look.score_card(r) + look.requirements_card(r) + look.ranking_card([(bad, r)])
    assert "<img" not in html and "&lt;img" in html


def test_skills_are_marked_by_kind():
    html = look.skills_card(result())
    assert 'skill have" title="Programming language">Python' in html
    assert 'skill missing" title="Cloud / DevOps">AWS' in html
    assert 'skill nice"' in html


def test_evidence_only_shown_for_covered_requirements():
    html = look.requirements_card(result())
    assert "Built it in Python" in html and "Something else" not in html


def test_bullet_blanks_are_highlighted():
    assert '<span class="blank">[service]</span>' in look.bullets_card(result())
    assert "Nothing missing" in look.bullets_card(result(missing_required=[], missing_preferred=[]))


def test_missing_skill_score_does_not_break_the_card():
    assert "<b>-</b>" in look.score_card(result(skill_score=None))


def test_ranking_marks_only_the_first_as_best_and_counts_the_rest():
    many = [Skill(f"S{i}", "web") for i in range(8)]
    html = look.ranking_card([("A", result()), ("B", result(missing_required=many))])
    assert html.count("best fit") == 1 and "and 2 more" in html
