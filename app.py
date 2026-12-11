from __future__ import annotations

from html import escape
from pathlib import Path

import gradio as gr

from matcher import MatchResult, score_match, suggest_bullets
from matcher.files import read_resume_file

EXAMPLES = Path(__file__).parent / "examples"

CSS = """
.card {border:1px solid var(--border-color-primary); border-radius:10px; padding:16px 18px; margin-bottom:12px;
       background:var(--block-background-fill);}
.score-row {display:flex; align-items:center; gap:20px; flex-wrap:wrap;}
.score {font-size:52px; font-weight:700; line-height:1;}
.verdict {font-size:19px; font-weight:600;}
.bar {height:8px; border-radius:4px; background:var(--border-color-primary); overflow:hidden; margin-top:8px;}
.bar div {height:100%;}
.sub {display:flex; gap:20px; margin-top:8px; font-size:14px; opacity:.85; flex-wrap:wrap;}
.label {font-size:14px; font-weight:600; margin:12px 0 6px;}
.label:first-child {margin-top:0;}
.chips {display:flex; flex-wrap:wrap; gap:6px;}
.chip {padding:2px 9px; border-radius:999px; font-size:13px;}
.have {background:#d9f2e3; color:#14532d;}
.missing {background:#fde2e1; color:#7f1d1d;}
.nice {background:#fdf0d5; color:#713f12;}
.other {background:#e5e7eb; color:#1f2937;}
.empty {font-size:14px; opacity:.7;}
.req {font-size:14px; margin:0 0 9px; padding-left:10px; border-left:3px solid #e0473f;}
.req.ok {border-left-color:#22a35a;}
.req .ev {font-size:13px; opacity:.75; margin-top:2px;}
.tag {font-size:11px; padding:1px 5px; border-radius:4px; margin-left:6px; background:#fdf0d5; color:#713f12;}
.warn {font-size:14px; padding:7px 10px; border-radius:6px; background:#fdf0d5; color:#713f12; margin-bottom:10px;}
"""


def score_color(score):
    if score >= 75:
        return "#22a35a"
    if score >= 55:
        return "#5b8def"
    if score >= 35:
        return "#e0a020"
    return "#e0473f"


def chips(skills, cls, empty_msg):
    if not skills:
        return f'<div class="empty">{empty_msg}</div>'
    items = "".join(f'<span class="chip {cls}" title="{escape(s.category_label)}">{escape(s.name)}</span>'
                    for s in skills)
    return f'<div class="chips">{items}</div>'


def pct(x):
    return "-" if x is None else f"{round(x * 100)}%"


def score_card(r: MatchResult):
    color = score_color(r.score)
    warnings = "".join(f'<div class="warn">{escape(w)}</div>' for w in r.warnings)
    return f"""
<div class="card">
  {warnings}
  <div class="score-row">
    <div class="score" style="color:{color}">{r.score}</div>
    <div style="flex:1; min-width:200px">
      <div class="verdict">{r.verdict}</div>
      <div class="bar"><div style="width:{r.score}%; background:{color}"></div></div>
      <div class="sub">
        <span>Skills: <b>{pct(r.skill_score)}</b></span>
        <span>Requirements covered: <b>{pct(r.semantic_score)}</b></span>
      </div>
    </div>
  </div>
</div>"""


def skills_card(r: MatchResult):
    return f"""
<div class="card">
  <div class="label">Skills you have</div>
  {chips(r.matched_skills, "have", "None of the listed skills found")}
  <div class="label">Missing (required)</div>
  {chips(r.missing_required, "missing", "None")}
  <div class="label">Missing (nice to have)</div>
  {chips(r.missing_preferred, "nice", "None")}
  <div class="label">Other skills on your resume</div>
  {chips(r.extra_skills, "other", "None")}
</div>"""


def req_line(m, show_evidence):
    tag = '<span class="tag">nice to have</span>' if m.preferred else ""
    ev = f'<div class="ev">closest match: "{escape(m.best_evidence)}"</div>' if show_evidence else ""
    cls = "req ok" if m.covered else "req"
    return f'<div class="{cls}">{escape(m.requirement)}{tag}{ev}</div>'


def requirements_card(r: MatchResult):
    gaps = "".join(req_line(m, False) for m in r.gaps) or '<div class="empty">None</div>'
    covered = "".join(req_line(m, True) for m in r.strengths) or '<div class="empty">None</div>'
    return f"""
<div class="card">
  <div class="label">Not really covered by your resume</div>
  {gaps}
  <div class="label">Covered</div>
  {covered}
</div>"""


def bullets_md(r: MatchResult):
    bullets = suggest_bullets(r.missing_required, r.missing_preferred)
    if not bullets:
        return "Nothing missing, your resume already mentions every skill in the post."
    lines = ["Fill in the brackets with your own details (and only if you've actually done it):", ""]
    lines += [f"- {text}" for _, text in bullets]
    return "\n".join(lines)


def run(resume_text, resume_file, job_text):
    try:
        if resume_file is not None:
            resume_text = read_resume_file(resume_file if isinstance(resume_file, str) else resume_file.name)
        if not (resume_text or "").strip():
            raise gr.Error("Paste your resume or upload a PDF")
        if not (job_text or "").strip():
            raise gr.Error("Paste a job description")
        r = score_match(resume_text, job_text)
    except ValueError as e:
        raise gr.Error(str(e))

    return score_card(r), skills_card(r), requirements_card(r), bullets_md(r), gr.update(visible=True)


def load_example():
    resume = (EXAMPLES / "resume.txt").read_text(encoding="utf-8")
    job = (EXAMPLES / "job.txt").read_text(encoding="utf-8")
    return resume, None, job


with gr.Blocks(title="Resume Match Scorer") as demo:
    gr.Markdown(
        "## Resume Match Scorer\n"
        "Paste your resume and a job post to see how well they match and what's missing."
    )
    with gr.Row(equal_height=True):
        with gr.Column():
            resume = gr.Textbox(label="Resume", lines=14, placeholder="Paste your resume here")
            resume_file = gr.File(label="or upload a PDF / txt", file_types=[".pdf", ".txt"], height=90)
        with gr.Column():
            job = gr.Textbox(label="Job description", lines=19, placeholder="Paste the job post here")
    with gr.Row():
        example_btn = gr.Button("Try an example")
        run_btn = gr.Button("Check match", variant="primary")

    with gr.Column(visible=False) as results:
        score_html = gr.HTML()
        with gr.Row():
            skills_html = gr.HTML()
            reqs_html = gr.HTML()
        gr.Markdown("#### Bullet ideas for what's missing")
        bullets = gr.Markdown()

    example_btn.click(load_example, outputs=[resume, resume_file, job])
    run_btn.click(run, inputs=[resume, resume_file, job],
                  outputs=[score_html, skills_html, reqs_html, bullets, results])


if __name__ == "__main__":
    demo.launch(css=CSS)
