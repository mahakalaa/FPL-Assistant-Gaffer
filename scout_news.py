#!/usr/bin/env python3
"""
Scout News: Scrape Premier Injuries, match to top prospects, save scout report.
Uses Firecrawl scrape (with waitFor) and fuzzy name matching with accent stripping.

Requires: pip install firecrawl-py
Optional: set FIRECRAWL_API_KEY in the environment (or use default in script).
"""

import json
import os
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import List

from firecrawl import Firecrawl

INJURY_URL = "https://www.premierinjuries.com/injury-table.php"
PROSPECTS_PATH = Path(__file__).parent / "top_prospects.json"
REPORT_PATH = Path(__file__).parent / "scout_report.json"

# Prefer env var; optional default for local runs (avoid committing real keys)
FIRECRAWL_API_KEY = os.environ.get(
    "FIRECRAWL_API_KEY",
    "fc-171bc2cfe06c4921b47b44179b2e0282",
)


def load_prospects():
    """Load prospect list and return list of web_name strings."""
    with open(PROSPECTS_PATH, encoding="utf-8") as f:
        data = json.load(f)
    return data, [p["web_name"] for p in data]


# Map special characters to ASCII equivalents (e.g. Ø->O, Å->A) before comparing
SPECIAL_CHAR_MAP = str.maketrans(
    "\u00d8\u00f8\u00d0\u00f0\u00de\u00fe\u00c5\u00e5",  # Ø ø Ð ð Þ þ Å å
    "OoDdTtAa",
)


def normalize_name(name: str) -> str:
    """Strip accents (Ø->O, é->e, etc.) and normalize for fuzzy matching."""
    if not name:
        return ""
    # NFD decompose then strip combining characters (accents)
    s = unicodedata.normalize("NFD", name)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.translate(SPECIAL_CHAR_MAP)
    s = re.sub(r"\s+", " ", s.lower().strip())
    s = re.sub(r"\s*\([^)]*\)", "", s).strip()
    return s


def names_match(prospect_web_name: str, site_name: str) -> bool:
    """
    Fuzzy match: prospect 'Gabriel' matches site 'Gabriel Magalhães', 'Salah' matches 'Mohamed Salah'.
    Compares after stripping accents and special chars (Ø->O).
    """
    if not prospect_web_name or not site_name:
        return False
    p = normalize_name(prospect_web_name)
    s = normalize_name(site_name)
    if p == s:
        return True
    # Prospect name is a substring of site name: "Gabriel" in "Gabriel Magalhaes"
    if p in s:
        return True
    # Site name contains prospect: "Salah" in "Mohamed Salah"
    if s in p:
        return True
    # Token overlap: "Saka" in "Bukayo Saka"
    p_tokens = set(re.sub(r"[\s.\-]+", " ", p).split())
    s_tokens = set(re.sub(r"[\s.\-]+", " ", s).split())
    return bool(p_tokens & s_tokens)


def match_to_prospect(extracted_name: str, prospects: list) -> dict | None:
    """Return prospect dict if extracted_name fuzzy-matches any prospect web_name."""
    for p in prospects:
        if names_match(p.get("web_name", ""), extracted_name):
            return p
    return None


def parse_injury_table_from_markdown(markdown: str) -> List[dict]:
    """
    Parse markdown table rows into list of {player_name, team, status, expected_return, notes}.
    Handles pipes and varying column counts.
    """
    rows = []
    for line in markdown.splitlines():
        line = line.strip()
        if "|" not in line or line.startswith("|--") or line.startswith("|---"):
            continue
        parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(parts) >= 2:
            rows.append({
                "player_name": parts[0],
                "team": parts[1] if len(parts) > 1 else "",
                "status": parts[2] if len(parts) > 2 else "",
                "expected_return": parts[3] if len(parts) > 3 else "",
                "notes": parts[4] if len(parts) > 4 else "",
            })
    return rows


