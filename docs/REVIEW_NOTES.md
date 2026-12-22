# Project 01 reviewed edition — PrashantStudyHacks
## What's changed
- Added the full PDF handbook to the ZIP (the submitted archive had no PDF).
- Added watermark, GitHub publication/security checklist, configuration examples and offline test instructions to the handbook.
- Included .gitignore, placeholder-only local env example and exact Glue job argument examples.
- Changed the extractor default from data/books.json to data/live_books.json to prevent accidental fixture replacement.
- Added explicit response/object validation in extractor and uploader, and blocked malformed/empty inputs before S3 upload.
- Added invalid rating/rating-count checks in Silver and matching SQL validation.
- Replaced the recorded bucket name in the IAM template with YOUR_BUCKET_NAME; the reference bucket is still identified as a recording example in the guide.
- Fixture script compares all metrics against the packaged baseline rather than silently replacing it. Use --write-expected only for intentional regeneration.
- Included five offline mocked script tests: simulated API success, HTTP failure, bad payload preservation, valid S3 upload, invalid S3 upload rejection.
- Retained the original 20-book metadata fixture, 12 diagrams, all 4 scripts, 2 IAM policy templates, 3 SQL files and manual full-load architecture.

## Validation boundaries
The fixture and mocks passed locally. JSON and Python syntax are valid. The security scan looked for common key, access-token, account-number, private-key and credential-file patterns in the archive text and PDF, and extracted text from diagrams. No likely credential values were detected. Pattern checks and OCR cannot prove that arbitrary secrets are absent. The source was reviewed and reconstructed in the previous handbook, not exported from the actual AWS console. No Glue Spark execution, real API call, Athena query, IAM authorization or AWS S3 upload was performed in this review. Test in your authorized lab before public claims of runtime validation.
