import hashlib
from pathlib import Path

import numpy as np
import pytest

from matcher import compare_jobs, comparison_report, job_title, match_report, score_match, split_jobs
from matcher.files import read_resume_file
from matcher.skills import CATEGORY_LABELS, IMPLIES, TAXONOMY, all_skills, extract_skills, with_implied
from matcher.suggestions import TEMPLATES

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def encoder(texts):
    # same hashed bag-of-words trick as test_scorer, no model download
    dim = 256
    out = np.zeros((len(texts), dim))
    for i, text in enumerate(texts):
        for word in text.lower().split():
            word = word.strip(".,;:()!?")
            if len(word) > 2:
                out[i, int(hashlib.md5(word.encode()).hexdigest(), 16) % dim] += 1
    norms = np.linalg.norm(out, axis=1, keepdims=True)
    return out / np.where(norms == 0, 1, norms)


def names(text):
    return {s.name for s in extract_skills(text)}


# --- skills list ---

@pytest.mark.parametrize(
    "text, expected",
    [
        ("Built a mobile app with Flutter and Dart", {"Flutter", "Dart"}),
        ("Shipped React Native and SwiftUI apps", {"React Native", "iOS"}),
        ("Pipelines on Databricks with Polars", {"Databricks", "Polars"}),
        ("Deployed with Helm charts, monitored with Prometheus and Grafana", {"Helm", "Monitoring"}),
        ("Tracked experiments in W&B and wandb", {"Weights & Biases"}),
        ("Built agentic workflows on the Claude API", {"AI Agents", "Anthropic API"}),
        ("Strong data visualisation and data modelling", {"Data Visualization", "Data Modeling"}),
        ("Containerised the service", {"Docker"}),
        ("Detail-oriented with good prioritisation", {"Attention to Detail", "Time Management"}),
        ("Built WCAG compliant UIs from Figma", {"Accessibility", "Figma"}),
        ("Search with Elasticsearch and Neo4j", {"Elasticsearch", "Neo4j"}),
    ],
)
def test_new_skills_found(text, expected):
    assert expected <= names(text)


@pytest.mark.parametrize(
    "text, unexpected",
    [
        ("You'll be at the helm of our data team", "Helm"),
        ("We did customer profiling for marketing", "Performance Optimization"),
        ("Bee hive monitoring startup", "Hadoop"),
        ("Guard rails for production", "Ruby on Rails"),
    ],
)
def test_new_skills_avoid_false_matches(text, unexpected):
    assert unexpected not in names(text)


def test_new_implications():
    implied = {s.name for s in with_implied(extract_skills("Next.js, Helm charts, Laravel"))}
    assert {"React", "Kubernetes", "Docker", "PHP"} <= implied


def test_taxonomy_is_consistent():
    skill_names = [s.name for s in all_skills()]
    assert len(skill_names) == len(set(skill_names)), "duplicate skill names"
    assert set(TAXONOMY) <= set(CATEGORY_LABELS)
    assert set(TAXONOMY) <= set(TEMPLATES)
    for src, targets in IMPLIES.items():
        assert src in skill_names and set(targets) <= set(skill_names)


# --- .docx ---

def test_reads_docx_paragraphs_and_tables(tmp_path):
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    doc.add_paragraph("Jane Doe, ML engineer")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Skills"
    table.cell(0, 1).text = "Python, PyTorch, Docker"
    path = tmp_path / "cv.docx"
    doc.save(path)

    text = read_resume_file(path)
    assert "Jane Doe" in text and "PyTorch" in text
    assert {"Python", "PyTorch", "Docker"} <= names(text)


def test_merged_docx_cells_are_not_repeated(tmp_path):
    docx = pytest.importorskip("docx")
    doc = docx.Document()
    table = doc.add_table(rows=1, cols=3)
    merged = table.cell(0, 0).merge(table.cell(0, 2))
    merged.text = "Kubernetes"
    path = tmp_path / "cv.docx"
    doc.save(path)
    assert read_resume_file(path).count("Kubernetes") == 1


def test_empty_or_bad_docx_gives_friendly_error(tmp_path):
    docx = pytest.importorskip("docx")
    empty = tmp_path / "empty.docx"
    docx.Document().save(empty)
    with pytest.raises(ValueError, match="any text"):
        read_resume_file(empty)

    broken = tmp_path / "broken.docx"
    broken.write_bytes(b"not a zip file")
    with pytest.raises(ValueError, match="Couldn't open"):
        read_resume_file(broken)


def test_old_doc_format_is_explained(tmp_path):
    path = tmp_path / "cv.doc"
    path.write_bytes(b"x")
    with pytest.raises(ValueError, match=".docx"):
        read_resume_file(path)


# --- comparing jobs ---

def test_split_jobs_on_dash_lines():
    text = "Job A\n- Python\n---\nJob B\n- SQL\n\n  -----  \nJob C\n- React\n---\n"
    assert [j.splitlines()[0] for j in split_jobs(text)] == ["Job A", "Job B", "Job C"]


def test_job_title_uses_first_line():
    assert job_title("\n\n## Data Analyst\nRequirements:") == "Data Analyst"
    assert job_title("   ", fallback="Job 3") == "Job 3"
    assert len(job_title("x" * 200)) <= 70


def test_compare_ranks_best_match_first():
    resume = (EXAMPLES / "resume.txt").read_text(encoding="utf-8")
    jobs = [(EXAMPLES / f).read_text(encoding="utf-8") for f in ("job_frontend.txt", "job.txt")]
    ranked = compare_jobs(resume, jobs, encoder=encoder)
    assert [t for t, _ in ranked] == ["Junior Machine Learning Engineer", "Junior Frontend Developer"]
    assert ranked[0][1].score >= ranked[1][1].score


def test_compare_needs_two_to_ten_jobs():
    with pytest.raises(ValueError, match="at least two"):
        compare_jobs("resume", ["one job"], encoder=encoder)
    with pytest.raises(ValueError, match="limit"):
        compare_jobs("resume", ["job"] * 11, encoder=encoder)


def test_duplicate_titles_get_numbered():
    job = "Backend Developer\nRequirements:\n- Python and SQL experience."
    ranked = compare_jobs("Python and SQL developer " * 10, [job, job], encoder=encoder)
    assert sorted(t for t, _ in ranked) == ["Backend Developer", "Backend Developer (2)"]


# --- reports ---

def test_match_report_has_all_sections():
    resume = (EXAMPLES / "resume.txt").read_text(encoding="utf-8")
    job = (EXAMPLES / "job.txt").read_text(encoding="utf-8")
    r = score_match(resume, job, encoder=encoder)
    md = match_report(r, "Junior ML Engineer")
    assert md.startswith("# Resume match report: Junior ML Engineer")
    assert f"Score: {r.score}/100" in md
    for section in ("## Skills", "## Requirements not really covered", "## Requirements covered",
                    "## Bullet ideas for what's missing"):
        assert section in md
    for skill in r.missing_required:
        assert skill.name in md


def test_comparison_report_has_table_row_per_job():
    resume = (EXAMPLES / "resume.txt").read_text(encoding="utf-8")
    jobs = [(EXAMPLES / f).read_text(encoding="utf-8")
            for f in ("job.txt", "job_data_analyst.txt", "job_frontend.txt")]
    ranked = compare_jobs(resume, jobs, encoder=encoder)
    md = comparison_report(ranked)
    table_rows = [line for line in md.splitlines() if line.startswith("| ") and line[2].isdigit()]
    assert len(table_rows) == 3
    assert md.count("\n## ") == 3
