from __future__ import annotations

import re
import tempfile
from pathlib import Path

import gradio as gr

from look import (HEAD, MASTHEAD, bullets_card, ranking_card, requirements_card, score_card,
                  skills_card)
from matcher import (compare_jobs, comparison_report, job_title, match_report, score_match,
                     split_jobs)
from matcher.files import read_resume_file

EXAMPLES = Path(__file__).parent / "examples"
COMPARE_EXAMPLES = ["job.txt", "job_data_analyst.txt", "job_frontend.txt"]
RESUME_TYPES = [".pdf", ".docx", ".txt"]

THEME = gr.themes.Base(radius_size=gr.themes.sizes.radius_sm).set(
    # colours are defined in look.py, with light and dark versions
    body_background_fill="var(--desk)", body_background_fill_dark="var(--desk)",
    body_text_color="var(--ink)", body_text_color_dark="var(--ink)",
    body_text_color_subdued="var(--pencil)", body_text_color_subdued_dark="var(--pencil)",
    background_fill_primary="var(--paper)", background_fill_primary_dark="var(--paper)",
    background_fill_secondary="var(--paper)", background_fill_secondary_dark="var(--paper)",
    border_color_primary="var(--rule)", border_color_primary_dark="var(--rule)",
    color_accent="var(--blue)",
    block_background_fill="var(--paper)", block_background_fill_dark="var(--paper)",
    block_border_color="var(--rule)", block_border_color_dark="var(--rule)",
    block_label_background_fill="var(--paper)", block_label_background_fill_dark="var(--paper)",
    block_label_text_color="var(--ink)", block_label_text_color_dark="var(--ink)",
    block_title_text_color="var(--ink)", block_title_text_color_dark="var(--ink)",
    input_background_fill="var(--paper)", input_background_fill_dark="var(--paper)",
    input_border_color="var(--rule)", input_border_color_dark="var(--rule)",
    input_border_color_focus="var(--blue)", input_border_color_focus_dark="var(--blue)",
    input_placeholder_color="var(--pencil)", input_placeholder_color_dark="var(--pencil)",
    button_primary_background_fill="var(--ink)", button_primary_background_fill_dark="var(--ink)",
    button_primary_background_fill_hover="var(--blue)", button_primary_background_fill_hover_dark="var(--blue)",
    button_primary_text_color="var(--paper)", button_primary_text_color_dark="var(--paper)",
    button_secondary_background_fill="var(--paper)", button_secondary_background_fill_dark="var(--paper)",
    button_secondary_background_fill_hover="var(--rule)", button_secondary_background_fill_hover_dark="var(--rule)",
    button_secondary_text_color="var(--ink)", button_secondary_text_color_dark="var(--ink)",
    button_secondary_border_color="var(--pencil)", button_secondary_border_color_dark="var(--pencil)",
    button_border_width="1px", button_border_width_dark="1px",
)


def save_report(markdown: str, name: str) -> str:
    # gradio serves files from the system temp dir, one folder per report so names don't clash
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50] or "report"
    path = Path(tempfile.mkdtemp(prefix="resume-match-")) / f"{slug}.md"
    path.write_text(markdown, encoding="utf-8")
    return str(path)


def get_resume(resume_text, resume_file):
    if resume_file is not None:
        resume_text = read_resume_file(resume_file if isinstance(resume_file, str) else resume_file.name)
    if not (resume_text or "").strip():
        raise gr.Error("Paste your resume or upload a PDF, Word or text file")
    return resume_text


def run(resume_text, resume_file, job_text):
    try:
        resume_text = get_resume(resume_text, resume_file)
        if not (job_text or "").strip():
            raise gr.Error("Paste a job description")
        r = score_match(resume_text, job_text)
    except ValueError as e:
        raise gr.Error(str(e))

    title = job_title(job_text)
    report = save_report(match_report(r, title), f"resume-match-{title}")
    return (score_card(r), skills_card(r), requirements_card(r), bullets_card(r),
            gr.update(value=report, visible=True), gr.update(visible=True), gr.update(visible=False))


def run_compare(resume_text, resume_file, jobs_text):
    try:
        resume_text = get_resume(resume_text, resume_file)
        ranked = compare_jobs(resume_text, split_jobs(jobs_text))
    except ValueError as e:
        raise gr.Error(str(e))

    report = save_report(comparison_report(ranked), "resume-job-comparison")
    return (ranking_card(ranked), gr.update(value=report, visible=True),
            gr.update(visible=True), gr.update(visible=False))


def load_example():
    resume = (EXAMPLES / "resume.txt").read_text(encoding="utf-8")
    job = (EXAMPLES / "job.txt").read_text(encoding="utf-8")
    return resume, None, job


def load_compare_example():
    resume = (EXAMPLES / "resume.txt").read_text(encoding="utf-8")
    jobs = "\n\n---\n\n".join((EXAMPLES / f).read_text(encoding="utf-8").strip() for f in COMPARE_EXAMPLES)
    return resume, None, jobs


with gr.Blocks(title="Resume Match Scorer") as demo:
    gr.HTML(MASTHEAD)
    with gr.Row(equal_height=True):
        with gr.Column():
            resume = gr.Textbox(label="Resume", lines=14, placeholder="Paste your resume here",
                                elem_classes="typed")
            resume_file = gr.File(label="or upload a PDF / Word (.docx) / txt", file_types=RESUME_TYPES, height=140)
        with gr.Column():
            with gr.Tabs():
                with gr.Tab("One job"):
                    job = gr.Textbox(label="Job description", lines=16, placeholder="Paste the job post here",
                                     elem_classes="typed")
                    with gr.Row():
                        example_btn = gr.Button("Try an example")
                        run_btn = gr.Button("Check match", variant="primary")
                with gr.Tab("Compare jobs"):
                    jobs = gr.Textbox(
                        label="Job descriptions (2 to 10)", lines=16,
                        placeholder="Paste several job posts, with a line containing just --- between them.\n"
                                    "The first line of each post is used as its title.",
                        elem_classes="typed",
                    )
                    with gr.Row():
                        compare_example_btn = gr.Button("Try an example")
                        compare_btn = gr.Button("Compare jobs", variant="primary")

    with gr.Column(visible=False) as results:
        score_html = gr.HTML()
        with gr.Row():
            with gr.Column():
                skills_html = gr.HTML()
                bullets = gr.HTML()
            with gr.Column():
                reqs_html = gr.HTML()
        report_btn = gr.DownloadButton("Download report (.md)", visible=False)

    with gr.Column(visible=False) as compare_results:
        ranking_html = gr.HTML()
        compare_report_btn = gr.DownloadButton("Download full comparison (.md)", visible=False)

    example_btn.click(load_example, outputs=[resume, resume_file, job])
    run_btn.click(run, inputs=[resume, resume_file, job],
                  outputs=[score_html, skills_html, reqs_html, bullets, report_btn, results, compare_results])
    compare_example_btn.click(load_compare_example, outputs=[resume, resume_file, jobs])
    compare_btn.click(run_compare, inputs=[resume, resume_file, jobs],
                      outputs=[ranking_html, compare_report_btn, compare_results, results])


if __name__ == "__main__":
    demo.launch(theme=THEME, head=HEAD)
