"""Convert local files to Markdown without Apify (needs: pip install docling).

    python examples/local.py report.pdf slides.pptx
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.main import convert, make_converter  # noqa: E402

conv = make_converter(tables=True)
for f in sys.argv[1:]:
    p = Path(f)
    out = convert(conv, p.read_bytes(), p.name, max_pages=2000)
    if out["status"] != "ok":
        print(f"{p}: {out['error']}", file=sys.stderr)
        continue
    p.with_suffix(".md").write_text(out["markdown"])
    print(f"{p} -> {p.with_suffix('.md')} ({out['pages']} pages, {out['tables']} tables)")
