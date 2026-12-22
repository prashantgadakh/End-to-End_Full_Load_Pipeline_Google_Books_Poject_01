"""Glue 5.0 Spark job: cataloged Silver tables -> eight Gold datasets."""
import sys
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.context import SparkContext
from pyspark.sql import functions as F

args = getResolvedOptions(sys.argv, ["JOB_NAME", "BUCKET_NAME", "SILVER_DB"])
sc = SparkContext.getOrCreate()
gc = GlueContext(sc)
spark = gc.spark_session
spark.conf.set("spark.sql.session.timeZone", "UTC")
job = Job(gc)
job.init(args["JOB_NAME"], args)
BASE = "s3://" + args["BUCKET_NAME"] + "/gold/"

def read(table):
    return gc.create_dynamic_frame.from_catalog(
        database=args["SILVER_DB"], table_name=table).toDF().cache()

b = read("books")
a = read("book_authors")
c = read("book_categories")
n = b.count()
if not n:
    raise ValueError("Empty Silver; Gold not overwritten")
if (b.filter(F.col("book_id").isNull() | F.col("title").isNull()).count()
    or b.groupBy("book_id").count().filter("count > 1").count()):
    raise ValueError("Invalid book grain")
for child, key in [(a, "author_name"), (c, "category")]:
    if (child.filter(F.col(key).isNull()).count()
        or child.join(b.select("book_id"), "book_id", "left_anti").count()
        or child.groupBy("book_id", key).count().filter("count > 1").count()):
        raise ValueError("Invalid child table: " + key)

def count_if(condition):
    return F.sum(F.when(condition, 1).otherwise(0)).cast("long")

def unknown(column):
    return F.coalesce(F.col(column), F.lit("Unknown"))

summary = b.agg(
    F.count("*").alias("total_books"),
    count_if(F.col("saleability") == "FOR_SALE").alias("books_for_sale"),
    count_if(F.col("saleability") == "NOT_FOR_SALE").alias("books_not_for_sale"),
    count_if(F.col("saleability") == "FREE").alias("free_books"),
    count_if(F.col("is_ebook") == True).alias("ebooks"),
    count_if(F.col("epub_available") == True).alias("epub_books"),
    count_if(F.col("pdf_available") == True).alias("pdf_books"),
    F.round(F.avg("page_count"), 2).alias("average_pages"))
language = (b.withColumn("language", unknown("language")).groupBy("language")
            .agg(F.count("*").alias("book_count"))
            .withColumn("percentage", F.round(100 * F.col("book_count") / n, 2)))
publisher = b.withColumn("publisher", unknown("publisher")).groupBy("publisher").agg(
    F.count("*").alias("book_count"))
author = a.groupBy("author_name").agg(F.countDistinct("book_id").alias("book_count"))
year = b.groupBy("published_year").agg(F.count("*").alias("book_count"))
priced = b.filter(F.col("retail_price").isNotNull() & F.col("currency_code").isNotNull())
price = priced.groupBy("currency_code").agg(
    F.count("*").alias("priced_books"),
    F.round(F.avg("retail_price"), 2).alias("average_price"),
    F.min("retail_price").alias("minimum_price"),
    F.max("retail_price").alias("maximum_price"),
    count_if(F.col("discount_amount") > 0).alias("discounted_books"),
    F.round(F.avg(F.when(F.col("discount_percentage") > 0,
                         F.col("discount_percentage"))), 2).alias("average_discount_percentage"))
category = (b.select("book_id").join(c, "book_id", "left")
            .withColumn("category", unknown("category")).groupBy("category")
            .agg(F.countDistinct("book_id").alias("book_count")))
fields = ["publisher", "published_date", "page_count", "retail_price",
          "average_rating", "isbn_13", "language"]
quality = b.agg(*[count_if(F.col(x).isNull()).alias(x) for x in fields])
quality = (quality.select(F.explode(F.array(*[
    F.struct(F.lit(x).alias("field_name"), F.col(x).alias("missing_count"))
    for x in fields])).alias("q")).select("q.*")
    .withColumn("total_books", F.lit(n).cast("long"))
    .withColumn("missing_percentage", F.round(100 * F.col("missing_count") / n, 2))
    .select("field_name", "total_books", "missing_count", "missing_percentage"))

outputs = {"catalog_summary": summary, "language_summary": language,
           "publisher_summary": publisher, "author_summary": author,
           "publication_year_summary": year, "price_summary": price,
           "category_summary": category, "data_quality_summary": quality}
for name, df in outputs.items():
    df.write.mode("overwrite").parquet(BASE + name + "/")
    print(name, "rows:", df.count())
print("Gold built from", n, "Silver books.")
job.commit()
