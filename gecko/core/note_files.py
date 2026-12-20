"""Text from a notes file the student imports: PDF, PowerPoint (.pptx), or plain text.

Read here, on the student's machine; nothing is sent anywhere to read it. What comes out is the student's
notes, kept as data: the reader that turns notes into ideas treats them as material, never as instructions.

PDF needs `pypdf` and PowerPoint needs `python-pptx` (`pip install -e .[notes]`). Without them the error says
which package to install, and plain-text files still work. A scanned PDF has no text layer to read.
"""
from __future__ import annotations

import io
import re

MAX_BYTES = 25 * 1024 * 1024
MAX_PAGES = 400
TEXT_TYPES = (".txt", ".md", ".markdown", ".tex", ".csv")
KINDS = ".pdf, .pptx, " + ", ".join(TEXT_TYPES)


def _tidy(lines: list[str]) -> str:
    """One line per line of text, runs of blank lines folded to one, no trailing spaces."""
    out: list[str] = []
    for line in lines:
        line = re.sub(r"[ \t\u00a0]+", " ", line).strip()
        if line or (out and out[-1]):
            out.append(line)
    return "\n".join(out).strip()


def _pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("reading PDFs needs the pypdf package (pip install pypdf)") from exc
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise ValueError("this PDF is password-protected")
        pages = reader.pages
    except ValueError:
        raise
    except Exception as exc:  # a broken file: say so, not the library's internals
        raise ValueError("this PDF could not be opened") from exc
    if len(pages) > MAX_PAGES:
        raise ValueError(f"this PDF has {len(pages)} pages; import at most {MAX_PAGES} at a time")
    lines: list[str] = []
    for n, page in enumerate(pages, 1):
        try:
            text = page.extract_text() or ""
        except Exception:  # one unreadable page does not lose the rest
            text = ""
        if text.strip():
            lines += [f"Page {n}", *text.splitlines(), ""]
    return _tidy(lines)


def _pptx(data: bytes) -> str:
    try:
        from pptx import Presentation
    except ImportError as exc:
        raise ValueError("reading PowerPoint files needs the python-pptx package (pip install python-pptx)") from exc
    try:
        deck = Presentation(io.BytesIO(data))
    except Exception as exc:
        raise ValueError("this PowerPoint file could not be opened (only .pptx is supported, not .ppt)") from exc
    slides = list(deck.slides)
    if len(slides) > MAX_PAGES:
        raise ValueError(f"this deck has {len(slides)} slides; import at most {MAX_PAGES} at a time")

    def shape_text(shape) -> list[str]:
        out: list[str] = []
        if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
            out += [p.text for p in shape.text_frame.paragraphs]
        if getattr(shape, "has_table", False) and shape.has_table:
            out += [" | ".join(cell.text.strip() for cell in row.cells) for row in shape.table.rows]
        for inner in getattr(shape, "shapes", []) or []:  # grouped shapes
            out += shape_text(inner)
        return out

    lines: list[str] = []
    for n, slide in enumerate(slides, 1):
        body = [t for shape in slide.shapes for t in shape_text(shape)]
        notes = []
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
            notes = slide.notes_slide.notes_text_frame.text.splitlines()
        if any(t.strip() for t in body + notes):
            lines += [f"Slide {n}", *body]
            if any(t.strip() for t in notes):
                lines += ["Speaker notes:", *notes]
            lines.append("")
    return _tidy(lines)


def text_from_file(name: str, data: bytes) -> str:
    """The text of a notes file, by its extension. ValueError with a message for the student if it cannot be read."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"the file is over {MAX_BYTES // (1024 * 1024)} MB")
    lower = (name or "").lower()
    if lower.endswith(".pdf") or data[:5] == b"%PDF-":
        text = _pdf(data)
        if not text:
            raise ValueError("no text was found in this PDF; if it is scanned, take screenshots of the pages instead")
        return text
    if lower.endswith(".pptx"):
        text = _pptx(data)
        if not text:
            raise ValueError("no text was found on these slides")
        return text
    if lower.endswith(".ppt"):
        raise ValueError("old .ppt files cannot be read; save the deck as .pptx and import that")
    if lower.endswith(TEXT_TYPES) or "." not in lower:
        text = data.decode("utf-8", errors="replace").replace("\r\n", "\n")
        if not text.strip():
            raise ValueError("the file is empty")
        return text
    raise ValueError(f"this kind of file cannot be imported; use {KINDS}")
