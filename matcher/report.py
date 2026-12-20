from __future__ import annotations

from datetime import date

from .scorer import MatchResult
from .skills import Skill
from .suggestions import suggest_bullets


def _pct(x: float | None) -> str:
    return "-" if x is None else f"{round(x * 100)}%"


def _skills(skills: list[Skill]) -> str:
    return ", ".join(s.name for s in skills) or "None"


def _cell(text: str) -> str:
    # keep markdown tables intact
    return text.replace("|", "\\|").replace("\n", " ")


def _result_body(r: MatchResult, heading: str = "##") -> list[str]:
    lines = [
        f"**Score: {r.score}/100 ({r.verdict})**  ",
        f"Skills: {_pct(r.skill_score)} · Requirements covered: {_pct(r.semantic_score)}",
        "",
    ]
    lines += [f"> {w}" for w in r.warnings]
    if r.warnings:
        lines.append("")

    lines += [
        f"{heading} Skills",
        "",
        f"- **You have:** {_skills(r.matched_skills)}",
        f"- **Missing (required):** {_skills(r.missing_required)}",
        f"- **Missing (nice to have):** {_skills(r.missing_preferred)}",
        f"- **Other skills on your resume:** {_skills(r.extra_skills)}",
        "",
        f"{heading} Requirements not really covered",
        "",
    ]
    lines += [f"- {m.requirement}{' *(nice to have)*' if m.preferred else ''}" for m in r.gaps] or ["- None"]
    lines += ["", f"{heading} Requirements covered", ""]
    lines += [f"- {m.requirement}  \n  closest match: \"{m.best_evidence}\"" for m in r.strengths] or ["- None"]

    bullets = suggest_bullets(r.missing_required, r.missing_preferred)
    lines += ["", f"{heading} Bullet ideas for what's missing", ""]
    if bullets:
        lines.append("Fill in the brackets with your own details (and only if you've actually done it):")
        lines.append("")
        lines += [f"- {text}" for _, text in bullets]
    else:
        lines.append("Nothing missing, your resume already mentions every skill in the post.")
    lines.append("")
    return lines


def match_report(r: MatchResult, job_title: str | None = None) -> str:
    title = f"Resume match report: {job_title}" if job_title else "Resume match report"
    lines = [f"# {title}", "", f"_Generated {date.today().isoformat()}_", ""]
    lines += _result_body(r)
    return "\n".join(lines)


def comparison_report(ranked: list[tuple[str, MatchResult]]) -> str:
    lines = [
        "# Resume vs job posts",
        "",
        f"_Generated {date.today().isoformat()}, {len(ranked)} jobs, best match first_",
        "",
        "| # | Job | Score | Verdict | Skills | Requirements | Missing (required) |",
        "|---|-----|-------|---------|--------|--------------|--------------------|",
    ]
    for i, (title, r) in enumerate(ranked, 1):
        lines.append(
            f"| {i} | {_cell(title)} | {r.score} | {r.verdict} | {_pct(r.skill_score)} "
            f"| {_pct(r.semantic_score)} | {_cell(_skills(r.missing_required))} |"
        )
    lines.append("")
    for i, (title, r) in enumerate(ranked, 1):
        lines += [f"## {i}. {title}", ""]
        lines += _result_body(r, heading="###")
    return "\n".join(lines)
