"""Document to Markdown (Docling): PDFs, Word, PowerPoint, Excel, HTML -> sauberes Markdown mit Tabellen.

Ablauf je Dokument: laden -> Docling (ohne OCR) -> Seiten berechnen -> Ergebnis speichern.
Bezahlt wird nur pro umgewandelter Seite mit Text; Fehler, leere Ergebnisse und Scans ohne Textebene kosten nichts.
"""
import asyncio
import os
import urllib.request
from io import BytesIO

from apify import Actor

from .core import billable_pages, file_name, is_supported, looks_scanned, parse_sources

EVENT = "page"
MAX_BYTES = 100 * 1024 * 1024
UA = "Mozilla/5.0 (compatible; document-to-markdown/0.1; +https://apify.com)"


def download(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=90) as r:
        data = r.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("File is larger than 100 MB.")
        return data, file_name(r.geturl() or url, r.headers.get("Content-Type", ""), r.headers.get("Content-Disposition", ""))


def make_converter(tables: bool):
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    opts = PdfPipelineOptions(do_ocr=False, do_table_structure=tables, document_timeout=900,
                              accelerator_options=AcceleratorOptions(num_threads=os.cpu_count() or 4, device="cpu"))
    if os.environ.get("DOCLING_ARTIFACTS_PATH"):
        opts.artifacts_path = os.environ["DOCLING_ARTIFACTS_PATH"]
    return DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})


def convert(conv, data: bytes, name: str, max_pages: int) -> dict:
    from docling.datamodel.base_models import ConversionStatus, DocumentStream

    r = conv.convert(DocumentStream(name=name, stream=BytesIO(data)), raises_on_error=False, page_range=(1, max_pages))
    if r.status not in (ConversionStatus.SUCCESS, ConversionStatus.PARTIAL_SUCCESS):
        errs = "; ".join(str(e.error_message) for e in (r.errors or []))[:300]
        return {"status": "failed", "error": errs or f"Conversion failed ({r.status.value})."}
    md = r.document.export_to_markdown()
    pages = r.document.num_pages()
    total = getattr(r.input, "page_count", 0) or pages
    return {"status": "ok", "markdown": md, "pages": pages, "totalPages": total, "truncated": total > pages,
            "tables": len(r.document.tables)}


async def main() -> None:
    async with Actor:
        inp = await Actor.get_input() or {}
        urls = parse_sources(inp.get("documentUrls"))
        if not urls:
            await Actor.fail(status_message="Add at least one document URL (http or https) to 'documentUrls'.")
            return
        per_doc = max(1, min(int(inp.get("maxPagesPerDocument") or 300), 2000))
        conv = await asyncio.to_thread(make_converter, bool(inp.get("extractTables", True)))
        cm = Actor.get_charging_manager()
        done = billed = 0
        for i, url in enumerate(urls, 1):
            left = cm.calculate_max_event_charge_count_within_limit(EVENT)
            if left is not None and left <= 0:
                Actor.log.info("Your maximum cost per run was reached, stopping.")
                break
            item = {"url": url, "fileName": None, "status": "failed", "pages": 0, "billedPages": 0,
                    "tables": 0, "characters": 0, "markdown": "", "error": None}
            try:
                data, name = await asyncio.to_thread(download, url)
                item["fileName"] = name
                if not is_supported(name):
                    raise ValueError(f"Unsupported file type '{name}'. Supported: PDF, DOCX, PPTX, XLSX, HTML, CSV, MD, EPUB, ODT.")
                limit = per_doc if left is None else min(per_doc, left)
                item.update(await asyncio.to_thread(convert, conv, data, name, limit))
            except Exception as e:  # noqa: BLE001 - jedes Dokument einzeln, ein Fehler stoppt den Lauf nicht
                item["error"] = str(e)[:300] or type(e).__name__
            md = item.get("markdown") or ""
            item["characters"] = len(md)
            if item["status"] == "ok" and (item["fileName"] or "").lower().endswith(".pdf") and looks_scanned(item["pages"], md):
                item["status"] = "noTextLayer"
                item["error"] = "This PDF has no text layer (scanned image). OCR is not included; nothing was charged."
            elif item["status"] == "ok":
                n = billable_pages(item["pages"], md)
                if n:
                    res = await Actor.charge(EVENT, count=n)
                    # Ohne Pay-per-event ist charged_count 0; gezählt wird dann, was berechnet worden wäre.
                    item["billedPages"] = res.charged_count if res.charged_count else n
                else:
                    item["status"] = "empty"
            await Actor.push_data(item)
            done += item["status"] == "ok"
            billed += item["billedPages"]
            Actor.log.info(f"{i}/{len(urls)} {item['status']}: {url} ({item['pages']} pages, {item['tables']} tables)")
            await Actor.set_status_message(f"{i}/{len(urls)} documents, {done} converted, {billed} pages")
        await Actor.set_status_message(f"Done: {done} of {len(urls)} documents converted, {billed} pages.")
