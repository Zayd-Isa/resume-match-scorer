# resume-match-scorer

Paste in a resume and a job description and it gives you a match score out of 100, the skills from the job post that your resume is missing, and which requirements your resume doesn't really address.

I made this because keyword-based checkers kept missing stuff. If a job asks for "able to deploy models as REST APIs" and your resume says "wrapped the model in a FastAPI service", that should count. So instead of only matching keywords, it compares sentences using embeddings.

![screenshot](docs/screenshot.jpg)

## How the score works

There are two parts.

**Skills.** Both texts get scanned for skills from a list I put together (languages, ML stuff, data tools, cloud, web frameworks etc, with aliases so sklearn = scikit-learn and so on). Skills listed under "nice to have" / "preferred" in the job post count half. If the post says "PyTorch or TensorFlow" you only need one of them, and some skills imply others (FastAPI means you've built REST APIs, PyTorch means deep learning, etc).

**Requirements.** Each requirement line from the job post gets embedded with [all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and compared against every line of the resume. The best match for each requirement is its coverage. Raw cosine similarity is rescaled so 0.3 or less counts as 0 and 0.7 or more counts as 1. I picked those by running a bunch of matching and unrelated resume/job lines through the model. Unrelated stuff mostly lands under 0.3.

Final score is `55% skills + 45% requirements`. If the job post doesn't mention any skills it knows about, it just uses the requirements part.

It also suggests resume bullets for missing skills, but they're templates with blanks for you to fill in, not text to paste in as is.

## Other features

- **Upload formats.** Resumes can be pasted, or uploaded as PDF, Word (.docx) or .txt. For .docx, text inside tables is read too, since a lot of resume templates are built out of tables.
- **Download a report.** After a check, "Download report (.md)" saves the score, skills, requirement gaps and bullet ideas as a Markdown file.
- **Compare jobs.** In the "Compare jobs" tab, paste 2 to 10 job posts with a line containing just `---` between them. Each post's first line is used as its title. You get them ranked by score with the missing required skills for each, plus a downloadable comparison with the full breakdown per job.

## Running it

```
pip install -r requirements.txt
python app.py
```

Then go to http://127.0.0.1:7860. The first run downloads the model, which is about 90MB.

Tests:

```
pip install pytest
python -m pytest
```

The tests swap the model for a simple bag-of-words encoder so they're fast and don't need a download.

## Known issues

- Skills that aren't in the list don't count towards the skills part (they can still help the requirements part).
- Scanned PDFs don't work since there's no text to pull out. Paste the text instead.
- Old Word .doc files aren't supported, only .docx.
- Weights and thresholds are hand-tuned, not learned. Would be nice to fit them on real data at some point.
