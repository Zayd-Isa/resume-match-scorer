import hashlib
from pathlib import Path

import numpy as np
import pytest

from matcher import score_match, suggest_bullets
from matcher.text import requirements

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def bag_of_words_encoder(texts):
    # cheap fake encoder (hashed bag of words) so tests dont need the real model
    dim = 256
    out = np.zeros((len(texts), dim))
    for i, text in enumerate(texts):
        for word in text.lower().split():
            word = word.strip(".,;:()!?")
            if len(word) > 2:
                out[i, int(hashlib.md5(word.encode()).hexdigest(), 16) % dim] += 1
    norms = np.linalg.norm(out, axis=1, keepdims=True)
    return out / np.where(norms == 0, 1, norms)


JOB = """Requirements:
- Experience building machine learning models in Python.
- Hands-on experience with PyTorch.
- Deploy models with Docker.

Nice to have:
- Experience with Kubernetes clusters.
"""


def test_requirements_marks_preferred_section():
    reqs = requirements(JOB)
    assert [r.preferred for r in reqs] == [False, False, False, True]


def test_inline_plus_marks_preferred():
    reqs = requirements("- Kubernetes experience is a plus.\n- Strong Python skills required.")
    assert reqs[0].preferred and not reqs[1].preferred


def test_skill_split_and_missing():
    resume = "Built machine learning models in Python and PyTorch, deployed with Docker. " * 5
    result = score_match(resume, JOB, encoder=bag_of_words_encoder)
    matched = {s.name for s in result.matched_skills}
    assert {"Python", "PyTorch", "Docker", "Machine Learning"} <= matched
    assert result.missing_required == []
    assert [s.name for s in result.missing_preferred] == ["Kubernetes"]


def test_better_resume_scores_higher():
    good = "Built machine learning models in Python with PyTorch and deployed them with Docker on Kubernetes clusters. " * 3
    weak = "Managed a retail store, handled scheduling, inventory and customer service for a busy team. " * 3
    good_score = score_match(good, JOB, encoder=bag_of_words_encoder).score
    weak_score = score_match(weak, JOB, encoder=bag_of_words_encoder).score
    assert good_score > weak_score
    assert 0 <= weak_score < 35
    assert 75 <= good_score <= 100


def test_example_files_produce_reasonable_result():
    resume = (EXAMPLES / "resume.txt").read_text(encoding="utf-8")
    job = (EXAMPLES / "job.txt").read_text(encoding="utf-8")
    result = score_match(resume, job, encoder=bag_of_words_encoder)
    missing = {s.name for s in result.missing_required}
    assert "AWS" in missing
    assert "Python" in {s.name for s in result.matched_skills}
    assert {"LLMs", "RAG", "MLflow", "Kubernetes"} <= {s.name for s in result.missing_preferred}


def test_short_resume_warns():
    result = score_match("Python developer", JOB, encoder=bag_of_words_encoder)
    assert any("short" in w for w in result.warnings)


def test_job_without_known_skills_uses_meaning_only():
    result = score_match("I organise community events and write newsletters. " * 10,
                         "We want someone who organises community events and writes newsletters.",
                         encoder=bag_of_words_encoder)
    assert result.skill_score is None
    assert result.score > 50


def test_empty_input_rejected():
    with pytest.raises(ValueError):
        score_match("", JOB, encoder=bag_of_words_encoder)


def test_suggestions_prioritise_required_and_cap():
    result = score_match("Retail manager. " * 50, JOB, encoder=bag_of_words_encoder)
    bullets = suggest_bullets(result.missing_required, result.missing_preferred)
    assert bullets and bullets[-1][0].name == "Kubernetes"
    assert all("[" in text for _, text in bullets)


def test_headings_and_about_section_are_not_requirements():
    job = "Junior ML Engineer\n\nAbout us\nWe are a fast growing AWS shop in the city.\n\nRequirements:\n- Python and SQL\n"
    reqs = requirements(job)
    assert [r.text for r in reqs] == ["Python and SQL"]
    result = score_match("Python and SQL developer. " * 20, job, encoder=bag_of_words_encoder)
    assert "AWS" not in {s.name for s in result.missing_required}


def test_either_or_skills():
    job = "Requirements:\n- Hands-on experience with PyTorch or TensorFlow.\n"
    result = score_match("Trained models in PyTorch. " * 20, job, encoder=bag_of_words_encoder)
    assert result.missing_required == []


def test_framework_implies_rest_apis():
    job = "Requirements:\n- Experience building REST APIs.\n"
    result = score_match("Built a FastAPI backend for an app. " * 20, job, encoder=bag_of_words_encoder)
    assert result.missing_required == []
    assert "REST APIs" not in {s.name for s in result.extra_skills}

@pytest.mark.parametrize("job, expected", [
    ("Requirements:\n- Python", [("Python", False)]),
    ("Python\nSQL", [("Python", False), ("SQL", False)]),
    ("Requirements:\n- Python\n\nNice to have:\n- AWS", [("Python", False), ("AWS", True)]),
])
def test_job_post_with_only_tiny_lines_is_scored(job, expected):
    r = score_match("Built APIs in Python and SQL for a data team", job, bag_of_words_encoder)
    assert [(m.requirement, m.preferred) for m in r.requirement_matches] == expected
    assert "Python" in {s.name for s in r.matched_skills}
    assert 0 < r.score <= 100


@pytest.mark.parametrize("job", ["---", "Requirements:", "..."])
def test_job_post_with_nothing_to_compare_is_explained(job):
    with pytest.raises(ValueError, match="requirements in that job post"):
        score_match("Built APIs in Python", job, bag_of_words_encoder)

def test_short_skill_bullets_count_as_skills_only():
    job = """Requirements:
- Experience building machine learning models.
- Python
- PyTorch/TensorFlow

Nice to have:
- AWS

Benefits:
- Excel training
"""
    r = score_match("Built machine learning models in Python and PyTorch", job, bag_of_words_encoder)
    assert {"Python", "PyTorch"} <= {s.name for s in r.matched_skills}
    assert r.missing_required == []  # TensorFlow is covered by PyTorch
    assert [s.name for s in r.missing_preferred] == ["AWS"]
    assert len(r.requirement_matches) == 1
