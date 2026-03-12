"""
Filter FPL players into top prospects per instructions.md:
- Injury/availability: only players with chance_of_playing_next_round == 100.
- Performance bar: ep_next > 4.0, form > 5.0.
- Output: minimal fields for recommendations (web_name, now_cost, form, ep_next, total_points).
"""
import json
import sys
from pathlib import Path

INPUT_FILE = "players.json"
OUTPUT_FILE = "top_prospects.json"
KEEP_KEYS = ("web_name", "now_cost", "form", "ep_next", "total_points")

EP_NEXT_MIN = 4.0
FORM_MIN = 5.0
CHANCE_PLAYING_REQUIRED = 100


def _numeric(value, default=0.0):
    """Parse string or number to float; return default if invalid."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _chance_playing_ok(p):
    """True iff chance_of_playing_next_round is 100 (int or string)."""
    v = p.get("chance_of_playing_next_round")
    if v is None:
        return False
    if isinstance(v, int):
        return v == CHANCE_PLAYING_REQUIRED
    try:
        return int(v) == CHANCE_PLAYING_REQUIRED
    except (TypeError, ValueError):
        return False


def filter_prospects(players: list) -> list[dict]:
    """
    Apply instructions.md filtering:
    - chance_of_playing_next_round == 100
    - ep_next > 4.0
    - form > 5.0
    Return list of dicts with only KEEP_KEYS.
    """
    prospects = []
    for p in players:
        if not _chance_playing_ok(p):
            continue
        ep = _numeric(p.get("ep_next"))
        form = _numeric(p.get("form"))
        if ep <= EP_NEXT_MIN or form <= FORM_MIN:
            continue
        prospects.append({k: p.get(k) for k in KEEP_KEYS})
    return prospects


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    input_path = script_dir / INPUT_FILE
    output_path = script_dir / OUTPUT_FILE

    try:
        with input_path.open(encoding="utf-8") as f:
            players = json.load(f)
    except FileNotFoundError:
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"Invalid JSON in {input_path}: {e}", file=sys.stderr)
        return 1

    if not isinstance(players, list):
        print("Expected a JSON array of players.", file=sys.stderr)
        return 1

    prospects = filter_prospects(players)

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(prospects, f, ensure_ascii=False, indent=2)

    print(f"Wrote {len(prospects)} prospects to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
