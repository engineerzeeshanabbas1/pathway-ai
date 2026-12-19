"""Local source capture helpers for private student-owned opportunities."""
from __future__ import annotations

MAX_PDF_BYTES = 5 * 1024 * 1024
MAX_SOURCE_CHARS = 6000


def pdf_text(data: bytes) -> str:
    """Extract text from a small PDF in memory; never persist the upload."""
    if not data or len(data) > MAX_PDF_BYTES:
        raise ValueError("Upload a PDF no larger than 5 MB.")
    try:
        import fitz
        with fitz.open(stream=data, filetype="pdf") as document:
            text = "\n".join(page.get_text("text") for page in document)
    except Exception as exc:
        raise ValueError("The uploaded PDF could not be read.") from exc
    text = text.strip()
    if len(text) < 80:
        raise ValueError("The PDF does not contain enough selectable text for extraction.")
    return text[:MAX_SOURCE_CHARS]


def url_text(url: str) -> str:
    """Capture an allowed HTTPS provider page using the pipeline's safe fetcher."""
    from pipeline.common import validate_url
    from pipeline.fetch import fetch_page
    if not validate_url(url):
        raise ValueError("Use an HTTPS URL on a configured official provider domain.")
    page = fetch_page(url)
    if not page:
        raise ValueError("The official page could not be fetched safely (allowlist, robots.txt or availability check).")
    return page["text"][:MAX_SOURCE_CHARS]
