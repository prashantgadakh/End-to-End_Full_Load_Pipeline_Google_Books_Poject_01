"""Fetch one page of public Google Books volume metadata."""
import argparse
import json
import os
from pathlib import Path
import requests

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", default="python programming")
    parser.add_argument("--max-results", type=int, default=20, choices=range(1, 41))
    parser.add_argument("--start-index", type=int, default=0)
    parser.add_argument("--output", default="data/live_books.json")
    args = parser.parse_args()
    if args.start_index < 0:
        parser.error("--start-index must be nonnegative")
    params = {"q": args.query, "maxResults": args.max_results,
              "startIndex": args.start_index}
    key = os.getenv("GOOGLE_BOOKS_API_KEY")
    if key:
        params["key"] = key
    try:
        response = requests.get("https://www.googleapis.com/books/v1/volumes",
                                params=params, timeout=30)
        if response.status_code != 200:
            raise SystemExit(f"Google Books returned HTTP {response.status_code}")
        payload = response.json()
    except (requests.RequestException, ValueError):
        raise SystemExit("Request or JSON parsing failed; check connectivity and API settings.")
    if (not isinstance(payload, dict) or not isinstance(payload.get("items"), list)
            or not payload["items"] or not all(isinstance(x, dict) for x in payload["items"])):
        raise SystemExit("No volumes returned. No existing snapshot was overwritten.")
    destination = Path(args.output)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2),
                           encoding="utf-8")
    print("API totalItems:", payload.get("totalItems"))
    print("Records downloaded:", len(payload["items"]))
    print("Saved:", destination)

if __name__ == "__main__":
    main()
