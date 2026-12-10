import sys
from io import BytesIO
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.core import billable_pages, file_name, is_supported, looks_scanned, parse_sources  # noqa: E402


def test_parse_sources():
    raw = [" https://a.com/x.pdf ", "https://a.com/x.pdf", {"url": "http://b.org/y.docx"}, "ftp://c/z", "kein link", 5, None]
    assert parse_sources(raw) == ["https://a.com/x.pdf", "http://b.org/y.docx"]
    assert parse_sources(None) == []


def test_file_name():
    assert file_name("https://x.com/files/Report%202026.pdf") == "Report 2026.pdf"
    assert file_name("https://arxiv.org/pdf/2408.09869") == "2408.09869.pdf"  # Punkt im Namen ist keine Endung
    assert file_name("https://x.com/download?id=5", "application/vnd.openxmlformats-officedocument.wordprocessingml.document") == "download.docx"
    assert file_name("https://x.com/d", "application/octet-stream", 'attachment; filename="Q3 Bericht.xlsx"') == "Q3 Bericht.xlsx"
    assert file_name("https://x.com/", "text/html; charset=utf-8") == "document.html"
    assert not is_supported(file_name("https://x.com/a.zip", "application/zip"))
    assert is_supported("a.PDF")


def test_billable_pages_never_charges_empty():
    assert billable_pages(9, "x" * 100) == 9
    assert billable_pages(0, "x" * 6001) == 3
    assert billable_pages(0, "kurz") == 1
    assert billable_pages(5, "   ") == 0
    assert billable_pages(0, "") == 0


def test_looks_scanned():
    assert looks_scanned(3, "ab")
    assert not looks_scanned(1, "x" * 50)
    assert not looks_scanned(0, "")


# --- echte Umwandlung mit Docling (langsamer, aber der echte Weg) ---
docling = pytest.importorskip("docling")


@pytest.fixture(scope="module")
def conv():
    from src.main import make_converter
    return make_converter(True)


def test_docx_with_table(conv):
    import docx
    from src.main import convert
    d = docx.Document()
    d.add_heading("Quartal", 1)
    d.add_paragraph("Umsatz je Region.")
    t = d.add_table(rows=3, cols=2)
    for r, (a, b) in enumerate([("Region", "Euro"), ("Nord", "1200"), ("Sued", "980")]):
        t.cell(r, 0).text, t.cell(r, 1).text = a, b
    buf = BytesIO(); d.save(buf)
    out = convert(conv, buf.getvalue(), "q.docx", 300)
    assert out["status"] == "ok", out
    assert out["tables"] == 1
    md = out["markdown"]
    assert "# Quartal" in md and "| Nord" in md and "1200" in md and "980" in md
    assert billable_pages(out["pages"], md) == 1


def test_scanned_pdf_is_detected(conv):
    from PIL import Image, ImageDraw
    from src.main import convert
    img = Image.new("RGB", (600, 800), "white"); ImageDraw.Draw(img).text((50, 50), "Nur ein Bild", fill="black")
    buf = BytesIO(); img.save(buf, "PDF")
    out = convert(conv, buf.getvalue(), "scan.pdf", 300)
    assert out["status"] == "ok" and out["pages"] == 1
    assert looks_scanned(out["pages"], out["markdown"])


def test_page_limit_truncates(conv):
    from PIL import Image
    from src.main import convert
    imgs = [Image.new("RGB", (300, 400), "white") for _ in range(3)]
    buf = BytesIO(); imgs[0].save(buf, "PDF", save_all=True, append_images=imgs[1:])
    out = convert(conv, buf.getvalue(), "drei.pdf", 2)
    assert out["pages"] == 2 and out["totalPages"] == 3 and out["truncated"]
