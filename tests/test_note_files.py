"""Importing notes: PDF, PowerPoint and text files become text on the student's machine, with a plain reason
when a file cannot be read."""
import io

import pytest

from gecko.core import note_files


def test_text_files_are_read_as_utf8():
    assert note_files.text_from_file("week3.md", "# Bayes\r\nP(A|B) — posterior".encode()) == "# Bayes\nP(A|B) — posterior"


def test_unsupported_and_empty_files_say_why():
    with pytest.raises(ValueError, match="cannot be imported"):
        note_files.text_from_file("photo.heic", b"....")
    with pytest.raises(ValueError, match="empty"):
        note_files.text_from_file("blank.txt", b"  \n ")
    with pytest.raises(ValueError, match=".pptx"):
        note_files.text_from_file("old.ppt", b"\xd0\xcf\x11\xe0")
    with pytest.raises(ValueError, match="MB"):
        note_files.text_from_file("big.txt", b"x" * (note_files.MAX_BYTES + 1))


def test_a_powerpoint_gives_slide_text_tables_and_speaker_notes():
    pptx = pytest.importorskip("pptx")
    deck = pptx.Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[1])
    slide.shapes.title.text = "Bayes' theorem"
    slide.placeholders[1].text = "Posterior = likelihood × prior / evidence"
    rows = slide.shapes.add_table(2, 2, 0, 0, 100, 100).table
    rows.cell(0, 0).text, rows.cell(0, 1).text = "Prior", "P(A)"
    slide.notes_slide.notes_text_frame.text = "Stress the base rate."
    deck.slides.add_slide(deck.slide_layouts[6])  # a blank slide is skipped
    buf = io.BytesIO()
    deck.save(buf)
    text = note_files.text_from_file("lecture.pptx", buf.getvalue())
    assert text.splitlines()[0] == "Slide 1"
    for part in ("Bayes' theorem", "Posterior = likelihood × prior / evidence", "Prior | P(A)", "Speaker notes:", "Stress the base rate."):
        assert part in text
    assert "Slide 2" not in text


def test_a_pdf_gives_its_text_page_by_page():
    pytest.importorskip("pypdf")
    fpdf = pytest.importorskip("fpdf")
    doc = fpdf.FPDF()
    for line in ("Conditional probability", "Bayes theorem reverses it"):
        doc.add_page()
        doc.set_font("Helvetica", size=14)
        doc.cell(text=line)
    text = note_files.text_from_file("notes.pdf", bytes(doc.output()))
    assert text.startswith("Page 1\nConditional probability")
    assert "Page 2\nBayes theorem reverses it" in text


def test_a_broken_pdf_says_so():
    pytest.importorskip("pypdf")
    with pytest.raises(ValueError, match="could not be opened|no text"):
        note_files.text_from_file("broken.pdf", b"%PDF-1.4 not really a pdf")
