"""Reine Logik ohne Apify und ohne Docling: Eingaben prüfen, Dateinamen raten, Abrechnungseinheiten zählen."""
import math
import re
from urllib.parse import unquote, urlparse

# Content-Type -> Dateiendung (Docling erkennt das Format an der Endung)
TYPES = {
    "application/pdf": ".pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "text/html": ".html",
    "application/xhtml+xml": ".html",
    "text/csv": ".csv",
    "text/markdown": ".md",
    "application/epub+zip": ".epub",
    "application/vnd.oasis.opendocument.text": ".odt",
}
SUPPORTED = {".pdf", ".docx", ".pptx", ".xlsx", ".html", ".htm", ".csv", ".md", ".epub", ".odt"}
CHARS_PER_PAGE = 3000   # Formate ohne Seiten (DOCX, HTML ...): 1 Abrechnungsseite je 3.000 Zeichen Markdown
MIN_CHARS_PER_PAGE = 20  # darunter gilt eine PDF-Seite als ohne Textebene (Scan)


def parse_sources(raw) -> list[str]:
    """http(s)-URLs aus der Eingabe, ohne Dubletten, Reihenfolge bleibt."""
    out, seen = [], set()
    for x in raw or []:
        if isinstance(x, dict):  # requestListSources-Format {"url": ...}
            x = x.get("url")
        if not isinstance(x, str):
            continue
        u = x.strip()
        p = urlparse(u)
        if p.scheme in ("http", "https") and p.netloc and u not in seen:
            seen.add(u)
            out.append(u)
    return out


def file_name(url: str, content_type: str = "", disposition: str = "") -> str:
    """Dateiname mit passender Endung: erst Content-Disposition, dann URL-Pfad, dann Content-Type."""
    m = re.search(r"filename\*?=(?:UTF-8'')?\"?([^\";]+)", disposition or "", re.I)
    name = unquote(m.group(1)).strip() if m else ""
    if not name:
        name = unquote(urlparse(url).path.rstrip("/").rsplit("/", 1)[-1]) or "document"
    name = re.sub(r"[^\w.\- ]", "_", name)[:120] or "document"
    ext = ("." + name.rsplit(".", 1)[-1].lower()) if "." in name else ""
    if ext in SUPPORTED:
        return name
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct in TYPES:
        return name + TYPES[ct]
    if "arxiv.org/pdf/" in url:
        return name + ".pdf"
    return name + ext if ext else name


def is_supported(name: str) -> bool:
    return "." in name and ("." + name.rsplit(".", 1)[-1].lower()) in SUPPORTED


def billable_pages(pages: int, markdown: str) -> int:
    """Abrechnungsseiten: echte Seiten bei PDF/PPTX, sonst 1 je 3.000 Zeichen. Leeres Ergebnis = 0 (nie zahlen für nichts)."""
    chars = len((markdown or "").strip())
    if chars == 0:
        return 0
    if pages and pages > 0:
        return pages
    return max(1, math.ceil(chars / CHARS_PER_PAGE))


def looks_scanned(pages: int, markdown: str) -> bool:
    """PDF ohne Textebene: fast kein Text pro Seite. Dann ehrlich melden und nichts berechnen."""
    return bool(pages) and len((markdown or "").strip()) < MIN_CHARS_PER_PAGE * pages
