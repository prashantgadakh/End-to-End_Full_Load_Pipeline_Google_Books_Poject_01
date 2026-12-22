"""Glue 5.0 Spark job: one selected Bronze JSON snapshot -> three Silver tables."""
import sys
from awsglue.utils import getResolvedOptions
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.context import SparkContext
from pyspark.sql import functions as F, types as T

args = getResolvedOptions(sys.argv, ["JOB_NAME", "BUCKET_NAME", "SOURCE_KEY"])
sc = SparkContext.getOrCreate()
gc = GlueContext(sc)
spark = gc.spark_session
spark.conf.set("spark.sql.session.timeZone", "UTC")
job = Job(gc)
job.init(args["JOB_NAME"], args)
BASE = "s3://" + args["BUCKET_NAME"] + "/"

S, I, D, B = T.StringType(), T.IntegerType(), T.DoubleType(), T.BooleanType()
def struct(**fields):
    return T.StructType([T.StructField(k, v, True) for k, v in fields.items()])

price = struct(amount=T.DecimalType(12, 2), currencyCode=S)
volume = struct(
    id=S,
    volumeInfo=struct(
        title=S, subtitle=S, authors=T.ArrayType(S), publisher=S,
        publishedDate=S, pageCount=I, language=S, categories=T.ArrayType(S),
        averageRating=D, ratingsCount=I,
        industryIdentifiers=T.ArrayType(struct(type=S, identifier=S))),
    saleInfo=struct(country=S, saleability=S, isEbook=B,
                    listPrice=price, retailPrice=price),
    accessInfo=struct(viewability=S, publicDomain=B,
                      epub=struct(isAvailable=B), pdf=struct(isAvailable=B)))
schema = struct(kind=S, totalItems=T.LongType(), items=T.ArrayType(volume))

raw = (spark.read.schema(schema).option("multiLine", "true")
       .option("mode", "FAILFAST").json(BASE + args["SOURCE_KEY"]))
records = raw.select(F.explode("items").alias("v"),
                     F.input_file_name().alias("source_file"))
def clean(name):
    value = F.trim(F.col(name))
    return F.when(F.length(value) > 0, value)

flat = records.select(
    clean("v.id").alias("book_id"), clean("v.volumeInfo.title").alias("title"),
    clean("v.volumeInfo.subtitle").alias("subtitle"),
    F.col("v.volumeInfo.authors").alias("authors"),
    clean("v.volumeInfo.publisher").alias("publisher"),
    clean("v.volumeInfo.publishedDate").alias("published_date"),
    F.col("v.volumeInfo.pageCount").alias("page_count"),
    clean("v.volumeInfo.language").alias("language"),
    F.col("v.volumeInfo.categories").alias("categories"),
    F.col("v.volumeInfo.industryIdentifiers").alias("identifiers"),
    F.col("v.volumeInfo.averageRating").alias("average_rating"),
    F.col("v.volumeInfo.ratingsCount").alias("ratings_count"),
    clean("v.saleInfo.country").alias("country"),
    clean("v.saleInfo.saleability").alias("saleability"),
    F.col("v.saleInfo.isEbook").alias("is_ebook"),
    F.col("v.saleInfo.listPrice.amount").alias("list_price"),
    clean("v.saleInfo.listPrice.currencyCode").alias("list_currency"),
    F.col("v.saleInfo.retailPrice.amount").alias("retail_price"),
    clean("v.saleInfo.retailPrice.currencyCode").alias("currency_code"),
    clean("v.accessInfo.viewability").alias("viewability"),
    F.col("v.accessInfo.publicDomain").alias("public_domain"),
    F.col("v.accessInfo.epub.isAvailable").alias("epub_available"),
    F.col("v.accessInfo.pdf.isAvailable").alias("pdf_available"),
    "source_file").cache()

input_count = flat.count()
if input_count == 0:
    raise ValueError("No items in Bronze; refusing to overwrite Silver.")
bad = (F.col("book_id").isNull() | F.col("title").isNull()
       | F.coalesce(F.col("page_count") < 0, F.lit(False))
       | F.coalesce(F.col("ratings_count") < 0, F.lit(False))
       | F.coalesce(~F.col("average_rating").between(0, 5), F.lit(False))
       | F.coalesce(F.col("retail_price") < 0, F.lit(False))
       | F.coalesce(F.col("list_price") < 0, F.lit(False)))
invalid = flat.filter(bad).withColumn("reject_reason", F.lit("INVALID_REQUIRED_OR_RANGE"))
valid = flat.filter(~bad)
unique = valid.dropDuplicates().cache()
duplicate_count = valid.count() - unique.count()
conflict_ids = unique.groupBy("book_id").count().filter("count > 1").select("book_id")
conflicts = unique.join(conflict_ids, "book_id", "inner").withColumn(
    "reject_reason", F.lit("CONFLICTING_BOOK_ID"))
rejected = invalid.unionByName(conflicts).cache()
accepted = unique.join(conflict_ids, "book_id", "left_anti")

same_currency = (F.col("list_currency") == F.col("currency_code"))
discount = F.when(same_currency, F.col("list_price") - F.col("retail_price"))
model = (accepted
    .withColumn("published_year",
                F.when(F.col("published_date").rlike(r"^\d{4}($|-)"),
                       F.substring("published_date", 1, 4).cast("int")))
    .withColumn("isbn_13", F.expr(
        "try_element_at(filter(identifiers, x -> x.type = 'ISBN_13'), 1).identifier"))
    .withColumn("isbn_10", F.expr(
        "try_element_at(filter(identifiers, x -> x.type = 'ISBN_10'), 1).identifier"))
    .withColumn("discount_amount", discount.cast("decimal(12,2)"))
    .withColumn("discount_percentage",
                F.when(same_currency & (F.col("list_price") > 0),
                       F.round(100 * discount / F.col("list_price"), 2)).cast("double"))
    .withColumn("ingestion_timestamp", F.current_timestamp())
    .cache())
n = model.count()
r = rejected.count()
assert input_count == n + r + duplicate_count, "Reconciliation failed"
if n == 0:
    raise ValueError("All records invalid or conflicting; Silver not overwritten.")

def child(array_col, value_col):
    return (model.select("book_id", F.explode(array_col).alias(value_col))
            .withColumn(value_col, clean(value_col))
            .filter(F.col(value_col).isNotNull()).dropDuplicates())
books = model.drop("authors", "categories", "identifiers")
authors = child("authors", "author_name")
categories = child("categories", "category")
print(f"input={input_count}, accepted={n}, rejected={r}, duplicates={duplicate_count}")
print(f"authors={authors.count()}, categories={categories.count()}")

# Full replacement of each dedicated folder; not a multi-table transaction.
for df, prefix in [(books, "silver/books/"), (authors, "silver/book_authors/"),
                   (categories, "silver/book_categories/"), (rejected, "rejected/books/")]:
    df.write.mode("overwrite").parquet(BASE + prefix)
    print("Wrote", BASE + prefix)

job.commit()
