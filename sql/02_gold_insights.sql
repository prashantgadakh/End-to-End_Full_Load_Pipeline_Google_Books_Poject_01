-- Run one statement at a time.
SELECT * FROM google_books_gold_db.catalog_summary;
SELECT * FROM google_books_gold_db.language_summary ORDER BY book_count DESC;
SELECT * FROM google_books_gold_db.publisher_summary ORDER BY book_count DESC, publisher;
SELECT * FROM google_books_gold_db.author_summary ORDER BY book_count DESC, author_name;
SELECT * FROM google_books_gold_db.publication_year_summary ORDER BY published_year DESC NULLS LAST;
SELECT * FROM google_books_gold_db.price_summary ORDER BY currency_code;
SELECT * FROM google_books_gold_db.category_summary ORDER BY book_count DESC, category;
SELECT * FROM google_books_gold_db.data_quality_summary ORDER BY missing_count DESC, field_name;

-- Reconcile the mutually exclusive dimensions against Silver.
WITH silver AS (SELECT count(*) AS n FROM google_books_silver_db.books),
gold AS (SELECT total_books AS n FROM google_books_gold_db.catalog_summary),
lang AS (SELECT sum(book_count) AS n FROM google_books_gold_db.language_summary),
pub AS (SELECT sum(book_count) AS n FROM google_books_gold_db.publisher_summary),
yr AS (SELECT sum(book_count) AS n FROM google_books_gold_db.publication_year_summary)
SELECT silver.n AS silver_count, gold.n AS gold_count, lang.n AS language_count,
       pub.n AS publisher_count, yr.n AS year_count,
       silver.n=gold.n AND silver.n=lang.n AND silver.n=pub.n AND silver.n=yr.n AS passed
FROM silver CROSS JOIN gold CROSS JOIN lang CROSS JOIN pub CROSS JOIN yr;
