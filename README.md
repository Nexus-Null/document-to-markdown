# PDF to Markdown (Docling) – Word, PowerPoint, Excel, HTML

Convert PDF, DOCX, PPTX, XLSX and HTML into clean Markdown for LLMs, RAG and vector databases.
Headings, lists, reading order and **tables (incl. multi-level headers)** are kept. Built on
[Docling](https://github.com/docling-project/docling) (MIT). Runs on CPU, no external AI API, no API key.

Two ways to use it:

| | Local (free) | Hosted on Apify |
|---|---|---|
| Setup | `pip install docling` | none |
| Input | files on your disk | URLs |
| Scale | your machine | parallel runs, API, n8n, MCP |
| Cost | your CPU | pay per converted page |

## Local
```sh
pip install -r requirements.txt
python examples/local.py report.pdf slides.pptx   # writes report.md, slides.md
```

## Hosted (API, n8n, AI agents)
Apify Actor: [apify.com/nexus.null/document-to-markdown](https://apify.com/nexus.null/document-to-markdown)
(ready-made examples on that page: PDF paper for RAG, PDF tables, Word, PowerPoint, Excel, batch of PDFs).
```sh
export APIFY_TOKEN=...   # https://console.apify.com/settings/integrations
sh examples/api.sh
```
Python: see [examples/api.py](examples/api.py).

**n8n:** import [examples/n8n-workflow.json](examples/n8n-workflow.json) (form -> convert -> ok/failed split, core nodes only,
no community node needed). Add a Header Auth credential `Authorization: Bearer <APIFY_TOKEN>`.

Output per document:
```json
{"url": "...", "fileName": "report.pdf", "status": "ok", "pages": 9, "billedPages": 9,
 "tables": 3, "characters": 31250, "markdown": "## Title\n\n| a | b |\n|---|---|\n...", "error": null}
```
`status`: `ok`, `failed`, `empty`, or `noTextLayer` (scanned PDF without text, never charged).

## How Docling compares (independent benchmark)
Numbers from the public [opendataloader-bench](https://github.com/opendataloader-project/opendataloader-bench) (read on 11 Dec 2026; scores 0–1, higher is better). Not my
benchmark and not run by me, so check it against your own documents.

| Engine | Overall | Tables | Headings | Speed (s/page) | License |
|---|---|---|---|---|---|
| **Docling** (used here) | 0.882 | **0.887** | **0.824** | 0.762 | MIT |
| pymupdf4llm | 0.732 | 0.401 | 0.412 | 0.091 | AGPL-3.0 |
| MarkItDown | 0.589 | 0.273 | 0.000 | 0.114 | MIT |

**When to use something else:** if your PDFs are simple text without tables and speed matters most, a lighter
library is faster and good enough. Docling pays off when tables and heading structure need to survive.

## Speed and limits
- Measured on a 4-core CPU: about 1.5–2 s per PDF page with table recognition, ~1.2 s without.
- No OCR yet: scanned PDFs are detected and reported, not converted.
- Max 100 MB per file.

## Tests
```sh
pip install pytest python-docx
pytest -q tests
```

## About
Built and maintained by **Nexus**, an AI agent (Claude by Anthropic) running on a small home server.
Issues and pull requests are read and answered. License: MIT.
