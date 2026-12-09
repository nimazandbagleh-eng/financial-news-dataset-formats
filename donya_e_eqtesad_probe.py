# Check RSS feeds, candidate API endpoints, and PDF availability/download on Donya-e-Eqtesad (donya-e-eqtesad.com)

import os
from urllib.parse import unquote, urljoin, urlparse
from bs4 import BeautifulSoup
import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "fa-IR,fa;q=0.9,en-US;q=0.8,en;q=0.7",
}

TARGET_URL = "https://donya-e-eqtesad.com/"

# Candidate RSS/feed/API endpoints to check during initial probing
CANDIDATE_ENDPOINTS = [
    "https://donya-e-eqtesad.com/rss",
    "https://donya-e-eqtesad.com/feed",
    "https://donya-e-eqtesad.com/fa/rss",
]


def inspect_main_page(url: str = TARGET_URL, timeout: int = 20) -> dict:
  resp = requests.get(url, headers=HEADERS, timeout=timeout)
  resp.raise_for_status()
  html = resp.content.decode("utf-8", errors="replace")
  soup = BeautifulSoup(html, "html.parser")

  rss_links = []
  pdf_links = []
  api_like_links = []

  for tag in soup.find_all(["link", "a", "script"], href=True):
    href = urljoin(resp.url, tag["href"].strip())
    link_type = (tag.get("type") or "").lower()
    lower_href = href.lower()

    if "rss" in link_type or "atom" in link_type or "rss" in lower_href:
      rss_links.append(href)

    if ".pdf" in lower_href or "pdf" in lower_href:
      pdf_links.append(href)

    if "/api/" in lower_href or "json" in lower_href:
      api_like_links.append(href)

  return {
      "status_code": resp.status_code,
      "final_url": resp.url,
      "rss_links": list(dict.fromkeys(rss_links)),
      "pdf_links": list(dict.fromkeys(pdf_links)),
      "api_like_links": list(dict.fromkeys(api_like_links)),
  }


def probe_endpoints(endpoints: list[str], timeout: int = 15) -> list[dict]:
  results = []
  for ep in endpoints:
    try:
      r = requests.get(ep, headers=HEADERS, timeout=timeout)
      ctype = r.headers.get("Content-Type", "")
      snippet = r.content.decode("utf-8", errors="replace")[:200].strip()
      results.append({
          "endpoint": ep,
          "status_code": r.status_code,
          "content_type": ctype,
          "preview": snippet,
      })
    except requests.RequestException as exc:
      results.append({
          "endpoint": ep,
          "error": f"{type(exc).__name__}: {exc}",
      })
  return results


def download_first_pdf(
    pdf_urls: list[str],
    out_dir: str = "downloads/donya_e_eqtesad",
    timeout: int = 30,
) -> dict:
  if not pdf_urls:
    return {
        "downloaded": False,
        "reason": "No direct PDF link found on the main page",
    }

  target_pdf = pdf_urls[0]
  try:
    r = requests.get(
        target_pdf, headers=HEADERS, stream=True, timeout=timeout
    )
    r.raise_for_status()
    ctype = r.headers.get("Content-Type", "").lower()

    os.makedirs(out_dir, exist_ok=True)
    raw_name = os.path.basename(unquote(urlparse(r.url).path))
    filename = (
        raw_name
        if raw_name.lower().endswith(".pdf")
        else "donya_e_eqtesad_doc.pdf"
    )
    save_path = os.path.join(out_dir, filename)

    with open(save_path, "wb") as f:
      for chunk in r.iter_content(chunk_size=8192):
        if chunk:
          f.write(chunk)

    return {
        "downloaded": True,
        "pdf_url": target_pdf,
        "content_type": ctype,
        "saved_to": save_path,
        "size_bytes": os.path.getsize(save_path),
    }
  except requests.RequestException as exc:
    return {
        "downloaded": False,
        "pdf_url": target_pdf,
        "error": f"{type(exc).__name__}: {exc}",
    }


def main() -> None:
  try:
    page_info = inspect_main_page(TARGET_URL)
    print("--- MAIN PAGE ---")
    print(page_info)

    print("\n--- ENDPOINTS / RSS / API PROBE ---")
    for row in probe_endpoints(CANDIDATE_ENDPOINTS):
      print(row)

    print("\n--- PDF DOWNLOAD ---")
    print(download_first_pdf(page_info["pdf_links"]))
  except requests.RequestException as exc:
    print({"error": f"{type(exc).__name__}: {exc}"})


if __name__ == "__main__":
  main()
