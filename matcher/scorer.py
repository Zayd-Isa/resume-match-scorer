from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Callable, Sequence

import numpy as np

from .skills import Skill, extract_skills, with_implied
from .text import Requirement, chunk, requirements

Encoder = Callable[[Sequence[str]], np.ndarray]

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

# MiniLM cosine sims: ~0.3 and below is basically unrelated, 0.7+ is a
# clear match. picked these by trying a bunch of resume/job pairs
SIM_LOW = 0.3
SIM_HIGH = 0.7
COVERED_THRESHOLD = 0.5

SKILL_WEIGHT = 0.55
SEMANTIC_WEIGHT = 0.45
PREFERRED_WEIGHT = 0.5
MIN_RESUME_WORDS = 40


@dataclass
class RequirementMatch:
    requirement: str
    preferred: bool
    best_evidence: str | None
    similarity: float
    coverage: float  # similarity rescaled to 0-1

    @property
    def covered(self) -> bool:
        return self.coverage >= COVERED_THRESHOLD


@dataclass
class MatchResult:
    score: int
    skill_score: float | None
    semantic_score: float
    matched_skills: list[Skill]
    missing_required: list[Skill]
    missing_preferred: list[Skill]
    extra_skills: list[Skill]
    requirement_matches: list[RequirementMatch]
    warnings: list[str] = field(default_factory=list)

    @property
    def verdict(self) -> str:
        if self.score >= 75:
            return "Strong match"
        if self.score >= 55:
            return "Good match"
        if self.score >= 35:
            return "Partial match"
        return "Weak match"

    @property
    def gaps(self) -> list[RequirementMatch]:
        return sorted((m for m in self.requirement_matches if not m.covered),
                      key=lambda m: (m.preferred, m.coverage))

    @property
    def strengths(self) -> list[RequirementMatch]:
        return sorted((m for m in self.requirement_matches if m.covered),
                      key=lambda m: -m.coverage)


@lru_cache(maxsize=1)
def default_encoder() -> Encoder:
    import torch
    from transformers import AutoModel, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModel.from_pretrained(MODEL_NAME).eval()

    @torch.no_grad()
    def encode(texts: Sequence[str]) -> np.ndarray:
        batch = tokenizer(list(texts), padding=True, truncation=True, max_length=256, return_tensors="pt")
        tokens = model(**batch).last_hidden_state
        # mean pooling over real tokens (ignore padding), same as the model card
        mask = batch["attention_mask"].unsqueeze(-1).float()
        pooled = (tokens * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
        return torch.nn.functional.normalize(pooled, dim=1).numpy()

    return encode


def calibrate(similarity):
    return np.clip((np.asarray(similarity) - SIM_LOW) / (SIM_HIGH - SIM_LOW), 0.0, 1.0)


def _sort_skills(skills: set[Skill]) -> list[Skill]:
    return sorted(skills, key=lambda s: (s.category, s.name.lower()))


def _split_job_skills(job_text: str, reqs: list[Requirement]) -> tuple[set[Skill], set[Skill]]:
    if not reqs:
        return extract_skills(job_text), set()
    # a skill is only "preferred" if it never shows up in a required line
    required = extract_skills("\n".join(r.text for r in reqs if not r.preferred))
    preferred = extract_skills("\n".join(r.text for r in reqs if r.preferred)) - required
    return required, preferred


def _alternatives_met(reqs: list[Requirement], have: set[Skill]) -> set[Skill]:
    # "PyTorch or TensorFlow" -> if you have one, the other isn't really missing
    met = set()
    for r in reqs:
        if not re.search(r"\bor\b|/", r.text):
            continue
        group = extract_skills(r.text)
        if len(group) > 1 and group & have:
            met |= group - have
    return met


def _job_requirements(job_text: str) -> list[Requirement]:
    reqs = requirements(job_text)
    if reqs or any(not c.endswith(":") for c in chunk(job_text)):
        return reqs
    # nothing but headings and tiny lines like "- Python", so those lines are the requirements
    reqs = [r for r in requirements(job_text, min_words=1) if re.search(r"\w", r.text)]
    if not reqs:
        lines = (line.strip() for line in job_text.splitlines())
        reqs = [Requirement(line) for line in lines if re.search(r"\w", line) and not line.endswith(":")]
    if not reqs:
        raise ValueError("Couldn't find any requirements in that job post. Try pasting more of it.")
    return reqs


def score_match(resume_text: str, job_text: str, encoder: Encoder | None = None) -> MatchResult:
    if not resume_text.strip() or not job_text.strip():
        raise ValueError("Need both a resume and a job description.")

    encoder = encoder or default_encoder()
    warnings: list[str] = []
    if len(resume_text.split()) < MIN_RESUME_WORDS:
        warnings.append("Resume is very short, the score might be off.")

    # skills
    reqs = _job_requirements(job_text)
    # bullets like "- Python" are too short to compare by meaning, but they still name skills
    skill_reqs = (requirements(job_text, min_words=1) or reqs) if reqs else []
    required, preferred = _split_job_skills(job_text, skill_reqs)
    listed_skills = extract_skills(resume_text)
    resume_skills = with_implied(listed_skills)

    alternatives = _alternatives_met(skill_reqs, resume_skills)
    required -= alternatives
    preferred -= alternatives

    matched = (required | preferred) & resume_skills
    missing_required = required - resume_skills
    missing_preferred = preferred - resume_skills

    total = len(required) + PREFERRED_WEIGHT * len(preferred)
    if total:
        got = len(required & resume_skills) + PREFERRED_WEIGHT * len(preferred & resume_skills)
        skill_score = got / total
    else:
        skill_score = None
        warnings.append("Couldn't find any known skills in the job post, so this is based on meaning only.")

    # semantic: best matching resume chunk for each requirement
    if not reqs:
        reqs = [Requirement(c) for c in chunk(job_text)]
    resume_chunks = chunk(resume_text) or [resume_text.strip()]

    req_vecs = encoder([r.text for r in reqs])
    res_vecs = encoder(resume_chunks)
    sims = req_vecs @ res_vecs.T  # vectors are normalized so this is cosine sim
    best_idx = sims.argmax(axis=1)
    best_sim = sims[np.arange(len(reqs)), best_idx]
    coverage = calibrate(best_sim)

    weights = np.array([PREFERRED_WEIGHT if r.preferred else 1.0 for r in reqs])
    semantic_score = float((coverage * weights).sum() / weights.sum())

    req_matches = [
        RequirementMatch(r.text, r.preferred, resume_chunks[int(i)], float(s), float(c))
        for r, i, s, c in zip(reqs, best_idx, best_sim, coverage)
    ]

    if skill_score is None:
        overall = semantic_score
    else:
        overall = SKILL_WEIGHT * skill_score + SEMANTIC_WEIGHT * semantic_score

    return MatchResult(
        score=int(round(overall * 100)),
        skill_score=skill_score,
        semantic_score=semantic_score,
        matched_skills=_sort_skills(matched),
        missing_required=_sort_skills(missing_required),
        missing_preferred=_sort_skills(missing_preferred),
        extra_skills=_sort_skills(listed_skills - required - preferred - alternatives),
        requirement_matches=req_matches,
        warnings=warnings,
    )
