#!/usr/bin/env python3
"""
Fetches publications from Google Scholar and regenerates _pages/publications.md.
Splits into First Author vs Contributed To based on FIRST_AUTHOR_IDS.

To add a new first-author paper: add its citation ID (the part after
citation_for_view=Zc7DhZMAAAAJ:) to FIRST_AUTHOR_IDS.

Usage:
    pip install requests beautifulsoup4
    python3 scripts/sync_publications.py
"""

import os
import sys
from pathlib import Path
import requests
from bs4 import BeautifulSoup

SCHOLAR_USER = "Zc7DhZMAAAAJ"
BASE_URL = "https://scholar.google.com"
OUTPUT_FILE = Path(__file__).parent.parent / "_pages" / "publications.md"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# Citation IDs for first-author papers (part after citation_for_view=SCHOLAR_USER:)
# Add new first-author paper IDs here when they appear on Scholar.
FIRST_AUTHOR_IDS = {
    "_FxGoFyzp5QC",  # VLMs see more than they report (test-time scaling)
    "W7OEmFMy1HYC",  # Thermal image segmentation (weed_segment)
    "IjCSPb-OGe4C",  # Are VLMs ready to zero-shot replace supervised models? (old Scholar cluster)
    "LkGwnXOMwfcC",  # Same paper, re-clustered by Scholar (current ID)
    "u5HHmVD_uO8C",  # AGILE
}

# Optional per-paper extras. Keyed by citation ID.
PAPER_SUPPLEMENTS = {
    "_FxGoFyzp5QC": {
        "summary": "Linear probing shows agricultural features are already separable in frozen VLM vision towers — the bottleneck is downstream of perception — but test-time scaling yields only modest, inconsistent gains, motivating agentic approaches grounded in external retrievable knowledge.",
        "image": "/assets/see_more_vlms/linear_probe.png",
        "project_page": "/publications/See-More-VLMs/",
    },
    "open-weight-vlms-2026": {
        "summary": "Benchmarking eight open-weight VLMs on 372 AgML datasets (32,456 items each) shows none is reliable: best classification is 54.9% (35.6% open-ended), and a YOLO11 trained on 10 labels per class beats every VLM (77.3%). Open-ended questions score 12.0–27.7 points lower than multiple choice, and benchmark design choices can reorder models, so multiple-choice scores overstate field performance.",
        "image": "/assets/open_weight_vlms/main_results.png",
        "project_page": "/publications/Open-Weight-VLMs/",
    },
    "W7OEmFMy1HYC": {
        "summary": "Combining synthetic training data with limited real annotations and GAN-based RGB-to-thermal translation significantly improves semantic segmentation of crops and weeds in complex field environments.",
        "image": "/assets/weed_segment/teaser.png",
    },
    "IjCSPb-OGe4C": {
        "summary": "Benchmarking diverse VLMs on 27 agricultural datasets reveals that current off-the-shelf models are not yet suitable as standalone diagnostic systems but can serve as assistive components with constrained interfaces and domain-aware evaluation.",
        "image": "/assets/vlms_agriculture/teaser.png",
        "project_page": "/publications/VLMs-Agriculture/",
    },
    "LkGwnXOMwfcC": {  # same VLMs paper, re-clustered by Scholar
        "summary": "Benchmarking diverse VLMs on 27 agricultural datasets reveals that current off-the-shelf models are not yet suitable as standalone diagnostic systems but can serve as assistive components with constrained interfaces and domain-aware evaluation.",
        "image": "/assets/vlms_agriculture/teaser.png",
        "project_page": "/publications/VLMs-Agriculture/",
    },
    "u5HHmVD_uO8C": {
        "summary": "AGILE uses optimized text embeddings and attention-guided diffusion to achieve semantically consistent cross-domain image and label translation for plant trait identification.",
        "image": "/assets/AGILE/teaser.png",
        "project_page": "/publications/AGILE/",
    },
}

# Papers not yet indexed by Scholar. These are prepended to First Author and
# skipped automatically once Scholar returns the same title. When Scholar does
# index one, add its citation ID to FIRST_AUTHOR_IDS, re-key its
# PAPER_SUPPLEMENTS entry to that ID, and remove it here.
EXTRA_FIRST_AUTHOR = [
    {
        "title": "Open-weight vision-language models remain unreliable for agricultural image understanding across 372 datasets",
        "url": "/publications/Open-Weight-VLMs/",
        "cit_id": "open-weight-vlms-2026",
        "citations": "0",
        "year": "2026",
    },
]


