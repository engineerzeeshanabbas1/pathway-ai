"""Fetch allowed provider pages and discover same-domain links only."""
from __future__ import annotations
import logging, os, time
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup
from pipeline.common import MAX_PAGE_BYTES, MAX_TEXT_CHARS, TIMEOUT_SECONDS, settings, validate_url, watch_urls

log = logging.getLogger(__name__)


def domain_key(host: str) -> str:
    labels = (host or "").lower().rstrip(".").split(".")
    if len(labels) < 2:
        return host
    if len(labels) >= 3 and ".".join(labels[-2:]) in {"co.uk", "gov.uk", "ac.uk", "com.au", "gov.pk", "edu.pk"}:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _robots_allows(url: str, agent: str) -> bool:
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    parser = RobotFileParser()
    parser.set_url(robots_url)
    try:
        with requests.get(robots_url, headers={"User-Agent": agent}, timeout=TIMEOUT_SECONDS, allow_redirects=False, stream=True) as response:
            if response.status_code == 404:
                return True
            if response.status_code != 200:
                return False
            content = response.raw.read(100_000).decode("utf-8", errors="replace")
            parser.parse(content.splitlines())
            return parser.can_fetch(agent, url)
    except requests.RequestException:
        return False


def fetch_page(url: str, cfg: dict | None = None) -> dict | None:
    cfg = cfg or settings()
    if not validate_url(url, cfg):
        return None
    agent = cfg["discovery"]["user_agent"].replace("from env CONTACT_EMAIL", os.getenv("CONTACT_EMAIL", "not-provided"))
    if cfg["discovery"].get("respect_robots_txt", True) and not _robots_allows(url, agent):
        log.info("robots.txt disallowed or unavailable for %s", url)
        return None
    time.sleep(cfg["discovery"]["delay_seconds_between_requests"])
    try:
        with requests.get(url, headers={"User-Agent": agent}, timeout=TIMEOUT_SECONDS, allow_redirects=False, stream=True) as response:
            if response.is_redirect or response.is_permanent_redirect or response.status_code != 200:
                return None
            if urlparse(response.url).hostname != urlparse(url).hostname:
                return None
            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                return None
            chunks, total = [], 0
            for chunk in response.iter_content(16_384):
                total += len(chunk)
                if total > MAX_PAGE_BYTES:
                    return None
                chunks.append(chunk)
            raw = b"".join(chunks)
        soup = BeautifulSoup(raw, "html.parser")
        for node in soup(["script", "style", "noscript", "svg"]):
            node.decompose()
        text = "\n".join(line.strip() for line in soup.get_text("\n").splitlines() if line.strip())[:MAX_TEXT_CHARS]
        links = set()
        base_host = urlparse(url).hostname
        for anchor in soup.find_all("a", href=True):
            target = urljoin(url, anchor["href"])
            parsed = urlparse(target)
            if parsed.scheme == "https" and parsed.hostname == base_host and validate_url(target, cfg):
                links.add(target.split("#", 1)[0])
        return {"url": url, "text": text, "links": sorted(links)} if text else None
    except requests.RequestException as exc:
        log.warning("Provider fetch failed (%s)", type(exc).__name__)
        return None


def run_fetch() -> list[dict]:
    cfg = settings()
    discovery = cfg["discovery"]
    pages, seen, counts = [], set(), {}
    for start in watch_urls():
        host = domain_key(urlparse(start).hostname or "")
        if counts.get(host, 0) >= discovery["max_pages_per_domain_per_run"]:
            continue
        queue = [(start, 0)]
        while queue and counts.get(host, 0) < discovery["max_pages_per_domain_per_run"]:
            url, depth = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            page = fetch_page(url, cfg)
            time.sleep(discovery["delay_seconds_between_requests"])
            if not page:
                continue
            pages.append(page)
            counts[host] = counts.get(host, 0) + 1
            if depth < discovery["crawl_depth"]:
                queue.extend((link, depth + 1) for link in page["links"] if link not in seen)
    return pages

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(f"Fetched {len(run_fetch())} allowed provider pages.")
