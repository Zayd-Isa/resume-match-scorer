"""How results look: the resume as a marked paper.

Highlighter = you have it, red pen = missing, pencil = nice to have.
Nothing in here needs gradio, so the cards can be rendered and tested on their own.
"""
from __future__ import annotations

import re
from html import escape

from matcher import MatchResult, suggest_bullets

# goes in <head> instead of launch(css=...) so gradio doesn't rewrite the .dark selectors
HEAD = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&display=swap">
<style>
:root {
  --desk:#dce4e1; --paper:#fcfdfb; --ink:#1f2a44; --pencil:#586173; --rule:#cbd7e8;
  --red:#c02b26; --green:#19704a; --blue:#2450a8; --amber:#8f5a00;
  --marker:#ffe75c; --marker-ink:#1f2a44; --lift:0 1px 2px #1f2a4426, 0 8px 22px -12px #1f2a4459;
  --hand:'Caveat','Segoe Print','Bradley Hand',cursive;
  --typed:'IBM Plex Mono',ui-monospace,Consolas,monospace;
}
.dark {
  --desk:#141a22; --paper:#1e2631; --ink:#e7ebf2; --pencil:#a7b1c1; --rule:#37445a;
  --red:#ff8f86; --green:#74d6a5; --blue:#93b7ff; --amber:#f2bf62;
  --marker:#5f5410; --marker-ink:#fff3b0; --lift:0 1px 2px #0006, 0 10px 24px -12px #000a;
}

/* page header and inputs */
.masthead {color:var(--ink); padding:14px 0 6px;}
.masthead .name {font-size:clamp(28px,4.4vw,40px); font-weight:700; letter-spacing:-.025em; line-height:1.1; text-wrap:balance;}
.masthead .name mark {background:linear-gradient(transparent 12%,var(--marker) 12% 90%,transparent 90%);
  color:var(--marker-ink); padding:0 .14em; margin:0 -.04em;}
.masthead .what {margin-top:8px; max-width:62ch; font-size:16px; line-height:1.5; color:var(--pencil);}
.typed textarea {font-family:var(--typed) !important; font-size:13.5px !important; line-height:1.65 !important;}

/* result sheets */
.sheet {position:relative; background:var(--paper); color:var(--ink); border-radius:3px; box-shadow:var(--lift);
  padding:22px 24px; margin:4px 2px 14px; font-size:15px; line-height:1.5; overflow-wrap:anywhere;}
.sheet .part + .part {margin-top:20px; padding-top:18px; border-top:1px solid var(--rule);}
.sheet .label {font-size:15px; font-weight:600; margin-bottom:9px; color:var(--ink);}
.sheet .empty {color:var(--pencil);}
/* the * is needed: gradio sets a text colour on every element inside gr.HTML */
.sheet .pen-green, .sheet .pen-green * {color:var(--green);}
.sheet .pen-blue, .sheet .pen-blue * {color:var(--blue);}
.sheet .pen-amber, .sheet .pen-amber * {color:var(--amber);}
.sheet .pen-red, .sheet .pen-red * {color:var(--red);}

/* the grade */
.grade {display:flex; align-items:center; gap:16px 36px; flex-wrap:wrap;}
.grade .ring {position:relative; width:190px; height:128px; flex:none; display:grid; place-items:center;}
.grade .ring svg {position:absolute; inset:0; width:100%; height:100%; overflow:visible;}
.grade .ring path {fill:none; stroke:currentColor; stroke-width:3.2; stroke-linecap:round;
  stroke-dasharray:1; animation:draw .85s ease-out both;}
.grade .mark {font-family:var(--hand); font-weight:700; font-size:74px; line-height:1; transform:rotate(-4deg);}
.grade .mark small {font-size:28px; font-weight:600;}
.grade .notes {flex:1 1 260px; min-width:0;}
.grade .verdict {font-family:var(--hand); font-weight:700; font-size:38px; line-height:1.05; transform:rotate(-1deg); transform-origin:left;}
.meter {display:grid; grid-template-columns:minmax(0,11em) 1fr 3.2em; align-items:center; gap:12px; margin-top:10px; font-size:14px;}
.meter .track {height:12px; border-bottom:1px solid var(--pencil);
  background:repeating-linear-gradient(90deg,var(--rule) 0 1px,transparent 1px 10%);}