def fetch_profile():
    url = f"{BASE_URL}/citations?user={SCHOLAR_USER}&hl=en&sortby=pubdate&pagesize=100"
    resp = requests.get(url, headers=HEADERS, timeout=15)
    resp.raise_for_status()
    return resp.text


def parse_papers(html):
    soup = BeautifulSoup(html, "html.parser")
    papers = []
    for row in soup.select("tr.gsc_a_tr"):
        title_el = row.select_one("a.gsc_a_at")
        if not title_el:
            continue
        title = title_el.get_text(strip=True)
        href = title_el.get("href", "")
        url = (BASE_URL + href) if href.startswith("/") else href

        # Extract citation ID from href
        cit_id = ""
        if "citation_for_view=" in href:
            cit_id = href.split("citation_for_view=")[-1].split(":")[1]

        # Citation count
        cite_el = row.select_one("td.gsc_a_c a")
        citations = cite_el.get_text(strip=True) if cite_el else "0"
        citations = citations if citations.isdigit() else "0"

        # Year
        year_el = row.select_one("td.gsc_a_y span")
        year = year_el.get_text(strip=True) if year_el else ""

        papers.append({
            "title": title,
            "url": url,
            "cit_id": cit_id,
            "citations": citations,
            "year": year,
        })
    return papers


def paper_entry(p):
    cit_id = p.get("cit_id", "")
    year = p.get("year", "")
    citations = p.get("citations", "0")
    supp = PAPER_SUPPLEMENTS.get(cit_id, {})

    meta = []
    if year:
        meta.append(year)
    meta.append(f"{citations} citation{'s' if citations != '1' else ''}")
    meta_str = " · ".join(meta)

    link_url = supp.get("project_page", p['url'])
    title = supp.get("title", p['title'])
    lines = [f"- [{title}]({link_url})  "]
    lines.append(f"  <small>{meta_str}</small>")

    if supp.get("summary"):
        lines.append(f"  *{supp['summary']}*  ")
    if supp.get("image"):
        lines.append(f"  <img src=\"{supp['image']}\" width=\"600\" style=\"display:block; margin-top:8px;\">")

    lines.append("")
    return "\n".join(lines)


def build_markdown(first_author_papers, contributed_papers):
    lines = [
        "---",
        'title: "Publications"',
        "permalink: /publications/",
        "layout: single",
        "author_profile: true",
        "---",
        "",
        "## First Author",
        "",
    ]
    for p in first_author_papers:
        lines.append(paper_entry(p))

    lines += ["---", "", "## Contributed To", ""]
    for p in contributed_papers:
        lines.append(paper_entry(p))

    return "\n".join(lines)


def _skip(message):
    """Skip without failing the workflow, but surface a visible Actions warning."""
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::warning title=Publication sync skipped::{message}")
    print(message, file=sys.stderr)
    sys.exit(0)


def main():
    print("Fetching Scholar profile...")
    try:
        html = fetch_profile()
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code in (403, 429):
            _skip(
                f"Scholar returned {e.response.status_code} (rate-limited or blocked). "
                "Skipping update — existing publications.md preserved."
            )
        print(f"Error fetching Scholar profile: {e}", file=sys.stderr)
        sys.exit(1)
    except requests.RequestException as e:
        print(f"Error fetching Scholar profile: {e}", file=sys.stderr)
        sys.exit(1)

    papers = parse_papers(html)
    if not papers:
        _skip("No papers found — Scholar may have blocked the request. Skipping update.")

    print(f"Found {len(papers)} papers. Splitting by author order...")

    first_author, contributed = [], []
    for paper in papers:
        if paper["cit_id"] in FIRST_AUTHOR_IDS:
            first_author.append(paper)
        else:
            contributed.append(paper)

    known_titles = {p["title"] for p in papers}
    extras = [p for p in EXTRA_FIRST_AUTHOR if p["title"] not in known_titles]
    first_author = extras + first_author

    print(f"First author: {len(first_author)} | Contributed: {len(contributed)}")

    md = build_markdown(first_author, contributed)
    OUTPUT_FILE.write_text(md)
    print(f"Written to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
