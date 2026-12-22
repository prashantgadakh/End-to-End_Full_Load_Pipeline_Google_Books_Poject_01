-- Execute each statement separately in Athena (engine version 3).
SELECT * FROM google_books_silver_db.books LIMIT 10;

SELECT count(*) AS books, count(DISTINCT book_id) AS unique_books
FROM google_books_silver_db.books;

SELECT book_id, count(*) AS n FROM google_books_silver_db.books
GROUP BY book_id HAVING count(*) > 1;

SELECT * FROM google_books_silver_db.books
WHERE book_id IS NULL OR title IS NULL OR page_count < 0
   OR retail_price < 0 OR list_price < 0 OR ratings_count < 0
   OR average_rating NOT BETWEEN 0 AND 5;

SELECT count(*) AS author_links FROM google_books_silver_db.book_authors;
SELECT count(*) AS category_links FROM google_books_silver_db.book_categories;

SELECT a.book_id FROM google_books_silver_db.book_authors a
LEFT JOIN google_books_silver_db.books b ON a.book_id=b.book_id
WHERE b.book_id IS NULL;

SELECT c.book_id FROM google_books_silver_db.book_categories c
LEFT JOIN google_books_silver_db.books b ON c.book_id=b.book_id
WHERE b.book_id IS NULL;

SELECT book_id, author_name, count(*) AS n
FROM google_books_silver_db.book_authors GROUP BY 1,2 HAVING count(*)>1;

SELECT book_id, category, count(*) AS n
FROM google_books_silver_db.book_categories GROUP BY 1,2 HAVING count(*)>1;

SELECT b.book_id, b.title, a.author_name
FROM google_books_silver_db.books b
LEFT JOIN google_books_silver_db.book_authors a ON b.book_id=a.book_id
ORDER BY b.book_id, a.author_name;

SELECT language, count(*) AS books FROM google_books_silver_db.books
GROUP BY language ORDER BY books DESC;

SELECT book_id, title, list_price, retail_price, currency_code,
       discount_amount, discount_percentage
FROM google_books_silver_db.books
WHERE discount_amount > 0 ORDER BY discount_percentage DESC;

SELECT count_if(publisher IS NULL) AS missing_publisher,
       count_if(published_date IS NULL) AS missing_date,
       count_if(page_count IS NULL) AS missing_pages,
       count_if(retail_price IS NULL) AS missing_price,
       count_if(average_rating IS NULL) AS missing_rating,
       count_if(isbn_13 IS NULL) AS missing_isbn_13
FROM google_books_silver_db.books;