.meter .fill {height:100%; background:var(--marker);}
.meter b {text-align:right; font-variant-numeric:tabular-nums;}
@keyframes draw {from {stroke-dashoffset:1;} to {stroke-dashoffset:0;}}

/* skills: how a word is marked says what it is, not only the colour */
.skills {display:flex; flex-wrap:wrap; gap:7px 14px; font-family:var(--typed); font-size:14px;}
.skill.have {background:var(--marker); color:var(--marker-ink); padding:1px 7px; border-radius:2px 7px 3px 6px;}
.skill.missing {color:var(--red); font-weight:600; text-decoration:underline wavy 1.5px; text-underline-offset:5px;}
.skill.nice {color:var(--ink); border-bottom:2px dashed var(--pencil);}
.skill.other {color:var(--pencil);}

/* requirements, with ticks and crosses in the margin */
.req {display:grid; grid-template-columns:30px 1fr; padding:7px 0;}
.req .sign {font-family:var(--hand); font-weight:700; font-size:27px; line-height:.9;}
.req .ev {font-size:13.5px; color:var(--pencil); margin-top:2px;}
.req .opt {color:var(--pencil); font-size:13.5px; white-space:nowrap;}

/* bullet ideas and warnings */
.bullet {padding:9px 0; border-bottom:1px solid var(--rule); font-family:var(--typed); font-size:14px; line-height:1.7;}
.bullet:last-child {border-bottom:0;}
.bullet .blank {color:var(--blue); border-bottom:1px solid currentColor;}
.sheet .hint {color:var(--pencil); font-size:14px; margin:-4px 0 6px;}
.sheet .warn {color:var(--amber); font-weight:500; margin-bottom:12px;}

/* ranked jobs */
.job {display:grid; grid-template-columns:92px minmax(0,1fr); gap:4px 20px; padding:18px 0; border-top:1px solid var(--rule);}
.job:first-child {border-top:0; padding-top:2px;} .job:last-child {padding-bottom:2px;}
.job .mark {font-family:var(--hand); font-weight:700; font-size:54px; line-height:1; text-align:center;}
.job .title {font-size:18px; font-weight:600; line-height:1.3;}
.job .best {font-family:var(--hand); font-weight:700; font-size:24px; line-height:1; color:var(--green); white-space:nowrap; margin-left:8px;}
.job .facts {color:var(--pencil); font-size:14px; margin:3px 0 10px;}

@media (max-width:560px) {
  .sheet {padding:18px 16px;}
  .grade {justify-content:center;}
  .job {grid-template-columns:58px minmax(0,1fr); gap:4px 12px;} .job .mark {font-size:42px;}
  .meter {grid-template-columns:1fr auto;} .meter .track {grid-column:1/-1; grid-row:2;}
}
@media (prefers-reduced-motion:reduce) {.grade .ring path {animation:none;}}
</style>
"""

MASTHEAD = """
<div class="masthead">
  <div class="name" role="heading" aria-level="1">Resume Match <mark>Scorer</mark></div>
  <div class="what">Hand in your resume with a job post and get it back marked: what matches, what's missing,
  and what to work on. Got a few jobs in mind? Compare them and see which fits best.</div>
</div>"""


def pen(score: int) -> str:
    # same cut-offs as MatchResult.verdict
    if score >= 75:
        return "pen-green"
    if score >= 55:
        return "pen-blue"
    if score >= 35:
        return "pen-amber"
    return "pen-red"


def pct(x: float | None) -> str:
    return "-" if x is None else f"{round(x * 100)}%"


def skill_list(skills, cls: str, empty_msg: str) -> str:
    if not skills:
        return f'<div class="empty">{escape(empty_msg)}</div>'
    items = "".join(f'<span class="skill {cls}" title="{escape(s.category_label)}">{escape(s.name)}</span>'
                    for s in skills)
    return f'<div class="skills">{items}</div>'


def _part(label: str, body: str) -> str:
    return f'<div class="part"><div class="label">{escape(label)}</div>{body}</div>'


def _meter(label: str, value: float | None) -> str:
    width = round((value or 0) * 100)
    return (f'<div class="meter"><span>{escape(label)}</span>'
            f'<div class="track"><div class="fill" style="width:{width}%"></div></div><b>{pct(value)}</b></div>')


def score_card(r: MatchResult) -> str:
    warnings = "".join(f'<div class="warn">{escape(w)}</div>' for w in r.warnings)
    return f"""
