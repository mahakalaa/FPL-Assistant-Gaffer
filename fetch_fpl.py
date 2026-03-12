import json
import sys
from pathlib import Path

import requests


FPL_BOOTSTRAP_URL = "https://fantasy.premierleague.com/api/bootstrap-static/"
OUTPUT_FILENAME = "players.json"


def fetch_fpl_bootstrap(url: str = FPL_BOOTSTRAP_URL) -> dict:
    """
    Fetch the FPL bootstrap-static payload.

    Returns the parsed JSON as a Python dictionary.
    Raises requests.exceptions.RequestException on network/HTTP errors.
    """
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json()


def extract_elements(payload: dict) -> list:
    """
    Extract the 'elements' list from the FPL payload.

    Raises KeyError if the key is missing or not a list.
    """
    elements = payload.get("elements")
    if not isinstance(elements, list):
        raise KeyError("'elements' key missing or not a list in FPL payload")
    return elements


def save_elements_to_file(elements: list, output_path: Path) -> None:
    """
    Save the elements list to disk as JSON.
    """
    with output_path.open("w", encoding="utf-8") as f:
        json.dump(elements, f, ensure_ascii=False, indent=2)


def main() -> int:
    """
    Fetch FPL data and persist the 'elements' list to players.json.
    """
    try:
        payload = fetch_fpl_bootstrap()
        elements = extract_elements(payload)
        output_path = Path(__file__).resolve().parent / OUTPUT_FILENAME
        save_elements_to_file(elements, output_path)
        print(f"Saved {len(elements)} players to {output_path}")
        return 0
    except requests.exceptions.RequestException as e:
        print(f"Network or HTTP error while fetching FPL data: {e}", file=sys.stderr)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"Error decoding FPL JSON payload: {e}", file=sys.stderr)
    except KeyError as e:
        print(f"Unexpected FPL payload structure: {e}", file=sys.stderr)
    except OSError as e:
        print(f"Filesystem error while writing output: {e}", file=sys.stderr)

    return 1


if __name__ == "__main__":
    raise SystemExit(main())

