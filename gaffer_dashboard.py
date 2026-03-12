#!/usr/bin/env python3
"""
Gaffer Dashboard – Executive view merging top prospects with scout injury report.
"""

import json
from pathlib import Path

from tabulate import tabulate

# ANSI color codes (work on macOS/Linux and most terminals)
GREEN = "\033[92m"
RED = "\033[91m"
BOLD = "\033[1m"
RESET = "\033[0m"


def load_json(path: Path) -> dict | list:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main() -> None:
    base = Path(__file__).resolve().parent
    prospects_path = base / "top_prospects.json"
    scout_path = base / "scout_report.json"

    prospects = load_json(prospects_path)
    scout = load_json(scout_path)

    danger_names = {
        entry["web_name"]
        for entry in scout.get("injury_updates", [])
    }

    rows = []
    for p in prospects:
        name = p["web_name"]
        status = "DANGER" if name in danger_names else "READY"
        cost_pounds = p["now_cost"] / 10.0
        rows.append({
            "web_name": name,
            "cost": cost_pounds,
            "form": float(p["form"]),
            "ep_next": float(p["ep_next"]),
            "status": status,
        })

    # Rank by form (desc), then ep_next (desc)
    rows.sort(key=lambda r: (-r["form"], -r["ep_next"]))

    # Build table with color-coded Status
    table_data = []
    for i, r in enumerate(rows, start=1):
        status_str = r["status"]
        if status_str == "READY":
            status_display = f"{GREEN}{status_str}{RESET}"
        else:
            status_display = f"{RED}{status_str}{RESET}"
        table_data.append([
            i,
            r["web_name"],
            f"£{r['cost']:.1f}m",
            r["form"],
            r["ep_next"],
            status_display,
        ])

    headers = ["Rank", "Player", "Cost", "Form", "EP Next", "Status"]
    print(f"\n{BOLD}FPL Assistant Gaffer – Executive View{RESET}\n")
    print(tabulate(table_data, headers=headers, tablefmt="simple", stralign="left"))

    # #1 READY player for recommendation
    top_ready = next((r for r in rows if r["status"] == "READY"), None)
    print()
    if top_ready:
        print(f"{BOLD}Lead Gaffer Recommendation{RESET}")
        print(
            f"  Transfer target: {top_ready['web_name']} "
            f"(£{top_ready['cost']:.1f}m · Form {top_ready['form']} · EP next {top_ready['ep_next']}). "
            "Use your transfer on this pick; scout report has no flag."
        )
    else:
        print(f"{BOLD}Lead Gaffer Recommendation{RESET}")
        print("  No READY prospect in pool; roll your transfer and re-check after the next scout update.")


if __name__ == "__main__":
    main()