<div class="sheet">
  {warnings}
  <div class="grade">
    <div class="ring {pen(r.score)}">
      <svg viewBox="0 0 190 128" aria-hidden="true"><path pathLength="1"
        d="M128 13C84 2 22 17 11 58c-10 38 38 60 88 57 48-3 84-27 80-60C175 22 118 6 66 17"/></svg>
      <div class="mark">{r.score}<small>/100</small></div>
    </div>
    <div class="notes">
      <div class="verdict {pen(r.score)}">{escape(r.verdict)}</div>
      {_meter("Skills", r.skill_score)}
      {_meter("Requirements", r.semantic_score)}
    </div>
  </div>
</div>"""


def skills_card(r: MatchResult) -> str:
    return ('<div class="sheet">'
            + _part("Skills you have", skill_list(r.matched_skills, "have", "None of the listed skills found"))
            + _part("Missing, required", skill_list(r.missing_required, "missing", "None"))
            + _part("Missing, nice to have", skill_list(r.missing_preferred, "nice", "None"))
            + _part("Also on your resume", skill_list(r.extra_skills, "other", "None"))
            + "</div>")


def _req_line(m) -> str:
    sign, color = ("✓", "pen-green") if m.covered else ("✗", "pen-red")
    opt = ' <span class="opt">(nice to have)</span>' if m.preferred else ""
    ev = (f'<div class="ev">Closest match: "{escape(m.best_evidence)}"</div>'
          if m.covered and m.best_evidence else "")
    return (f'<div class="req"><span class="sign {color}" aria-hidden="true">{sign}</span>'
            f'<div>{escape(m.requirement)}{opt}{ev}</div></div>')


def requirements_card(r: MatchResult) -> str:
    none = '<div class="empty">None</div>'
    return ('<div class="sheet">'
            + _part("Not really covered by your resume", "".join(map(_req_line, r.gaps)) or none)
            + _part("Covered", "".join(map(_req_line, r.strengths)) or none)
            + "</div>")


def bullets_card(r: MatchResult) -> str:
    bullets = suggest_bullets(r.missing_required, r.missing_preferred)
    if not bullets:
        body = '<div class="empty">Nothing missing, your resume already mentions every skill in the post.</div>'
    else:
        lines = (re.sub(r"\[(.+?)\]", r'<span class="blank">[\1]</span>', escape(text)) for _, text in bullets)
        body = ('<div class="hint">Fill in the blanks with your own details, and only if you\'ve actually done it.</div>'
                + "".join(f'<div class="bullet">{line}</div>' for line in lines))
    return f'<div class="sheet">{_part("Bullet ideas for what is missing", body)}</div>'


def ranking_card(ranked: list[tuple[str, MatchResult]]) -> str:
    rows = []
    for i, (title, r) in enumerate(ranked):
        best = '<span class="best">best fit</span>' if i == 0 else ""
        more = len(r.missing_required) - 6
        missing = skill_list(r.missing_required[:6], "missing", "Nothing required is missing")
        if more > 0:
            missing += f'<div class="facts">and {more} more in the full comparison</div>'
        rows.append(f"""
  <div class="job" role="listitem">
    <div class="mark {pen(r.score)}">{r.score}</div>
    <div>
      <div class="title">{escape(title)}{best}</div>
      <div class="facts">{escape(r.verdict)}. Skills {pct(r.skill_score)}, requirements {pct(r.semantic_score)}. Missing, required:</div>
      {missing}
    </div>
  </div>""")
    return f'<div class="sheet"><div role="list">{"".join(rows)}</div></div>'
