# Google Books | AWS Data Engineering Project 01

**PrashantStudyHacks | Zero to Hero | Reviewed GitHub edition**

Manual full-load, one selected API snapshot. Region: ap-south-1 (Mumbai).
This kit is reconstructed and refined from the recorded project flow, not an export of the actual AWS job configurations. Run it with permission in an authorized AWS lab account. AWS resources can incur charges; keep the lab small and delete only your own dedicated project resources when finished.

## Quick start
1. Extract the ZIP, open its root in VS Code and open PowerShell.
2. Set up a Python virtual environment using `py -m venv .venv`; run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`.
3. The provided `data/books.json` is a reduced metadata fixture derived from the supplied original 20-volume response (totalItems=792). It omits descriptions, snippets, links and unrelated fields; all ETL fields are retained. Run `.\.venv\Scripts\python.exe tests/profile_fixture.py` to verify the existing saved baseline. Do not overwrite the supplied fixture when extracting live data.
4. Optional live request: `.\.venv\Scripts\python.exe scripts/extract.py --query "python programming" --max-results 20 --output data/live_books.json`. Use an authorized API key via an environment variable if required. Results may differ by date/location. Never store a key or AWS credentials in a file or show them in recordings.
5. Create a globally unique private S3 bucket (reference name google-books-data-lake-1234). Upload fixture via console to bronze/google_books/books.json, or use `.\.venv\Scripts\python.exe scripts/load_s3.py --bucket YOUR_BUCKET --file data/books.json --profile YOUR_AUTHORIZED_PROFILE`. The profile is optional when default authorized credentials exist. To upload live data, pass --file data/live_books.json.
6. Create IAM policy using iam/GoogleBooksS3Policy.json, replacing YOUR_BUCKET_NAME with your lab bucket name. Create Glue service role with AWSGlueServiceRole managed policy + custom S3 policy. Check IAM trust matches GlueTrustPolicy.json. Caller must be authorized for console actions/pass role; Athena uses caller permissions, not Glue role.
7. Create google_books_bronze_db; crawl bronze/google_books/ into it. Inspect schema (no Bronze Athena).
8. Create Glue Spark 5.0 job google-books-bronze-to-silver using scripts/bronze_to_silver.py. 2 G.1X workers, standard, timeout 15 min, retries 0, max concurrency 1, bookmarks disabled. Job params --BUCKET_NAME YOUR_BUCKET, --SOURCE_KEY bronze/google_books/books.json. Use dedicated scripts/, temp/, spark-logs/ paths. Run; verify success and three Silver outputs.
9. Create google_books_silver_db; crawl silver/books/, silver/book_authors/, silver/book_categories/ as separate targets. Expected names books, book_authors, book_categories. Verify location/format/schema. SQL relies on those names.
10. Open Athena, select AwsDataCatalog and authorized workgroup; configure result location (or use existing workgroup settings). Execute sql/01_silver_validation.sql individually, verify counts and no invalid/duplicate/orphan records.
11. Create Glue Spark job google-books-silver-to-gold from scripts/silver_to_gold.py, same settings. Params --BUCKET_NAME YOUR_BUCKET and --SILVER_DB google_books_silver_db. Run and verify eight Gold prefixes.
12. Create google_books_gold_db; crawl eight separate gold targets listed in the handbook. Check exact table names. Run sql/02_gold_insights.sql then sql/03_executive_summary.sql in Athena.
13. Compare with expected/metrics.json for this exact fixture. Inspect CloudWatch logs and reconcile counts. Clean up when done; don't delete resources needed for Project 2.

## Important
- Full load means replacement of one selected snapshot, not all 792 matches. Jobs overwrite dedicated prefixes; they are not transactional across tables. Do not run concurrent jobs/read reports mid-refresh. If failure occurs, fix cause and rerun before publishing reports.
- Gold reports catalog/availability/price statistics, **not sales or revenue**. Prices are summarized by currency; missing prices remain null.
- Missing authors/categories are represented by absence in bridge tables. Category output explicitly labels missing categories Unknown.
- The baseline and five local mock tests passed; Python syntax and JSON were checked. Glue/Athena execution requires your own authorized AWS environment. Console labels may vary by version/permissions.
- See docs/Google_Books_Project_01_Reviewed_Handbook.pdf for detailed screen-by-screen setup, diagrams, decisions, code and SQL.

## Package contents
- `docs/`: complete updated PDF handbook and review notes.
- `config/`: example parameter JSON files for both Glue jobs and a placeholder environment file.
- `scripts/`: four Python scripts (local extraction/upload, Glue Spark jobs).
- `data/books.json`: reduced 20-volume metadata snapshot (no API credentials).
- `iam/`: scoped S3 permission and Glue trust policy templates.
- `sql/`: Silver validation, Gold insights, one combined report.
- `diagrams/`: 12 original instructional diagrams.
- `tests/`, `expected/`: independent fixture reconciliation, mock tests and reference metrics.

## Before publishing to GitHub
1. Use the included `.gitignore` and do not replace placeholders with secrets in tracked files.
2. Set GOOGLE_BOOKS_API_KEY privately in your local authorized environment if needed.
   The example env file is not loaded automatically. Do not commit the real .env.
3. Boto3 uses the existing authorized credential provider; no access keys are embedded or requested by the script.
4. Run `python tests/profile_fixture.py` and `python tests/test_local_scripts.py`.
   The optional `--write-expected` flag deliberately rewrites the historical fixture baseline; do not use it to conceal a mismatch.
5. There is no live AWS execution validation in this package. Test the revised scripts in a separate authorized lab before presenting the updated code as live-tested.
6. If a secret was ever published, revoke/rotate it through the authorized administrator; merely deleting it or adding .gitignore does not remove Git history.

The sample is reduced catalog metadata with public book identifiers/titles and author names, not complete book content. Live responses can differ; confirm applicable Google Books API terms before redistributing further data.