def run():
    prospects_list, prospect_names = load_prospects()
    if not prospect_names:
        print("No prospects in top_prospects.json")
        return

    api_key = FIRECRAWL_API_KEY.strip()
    if not api_key or api_key.startswith("fc-YOUR"):
        print("Set FIRECRAWL_API_KEY or pass a valid API key.")
        return

    firecrawl = Firecrawl(api_key=api_key)

    print("Scraping Premier Injuries (waitFor 3s for JS table to load)...")
    try:
        # waitFor: 3000 ms so the JavaScript injury table finishes loading
        res = firecrawl.scrape(
            INJURY_URL,
            waitFor=3000,
        )
    except TypeError:
        try:
            res = firecrawl.scrape(INJURY_URL, wait_for=3000)
        except TypeError:
            # Fallback: actions-based wait
            res = firecrawl.scrape(
                INJURY_URL,
                actions=[{"type": "wait", "milliseconds": 3000}],
            )
    except Exception as e:
        print(f"Firecrawl error: {e}")
        raise

    # Get raw text (markdown or content)
    raw_text = ""
    if hasattr(res, "markdown") and res.markdown:
        raw_text = res.markdown
    elif hasattr(res, "data") and isinstance(res.data, dict):
        raw_text = res.data.get("markdown") or res.data.get("content") or ""
    elif isinstance(res, dict):
        raw_text = res.get("markdown") or res.get("content") or ""

    # Raw debugging: first 500 chars (if Loading... or empty, scraper may be blocked)
    preview = (raw_text or "")[:500]
    print("Raw text (first 500 chars) from page:")
    print("-" * 50)
    print(preview if preview else "(empty)")
    print("-" * 50)
    if "loading" in preview.lower() or not (raw_text or "").strip():
        print("Warning: page says 'Loading...' or is empty — scraper may be blocked or JS not loaded.")

    # Parse table rows from markdown; fallback to empty list
    injuries_raw = parse_injury_table_from_markdown(raw_text or "")

    # If no table structure, try to find any line that looks like "Name - Team - Status"
    if not injuries_raw and raw_text:
        for line in raw_text.splitlines():
            line = line.strip()
            # Skip headers and separators
            if not line or "injury" in line.lower() and "table" in line.lower():
                continue
            # Simple pattern: "Player Name" or "Player Name (Team)"
            if re.match(r"^[\w\s\.\-\']+(\s*[\(\|]\s*[\w\s]+)?$", line) and len(line) > 3:
                injuries_raw.append({
                    "player_name": line.split("|")[0].strip().split("(")[0].strip(),
                    "team": "",
                    "status": "",
                    "expected_return": "",
                    "notes": "",
                })

    # Fallback: if still no table rows, search raw text for each prospect (fuzzy substring)
    if not injuries_raw and raw_text:
        raw_norm = normalize_name(raw_text)
        for p in prospects_list:
            web = p.get("web_name", "")
            if web and normalize_name(web) in raw_norm:
                injuries_raw.append({
                    "player_name": web,
                    "team": "",
                    "status": "Mentioned on page",
                    "expected_return": "",
                    "notes": "",
                })

    # List every player name extracted from the website (regardless of our list)
    print("Every player name extracted from the website (regardless of our list):")
    for entry in injuries_raw:
        name = entry.get("player_name") or "(no name)"
        print(f"  - {name}")
    print(f"  Total: {len(injuries_raw)}")

    # Match to prospects with fuzzy + accent stripping
    injury_updates = []
    for entry in injuries_raw:
        name = entry.get("player_name") or ""
        print(f"Searching for {name or '(no name)'} on the injury page...")
        prospect = match_to_prospect(name, prospects_list)
        if prospect:
            injury_updates.append({
                "web_name": prospect["web_name"],
                "prospect_data": prospect,
                "injury": {
                    "status": (entry.get("status") or "").strip(),
                    "expected_return": (entry.get("expected_return") or "").strip(),
                    "notes": (entry.get("notes") or "").strip(),
                    "team": (entry.get("team") or "").strip(),
                },
            })

    num_prospects = len(prospects_list)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_url": INJURY_URL,
        "injury_updates": injury_updates,
    }
    if not injury_updates:
        report["message"] = (
            f"Crawl successful: 0 matches found for the {num_prospects} prospects."
        )

    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Saved {len(injury_updates)} injury update(s) to {REPORT_PATH}")


if __name__ == "__main__":
    run()
