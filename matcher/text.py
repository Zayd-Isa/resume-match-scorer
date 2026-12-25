from __future__ import annotations

import re
from dataclasses import dataclass

_BULLET = re.compile(r"^\s*(?:[-*•●▪◦‣–—]|\d+[.)]|[a-z][.)])\s+", re.IGNORECASE)
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")

_PREFERRED_HEADING = re.compile(
    r"\b(nice[\s-]to[\s-]have|preferred|bonus|plus|desirable|good to have|would be great|extra credit)\b",
    re.IGNORECASE,
)
_REQUIRED_HEADING = re.compile(
    r"\b(requirements?|required|qualifications?|must[\s-]haves?|what you('ll)? (need|bring)|"
    r"you (have|bring|are)|skills|experience|responsibilities|what you('ll)? do|about you|the role)\b",
    re.IGNORECASE,
)
# sections that aren't requirements at all (company blurb, perks etc)
_SKIP_HEADING = re.compile(
    r"\b(about (us|the company|the team|the role|company)|who we are|our mission|benefits|perks|"
    r"what we offer|why join|compensation|salary|how to apply|equal opportunity)\b",
    re.IGNORECASE,
)

MIN_CHUNK_WORDS = 3
MAX_CHUNK_WORDS = 60


@dataclass(frozen=True)
class Requirement:
    text: str
    preferred: bool = False


def clean(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\t", " ")
    text = re.sub(r"[  ]+", " ", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _strip_bullet(line: str) -> str:
    return _BULLET.sub("", line).strip()


def _is_heading(raw: str) -> bool:
    # bullet points are never headings, even short ones like "- Python and SQL"
    if _BULLET.match(raw):
        return False
    line = raw.strip()
    if not line:
        return False
    return line.endswith(":") or (len(line.split()) <= 6 and line[-1] not in ".!?")


def chunk(text: str) -> list[str]:
    # split into lines/sentences, skip tiny fragments like "SKILLS"
    chunks: list[str] = []
    for raw in clean(text).split("\n"):
        line = _strip_bullet(raw)
        if not line:
            continue
        for sentence in _SENTENCE_SPLIT.split(line):
            words = sentence.split()
            if len(words) < MIN_CHUNK_WORDS:
                continue
            # long sentences get split up, otherwise the embedding gets too vague
            for start in range(0, len(words), MAX_CHUNK_WORDS):
                piece = " ".join(words[start:start + MAX_CHUNK_WORDS])
                if len(piece.split()) >= MIN_CHUNK_WORDS:
                    chunks.append(piece)
    return chunks


def requirements(job_text: str, min_words: int = MIN_CHUNK_WORDS) -> list[Requirement]:
    # anything under a "nice to have" / "preferred" heading, or a line ending
    # in "is a plus", counts as preferred
    reqs: list[Requirement] = []
    section = "required"  # required / preferred / skip
    for raw in clean(job_text).split("\n"):
        if _is_heading(raw):
            if _PREFERRED_HEADING.search(raw):
                section = "preferred"
            elif _SKIP_HEADING.search(raw):
                section = "skip"
            elif _REQUIRED_HEADING.search(raw):
                section = "required"
            continue  # headings and titles aren't requirements themselves
        line = _strip_bullet(raw)
        if not line or section == "skip":
            continue
        for sentence in _SENTENCE_SPLIT.split(line):
            if len(sentence.split()) < min_words:
                continue
            self_preferred = bool(re.search(r"\b(is a plus|a plus|nice to have|preferred|bonus)\b", sentence, re.IGNORECASE))
            reqs.append(Requirement(sentence.strip(), section == "preferred" or self_preferred))
    return reqs
