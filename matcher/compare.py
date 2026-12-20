from __future__ import annotations

import re

from .scorer import Encoder, MatchResult, score_match

# a line with just --- (or more dashes) separates job posts
_SEPARATOR = re.compile(r"^\s*-{3,}\s*$", re.MULTILINE)
MAX_JOBS = 10
MAX_TITLE_CHARS = 70


def split_jobs(text: str) -> list[str]:
    return [part.strip() for part in _SEPARATOR.split(text or "") if part.strip()]


def job_title(job_text: str, fallback: str = "Job") -> str:
    for line in job_text.splitlines():
        line = line.strip().strip("#*").strip()
        if line:
            return line if len(line) <= MAX_TITLE_CHARS else line[: MAX_TITLE_CHARS - 1].rstrip() + "…"
    return fallback


def compare_jobs(resume_text: str, jobs: list[str], encoder: Encoder | None = None) -> list[tuple[str, MatchResult]]:
    """Score one resume against several job posts, best match first."""
    if len(jobs) < 2:
        raise ValueError("Add at least two job posts, separated by a line with just ---")
    if len(jobs) > MAX_JOBS:
        raise ValueError(f"That's {len(jobs)} job posts, the limit is {MAX_JOBS} at a time.")

    titles: list[str] = []
    for i, job in enumerate(jobs, 1):
        title = job_title(job, fallback=f"Job {i}")
        # two posts with the same first line would be impossible to tell apart
        if title in titles:
            title = f"{title} ({i})"
        titles.append(title)

    results = [(t, score_match(resume_text, job, encoder)) for t, job in zip(titles, jobs)]
    # stable sort keeps the pasted order for ties
    return sorted(results, key=lambda tr: -tr[1].score)
