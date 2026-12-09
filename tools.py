import ipaddress
import os
import socket
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain_core.tools import tool
from tavily import TavilyClient

import approvals
from cli_engin import DRIVE_ROOT, resolve_drive_path

load_dotenv(override=True)
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

ROOT = Path(DRIVE_ROOT).resolve()


def _safe_path(relative_path: str):
    target = resolve_drive_path(relative_path, DRIVE_ROOT)
    if not target:
        return None
    target = Path(target).resolve()
    if target == ROOT or not target.is_relative_to(ROOT):
        return None
    if any(p.startswith(".") for p in target.relative_to(ROOT).parts):
        return None
    return target


def _is_public_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            return False
        infos = socket.getaddrinfo(parsed.hostname, None)
        return all(ipaddress.ip_address(i[4][0]).is_global for i in infos)
    except (OSError, ValueError):
        return False


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + "\n...[truncated]"


@tool
def web_search(query: str) -> str:
    """Search the live web for recent and reliable information on a topic."""
    try:
        results = tavily.search(query=query, max_results=3)
    except Exception as e:
        return f"Error searching web: {e}"
    out = [
        f"Title: {r.get('title', 'N/A')}\nURL: {r.get('url', 'N/A')}\n"
        f"Snippet: {r.get('content', '')[:250]}"
        for r in results.get("results", [])
    ]
    return "\n---\n".join(out) if out else "No results found."


@tool
def scrape_webpage(url: str) -> str:
    """Fetch and extract clean text content from a specific webpage URL."""
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        for _ in range(5):  # har redirect ko bhi check karo
            if not _is_public_url(url):
                return f"Error: URL not allowed: {url}"
            with requests.get(url, headers=headers, timeout=10,
                              stream=True, allow_redirects=False) as r:
                if r.is_redirect:
                    url = urljoin(url, r.headers["location"])
                    continue
                r.raise_for_status()
                body = b""
                for chunk in r.iter_content(8192):
                    body += chunk
                    if len(body) > 1_000_000:
                        break
            break
        else:
            return "Error: Too many redirects."
    except requests.RequestException as e:
        return f"Error scraping {url}: {e}"

    soup = BeautifulSoup(body, "lxml")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
    return _clip(soup.get_text(separator="\n", strip=True), 2500)


@tool
def drive_write_file(relative_path: str, content: str, append: bool = False) -> str:
    """Create a file in the drive (e.g. 'tech/webrtc.md'), or propose a change to an existing one. Changes to existing files wait for user approval."""
    target = _safe_path(relative_path)
    if not target or target.is_dir():
        return "Error: Invalid file path inside drive."
    rel = target.relative_to(ROOT).as_posix()
    try:
        if target.exists():
            change_id = approvals.propose(target, content, append)
            return (f"PENDING APPROVAL (id {change_id}): ~/{rel} is NOT changed yet. "
                    "Tell the user to review the diff and approve it. Do not retry.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    except OSError as e:
        return f"Error writing file: {e}"
    return f"Successfully wrote {len(content)} characters to ~/{rel}"


@tool
def drive_read_file(relative_path: str) -> str:
    """Read the text contents of a file inside the user's virtual drive (e.g. 'tech/notes.md')."""
    target = _safe_path(relative_path)
    if not target or not target.is_file():
        return f"Error: File '{relative_path}' not found in drive."
    return _clip(target.read_text(encoding="utf-8", errors="ignore"), 4000)


@tool
def drive_list_files() -> str:
    """List all folders and files currently stored in the user's virtual drive."""
    items = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if not any(part.startswith(".") for part in rel.parts):
            items.append(f"~/{rel.as_posix()}" + ("/" if p.is_dir() else ""))
    return _clip("\n".join(items), 3000) if items else "Drive is currently empty."