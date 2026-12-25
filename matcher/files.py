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

    if ext == ".docx":
        return _read_docx(path)

    if ext in (".txt", ".md"):
        return path.read_text(encoding="utf-8", errors="replace")

    if ext == ".doc":
        raise ValueError("Old .doc files aren't supported. Save it as .docx or PDF, or paste the text.")
    raise ValueError(f"Can't read {ext} files, upload a PDF, .docx or .txt or paste the text.")


def _read_docx(path: Path) -> str:
    from docx import Document
    from docx.opc.exceptions import PackageNotFoundError

    try:
        doc = Document(str(path))
    except (PackageNotFoundError, KeyError, ValueError) as e:
        raise ValueError("Couldn't open that Word file. Try saving it again as .docx or PDF.") from e

    lines = [p.text for p in doc.paragraphs]
    # lots of resume templates put the whole layout (or the skills section) in tables
    seen = set()
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                # merged cells show up once per grid slot, only keep each one once
                if id(cell._tc) in seen:
                    continue
                seen.add(id(cell._tc))
                lines.extend(p.text for p in cell.paragraphs)

    text = "\n".join(line for line in lines if line.strip())
    if not text.strip():
        raise ValueError("Couldn't find any text in that Word file. Try pasting the text instead.")
    return text
