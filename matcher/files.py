from __future__ import annotations

from pathlib import Path


def read_resume_file(path) -> str:
    path = Path(path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        from pypdf import PdfReader

        text = "\n".join(page.extract_text() or "" for page in PdfReader(str(path)).pages)
        if not text.strip():
            raise ValueError("Couldn't read any text from that PDF (scanned?). Try pasting the text instead.")
        return text

    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="replace")

    raise ValueError(f"Can't read {ext} files, upload a PDF or .txt or paste the text.")
