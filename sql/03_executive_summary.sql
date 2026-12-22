-- One row for the video finale. Deterministic tie-breakers.
-- Prices reported in INR only; change filter for another currency.
WITH
top_language AS (
    SELECT language, book_count FROM google_books_gold_db.language_summary
    WHERE language <> 'Unknown' ORDER BY book_count DESC, language LIMIT 1
),
top_publisher AS (
    SELECT publisher, book_count FROM google_books_gold_db.publisher_summary
    WHERE publisher <> 'Unknown' ORDER BY book_count DESC, publisher LIMIT 1
),
top_author AS (
    SELECT author_name, book_count FROM google_books_gold_db.author_summary
    ORDER BY book_count DESC, author_name LIMIT 1
),
top_year AS (
    SELECT published_year, book_count FROM google_books_gold_db.publication_year_summary
    WHERE published_year IS NOT NULL ORDER BY book_count DESC, published_year DESC LIMIT 1
),
top_category AS (
    SELECT category, book_count FROM google_books_gold_db.category_summary
    WHERE category <> 'Unknown' ORDER BY book_count DESC, category LIMIT 1
),
pricing AS (
    SELECT * FROM google_books_gold_db.price_summary WHERE currency_code = 'INR'
),
quality AS (
    SELECT field_name, missing_percentage FROM google_books_gold_db.data_quality_summary
    ORDER BY missing_percentage DESC, field_name LIMIT 1
)
SELECT s.total_books, s.books_for_sale, s.books_not_for_sale, s.free_books,
       s.ebooks, s.epub_books, s.pdf_books, s.average_pages,
       l.language AS top_language, l.book_count AS top_language_books,
       p.publisher AS top_publisher, p.book_count AS top_publisher_books,
       a.author_name AS top_author, a.book_count AS top_author_books,
       y.published_year AS top_publication_year, y.book_count AS top_year_books,
       c.category AS top_category, c.book_count AS top_category_books,
       pr.currency_code, pr.priced_books, pr.average_price, pr.minimum_price,
       pr.maximum_price, pr.discounted_books, pr.average_discount_percentage,
       q.field_name AS most_missing_field, q.missing_percentage
FROM google_books_gold_db.catalog_summary s
LEFT JOIN top_language l ON TRUE
LEFT JOIN top_publisher p ON TRUE
LEFT JOIN top_author a ON TRUE
LEFT JOIN top_year y ON TRUE
LEFT JOIN top_category c ON TRUE
LEFT JOIN pricing pr ON TRUE
LEFT JOIN quality q ON TRUE;
