"""Upload the selected snapshot with the active authorized AWS identity."""
import argparse
import json
from pathlib import Path
import boto3

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--file", default="data/books.json")
    parser.add_argument("--key", default="bronze/google_books/books.json")
    parser.add_argument("--region", default="ap-south-1")
    parser.add_argument("--profile", default=None)
    args = parser.parse_args()
    source = Path(args.file)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise SystemExit("Could not read valid JSON; refusing upload.") from None
    if (not isinstance(data, dict) or not isinstance(data.get("items"), list)
            or not data["items"] or not all(isinstance(x, dict) for x in data["items"])):
        raise SystemExit("Invalid or empty snapshot; refusing upload.")
    session = boto3.Session(profile_name=args.profile, region_name=args.region)
    s3 = session.client("s3")
    s3.upload_file(str(source), args.bucket, args.key,
                   ExtraArgs={"ContentType": "application/json"})
    print(f"Uploaded {len(data['items'])} volumes to s3://{args.bucket}/{args.key}")

if __name__ == "__main__":
    main()
