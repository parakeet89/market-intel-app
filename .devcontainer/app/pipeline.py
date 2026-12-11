import os
import json
import time
from pprint import pprint
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
import matplotlib.pyplot as plt

import requests
from client import RestClient
from openai import OpenAI
import mysql.connector
from dotenv import load_dotenv
import config
from db import conn, cursor

# -------------------------------------
# Load config.py and connect to MySQL
# -------------------------------------

load_dotenv()


# -------------------------------------
# Pipeline functions
# -------------------------------------

def add_update_keywords(keywords_list):
    """Insert new keywords and associate them with topics."""

    # fetch existing topics and keywords from the database for the LLM
    cursor.execute("SELECT topic_name FROM _topics")
    existing_topics = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT keyword FROM _keywords")
    existing_keywords = [row[0] for row in cursor.fetchall()]

    new_keywords_list = []

    for keyword in keywords_list:

        # Check to see if it's in _keywords

        # if not in _keywords, call LLM to associate keyword with topic
        if keyword not in existing_keywords:

            keyword_prompt = f"""
            Associate this new keyword with the most relevant topic.

            New keyword: {keyword}
            Existing topics: {existing_topics}
            Existing keywords: {existing_keywords}

            Reuse an existing topic whenever appropriate. Suggest a new topic only if none of the existing topics fit.

            Return JSON:
            {{"keyword": "{keyword}", "topic_name": "topic name"}}
            """

            response = client.responses.create(model="gpt-4.1-mini", input=keyword_prompt, max_output_tokens=300, text={"format": {"type": "json_object"}})
            keyword_data = json.loads(response.output_text)

            # insert the keyword and associated topic into the database
            keyword = keyword_data["keyword"]
            topic_name = keyword_data["topic_name"]

            cursor.execute("SELECT topic_id FROM _topics WHERE topic_name = %s", (topic_name,))
            result = cursor.fetchone()

            if result:
                topic_id = result[0]
            else:
                cursor.execute("INSERT INTO _topics (topic_name) VALUES (%s)", (topic_name,))
                topic_id = cursor.lastrowid
                existing_topics.append(topic_name)

            cursor.execute("INSERT INTO _keywords (keyword, topic_id) VALUES (%s, %s)", (keyword, topic_id))
            conn.commit()

            existing_keywords.append(keyword)

        # include both new and existing keywords in the output
        new_keywords_list.append(keyword)

    return new_keywords_list


# -------------------------------------
# DataForSEO API - Amazon functions
# -------------------------------------

def get_amazon_data(keywords_list):
    endpoint_amazon = "https://api.dataforseo.com/v3/merchant/amazon/products/live/advanced"
    amazon_dfs = []
    errors = []

    cursor.execute("SELECT * FROM amazon LIMIT 0")
    fields_amazon = list(cursor.column_names)

    for keyword in keywords_list:
        
        print(f"Processing: {keyword}", flush=True)

        try:
            payload_amazon = [{"keyword": keyword, "location_code": 2840, "language_code": "en_US"}]
            response_amazon = requests.post(endpoint_amazon, auth=(login_amazon, password_amazon), json=payload_amazon, timeout=60)
            response_amazon.raise_for_status()
            data_amazon = response_amazon.json()

            if data_amazon["tasks"][0]["status_code"] != 20000:
                raise ValueError(data_amazon["tasks"][0]["status_message"])

            products_amazon = data_amazon["tasks"][0]["result"][0]["items"]
            amazon_df = pd.json_normalize([product for product in products_amazon if product.get("type") in ["amazon_serp", "amazon_paid"]]).rename(columns=lambda col: col.replace(".", "_")).reindex(columns=fields_amazon)
            amazon_df["keyword"] = keyword
            amazon_dfs.append(amazon_df)

        except Exception as e:
            errors.append({"keyword": keyword, "error": str(e)})
            print(f"Error: {keyword} — {e}")

    amazon_df = pd.concat(amazon_dfs, ignore_index=True) if amazon_dfs else pd.DataFrame(columns=fields_amazon + ["keyword"])
    errors_df = pd.DataFrame(errors, columns=["keyword", "error"])

    return amazon_df, errors_df


def insert_amazon_data(amazon_df):

    amazon_df = amazon_df.astype(object).where(pd.notna(amazon_df), None)

    try:
        # 'amazon' table
        sql = "INSERT INTO amazon (data_asin, title, bought_past_month, price_from, rating_value, rating_votes_count, is_amazon_choice, is_best_seller, type, url, image_url, date_first_available) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE data_asin = data_asin"

        values = []

        for index, row in amazon_df.iterrows():
            values.append((row["data_asin"], row["title"], row["bought_past_month"], row["price_from"], row["rating_value"], row["rating_votes_count"], row["is_amazon_choice"], row["is_best_seller"], row["type"], row["url"], row["image_url"], row["date_first_available"]))

        cursor.executemany(sql, values)

        # 'amazon_keywords' table
        sql = "INSERT INTO amazon_keywords (keyword, data_asin, rank_group, rank_absolute) VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE rank_group = VALUES(rank_group), rank_absolute = VALUES(rank_absolute)"

        values = []

        for index, row in amazon_df.iterrows():
            values.append((row["keyword"], row["data_asin"], row["rank_group"], row["rank_absolute"]))

        cursor.executemany(sql, values)

        conn.commit()
        print("Amazon data successfully inserted.")

    except Exception as e:
        conn.rollback()
        print(f"Error inserting Amazon data: {e}")


def batch_amazon_data(keywords_list, batch_size=50):

    amazon_dfs = []
    errors = []

    cursor.execute("SELECT * FROM amazon LIMIT 0")
    fields_amazon = list(cursor.column_names)

    cursor.execute("SELECT keyword FROM _keywords")
    stored_keywords = {row[0] for row in cursor.fetchall()}
    keywords_list = [keyword for keyword in keywords_list]

    print(f"Remaining keywords: {len(keywords_list)}", flush=True)

    total_batches = (len(keywords_list) + batch_size - 1) // batch_size

    for i in range(0, len(keywords_list), batch_size):

        batch = keywords_list[i:i + batch_size]

        print(f"\nProcessing batch {i // batch_size + 1}/{total_batches}", flush=True)

        amazon_df, amazon_errors_df = get_amazon_data(batch)

        amazon_dfs.append(amazon_df)
        errors.append(amazon_errors_df)

        if not amazon_df.empty:
            insert_amazon_data(amazon_df)

    amazon_df = pd.concat(amazon_dfs, ignore_index=True) if amazon_dfs else pd.DataFrame(columns=fields_amazon + ["keyword"])
    amazon_errors_df = pd.concat(errors, ignore_index=True) if errors else pd.DataFrame(columns=["keyword", "error"])

    return amazon_df, amazon_errors_df


def retry_amazon_errors(amazon_df, amazon_errors_df):
    failed_keywords = amazon_errors_df["keyword"].drop_duplicates().to_list()
    amazon_retry_df, amazon_errors_df = get_amazon_data(failed_keywords)
    amazon_df = pd.concat([amazon_df, amazon_retry_df], ignore_index=True)
    return amazon_df, amazon_errors_df


# -------------------------------------
# DataForSEO API - Google functions
# -------------------------------------

def get_google_data(keywords_list):

    endpoint_google = "https://api.dataforseo.com/v3/keywords_data/google_ads/search_volume/live"

    google_summary_dfs = []
    google_monthly_dfs = []
    errors = []

    cursor.execute("SELECT * FROM google_keyword_summary LIMIT 0")
    fields_google_summary = list(cursor.column_names)

    cursor.execute("SELECT * FROM google_keyword_monthly LIMIT 0")
    fields_google_monthly = list(cursor.column_names)

    # fields_google_summary = ["keyword", "competition", "competition_index", "search_volume", "low_top_of_page_bid", "high_top_of_page_bid", "cpc"]
    # fields_google_monthly = ["keyword", "year", "month", "search_volume"]

    try:
        payload_google = [{"keywords": keywords_list, "location_code": 2840, "language_code": "en", "date_from": "2024-11-01"}]
        response_google = requests.post(endpoint_google, auth=(login_google, password_google), json=payload_google, timeout=60)
        response_google.raise_for_status()
        data_google = response_google.json()

        if data_google["tasks"][0]["status_code"] != 20000:
            raise ValueError(data_google["tasks"][0]["status_message"])

        products_google = data_google["tasks"][0]["result"] or []

        # Google keyword summary
        google_summary_dfs.append(pd.json_normalize(products_google).reindex(columns=fields_google_summary))

        # Google monthly search volume
        for product in products_google:
            google_monthly_df = pd.json_normalize(product.get("monthly_searches") or []).reindex(columns=fields_google_monthly)
            google_monthly_df["keyword"] = product["keyword"]
            google_monthly_dfs.append(google_monthly_df)

        # Identify missing keywords
        returned_keywords = {product["keyword"] for product in products_google}

        for keyword in keywords_list:
            if keyword not in returned_keywords:
                errors.append({"keyword": keyword, "error": "Keyword not returned by API"})

    except Exception as e:
        errors = [{"keyword": keyword, "error": str(e)} for keyword in keywords_list]
        print(f"Error: {e}")

    google_summary_df = pd.concat(google_summary_dfs, ignore_index=True) if google_summary_dfs else pd.DataFrame(columns=fields_google_summary)
    google_monthly_df = pd.concat(google_monthly_dfs, ignore_index=True) if google_monthly_dfs else pd.DataFrame(columns=fields_google_monthly)    
    errors_df = pd.DataFrame(errors, columns=["keyword", "error"])

    return google_summary_df, google_monthly_df, errors_df


def insert_google_data(google_summary_df, google_monthly_df):

    google_summary_df = google_summary_df.astype(object).where(pd.notna(google_summary_df), None)
    google_monthly_df = google_monthly_df.astype(object).where(pd.notna(google_monthly_df), None)

    try:
        # 'google_keyword_summary' table
        sql = "INSERT INTO google_keyword_summary (keyword, competition, competition_index, search_volume, low_top_of_page_bid, high_top_of_page_bid, cpc) VALUES (%s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE competition = VALUES(competition), competition_index = VALUES(competition_index), search_volume = VALUES(search_volume), low_top_of_page_bid = VALUES(low_top_of_page_bid), high_top_of_page_bid = VALUES(high_top_of_page_bid), cpc = VALUES(cpc)"

        values = []

        for index, row in google_summary_df.iterrows():
            values.append((row["keyword"], row["competition"], row["competition_index"], row["search_volume"], row["low_top_of_page_bid"], row["high_top_of_page_bid"], row["cpc"]))

        cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

        # 'google_keyword_monthly' table
        sql = "INSERT INTO google_keyword_monthly (keyword, year, month, search_volume) VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE search_volume = VALUES(search_volume)"

        values = []

        for index, row in google_monthly_df.iterrows():
            values.append((row["keyword"], row["year"], row["month"], row["search_volume"]))

        cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

        conn.commit()
        print("Google data successfully inserted.")

    except Exception as e:
        conn.rollback()
        print(f"Error inserting Google data: {e}")
        raise

def process_google_data(keywords_list):
    try:
        google_summary_df, google_monthly_df, errors_df = get_google_data(keywords_list)

    except Exception as e:
        print(f"An error occurred at retrieval: {e}")
        return None, None, None

    try:
        insert_google_data(google_summary_df, google_monthly_df)
    except Exception as e:
        print(f"An error occurred at insertion: {e}")
        return None, None, None
    return google_summary_df, google_monthly_df, errors_df


# -------------------------------------
# ScrapeCreators Reddit API functions
# -------------------------------------

def get_reddit_data(keywords_list):

    endpoint_reddit = "https://api.scrapecreators.com/v1/reddit/search"
    headers_reddit = {"x-api-key": API_KEY}

    reddit_posts_dfs = []
    reddit_comments_dfs = []
    errors = []

    cursor.execute("SELECT * FROM reddit_posts LIMIT 0")
    fields_reddit_posts = list(cursor.column_names)

    cursor.execute("SELECT * FROM reddit_comments LIMIT 0")
    fields_reddit_comments = list(cursor.column_names)

    for keyword in keywords_list:
        print(f"Processing: {keyword}", flush=True)

        # Reddit posts
        try:
            post_res = requests.get(endpoint_reddit, headers=headers_reddit, params={"query": keyword, "filter": "posts", "sort": "top", "timeframe": "year"}, timeout=60)
            post_res.raise_for_status()
            post_data = post_res.json()
            post_data = json.loads(json.dumps(post_data, ensure_ascii=False).encode("utf-8", errors="replace").decode("utf-8"))

            reddit_posts_df = pd.json_normalize(post_data["posts"] or []).reindex(columns=fields_reddit_posts)
            reddit_posts_df["keyword"] = keyword
            reddit_posts_dfs.append(reddit_posts_df)

        except Exception as e:
            errors.append({"keyword": keyword, "type": "posts", "error": str(e)})
            print(f"Error: {keyword} — posts — {e}")

        # Reddit comments
        try:
            comment_res = requests.get(endpoint_reddit, headers=headers_reddit, params={"query": keyword, "filter": "comments", "sort": "new"}, timeout=60)
            comment_res.raise_for_status()
            comment_data = comment_res.json()
            comment_data = json.loads(json.dumps(comment_data, ensure_ascii=False).encode("utf-8", errors="replace").decode("utf-8"))

            reddit_comments_df = pd.json_normalize(comment_data["comments"] or []).rename(columns=lambda col: col.replace(".", "_")).reindex(columns=fields_reddit_comments)
            reddit_comments_df["keyword"] = keyword
            reddit_comments_dfs.append(reddit_comments_df)

        except Exception as e:
            errors.append({"keyword": keyword, "type": "comments", "error": str(e)})
            print(f"Error: {keyword} — comments — {e}")

    reddit_posts_df = pd.concat(reddit_posts_dfs, ignore_index=True) if reddit_posts_dfs else pd.DataFrame(columns=fields_reddit_posts + ["keyword"])
    reddit_comments_df = pd.concat(reddit_comments_dfs, ignore_index=True) if reddit_comments_dfs else pd.DataFrame(columns=fields_reddit_comments + ["keyword"])
    errors_df = pd.DataFrame(errors, columns=["keyword", "type", "error"])

    return reddit_posts_df, reddit_comments_df, errors_df


def insert_reddit_data(reddit_posts_df, reddit_comments_df):

    reddit_posts_df = reddit_posts_df.copy()
    reddit_comments_df = reddit_comments_df.copy()

    # Convert timestamps to MySQL-compatible datetime values
    reddit_posts_df["created_at_iso"] = pd.to_datetime(reddit_posts_df["created_at_iso"], format="mixed", errors="coerce", utc=True).dt.tz_localize(None)
    reddit_comments_df["created_at_iso"] = pd.to_datetime(reddit_comments_df["created_at_iso"], format="mixed", errors="coerce", utc=True).dt.tz_localize(None)
    reddit_comments_df["post_created_at_iso"] = pd.to_datetime(reddit_comments_df["post_created_at_iso"], format="mixed", errors="coerce", utc=True).dt.tz_localize(None)


    reddit_posts_df = reddit_posts_df.astype(object).where(pd.notna(reddit_posts_df), None)
    reddit_comments_df = reddit_comments_df.astype(object).where(pd.notna(reddit_comments_df), None)

    try:
        # 'reddit_posts' table
        sql = "INSERT INTO reddit_posts (post_id, created_at_iso, subreddit, title, selftext, ups, downs, score, num_comments, url) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE post_id = post_id"

        values = []

        for index, row in reddit_posts_df.iterrows():
            values.append((row["post_id"], row["created_at_iso"], row["subreddit"], row["title"], row["selftext"], row["ups"], row["downs"], row["score"], row["num_comments"], row["url"]))

        cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

        # 'reddit_posts_keywords' table
        sql = "INSERT INTO reddit_posts_keywords (keyword, post_id) VALUES (%s, %s) ON DUPLICATE KEY UPDATE post_id = post_id"

        values = []

        for index, row in reddit_posts_df.iterrows():
            values.append((row["keyword"], row["post_id"]))

        cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

        # 'reddit_comments' table
        sql = "INSERT INTO reddit_comments (id, post_id, created_at_iso, subreddit_name, body, votes, parent_comment_id, is_reply_to_comment, url, post_title, post_created_at_iso, post_votes, post_url) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE id = id"

        values = []

        for index, row in reddit_comments_df.iterrows():
            values.append((row["id"], row["post_id"], row["created_at_iso"], row["subreddit_name"], row["body"], row["votes"], row["parent_comment_id"], row["is_reply_to_comment"], row["url"], row["post_title"], row["post_created_at_iso"], row["post_votes"], row["post_url"]))

        cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

        # 'reddit_comments_keywords' table
        sql = "INSERT INTO reddit_comments_keywords (keyword, id) VALUES (%s, %s) ON DUPLICATE KEY UPDATE id = id"

        values = []

        for index, row in reddit_comments_df.iterrows():
            values.append((row["keyword"], row["id"]))

        cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

        conn.commit()
        print("Reddit data successfully inserted.")

    except Exception as e:
        conn.rollback()
        print(f"Error inserting Reddit data: {e}")


def process_reddit_data(keywords_list, batch_size=50):

    reddit_posts_dfs = []
    reddit_comments_dfs = []
    errors = []

    for i in range(0, len(keywords_list), batch_size):
        try:
            batch = keywords_list[i:i + batch_size]

            print(f"Processing Reddit batch {i // batch_size + 1}/{(len(keywords_list) + batch_size - 1) // batch_size}", flush=True)

            reddit_posts_df, reddit_comments_df, errors_df = get_reddit_data(batch)

            reddit_posts_dfs.append(reddit_posts_df)
            reddit_comments_dfs.append(reddit_comments_df)
            errors.append(errors_df)

            if not reddit_posts_df.empty or not reddit_comments_df.empty:
                insert_reddit_data(reddit_posts_df, reddit_comments_df)

        except Exception as e:
            print(f"An error occurred: {e}")
            return None, None, None

    reddit_posts_df = pd.concat(reddit_posts_dfs, ignore_index=True) if reddit_posts_dfs else pd.DataFrame()
    reddit_comments_df = pd.concat(reddit_comments_dfs, ignore_index=True) if reddit_comments_dfs else pd.DataFrame()
    errors_df = pd.concat(errors, ignore_index=True) if errors else pd.DataFrame(columns=["keyword", "error"])

    return reddit_posts_df, reddit_comments_df, errors_df


# -------------------------------------
# Fastmoss API - TikTok
# -------------------------------------

def get_tiktok_products_data(keywords_list):
    print("Starting get_tiktok_products_data...", flush=True)

    endpoint_tiktok_products = "https://openapi.fastmoss.com/product/v1/search"
    tiktok_products_dfs = []
    errors = []
    processed_keywords = []

    cursor.execute("SELECT * FROM tiktok_products LIMIT 0")
    fields_tiktok_products = list(cursor.column_names)

    # fields_tiktok_products = ["product_id", "title", "launch_time", "category.l1.name", "category.l2.name", "category.l3.name", "floor_price", "product_rating", "total_units_sold", "total_gmv", "yday_units_sold", "day7_units_sold", "day28_units_sold", "day90_units_sold", "day7_gmv", "day28_gmv", "day90_gmv", "creator_count", "video_count", "shop.seller_id", "shop.name", "shop.total_units_sold", "cover", "tiktok_url", "fastmoss_url"]

    keywords_list = [keyword for keyword in dict.fromkeys(keywords_list)]

    for i, keyword in enumerate(keywords_list, start=1):
        print(f"[{i}/{len(keywords_list)}] Processing: {keyword}", flush=True)

        data_tiktok_products = None

        try:
            payload_tiktok_products = {"keywords": keyword, "filter": {"region": "US"}, "page": 1, "pagesize": 10}
            response_tiktok_products = requests.post(endpoint_tiktok_products, headers=headers_tiktok, json=payload_tiktok_products, timeout=60)
            response_tiktok_products.raise_for_status()
            data_tiktok_products = response_tiktok_products.json()

            # Validate response structure
            if not isinstance(data_tiktok_products, dict):
                raise ValueError(f"Unexpected API response: {data_tiktok_products}")

            # Check for API-level errors
            if data_tiktok_products.get("code") != 0:
                raise ValueError(f"API error: {data_tiktok_products}")

            data = data_tiktok_products.get("data")

            # Handle successful responses with no products
            if data == []:
                print(f"No products found: {keyword}", flush=True)
                processed_keywords.append(keyword)
                continue
            
            if not isinstance(data, dict):
                raise ValueError(f"Unexpected API data: {data_tiktok_products}")

            products_tiktok = data.get("list")

            if not isinstance(products_tiktok, list):
                raise ValueError(f"Unexpected product list: {data_tiktok_products}")

            if not products_tiktok:
                print(f"No products found: {keyword}", flush=True)
                processed_keywords.append(keyword)
                continue

            tiktok_products_df = pd.json_normalize(products_tiktok).rename(columns=lambda col: col.replace(".", "_")).reindex(columns=fields_tiktok_products)
            tiktok_products_df["keyword"] = keyword
            tiktok_products_dfs.append(tiktok_products_df)

            # Convert timestamp from bigint timestamp to datetime(3) compatible format
            if "launch_time" in tiktok_products_df.columns:
                ts = pd.to_numeric(tiktok_products_df["launch_time"], errors="coerce")
                is_seconds = ts < 10**11
                dt_seconds = pd.to_datetime(ts.where(is_seconds), unit="s", errors="coerce")
                dt_milliseconds = pd.to_datetime(ts.where(~is_seconds), unit="ms", errors="coerce")
                tiktok_products_df["launch_time"] = dt_seconds.combine_first(dt_milliseconds)
                tiktok_products_df["launch_time"] = pd.to_datetime(tiktok_products_df["launch_time"], utc=True).dt.tz_localize(None)

            processed_keywords.append(keyword)
            print(f"Processed keyword: {keyword}", flush=True)

        except Exception as e:
            errors.append({"keyword": keyword, "error": str(e)})
            print(f"Error: {keyword} — {e}", flush=True)
            continue

    tiktok_products_df = pd.concat(tiktok_products_dfs, ignore_index=True) if tiktok_products_dfs else pd.DataFrame(columns=fields_tiktok_products + ["keyword"])
    errors_df = pd.DataFrame(errors, columns=["keyword", "error"])

    return tiktok_products_df, errors_df, processed_keywords


def batch_tiktok_products_data(keywords_list, batch_size=20):
    print("Starting batch_tiktok_products_data...", flush=True)

    keywords_list = list(dict.fromkeys(keywords_list))
    all_errors = []
    total = len(keywords_list)
    total_batches = (total + batch_size - 1) // batch_size
    all_product_ids = []

    for i in range(0, total, batch_size):
        batch = keywords_list[i:i + batch_size]
        batch_number = i // batch_size + 1

        print(f"\nBatch {batch_number}/{total_batches} | Keywords {i + 1}-{min(i + batch_size, total)} of {total}", flush=True)

        tiktok_products_df, errors_df, processed_keywords = get_tiktok_products_data(batch)
        all_errors.append(errors_df)
        all_product_ids.extend(tiktok_products_df["product_id"].dropna().astype(str).tolist())

        insert_tiktok_data(tiktok_products_df=tiktok_products_df, processed_keywords=processed_keywords)

        print(f"Batch {batch_number}/{total_batches} complete | Overall progress: {min(i + batch_size, total)}/{total} ({min(i + batch_size, total)/total:.1%})", flush=True)

    all_errors_df = pd.concat(all_errors, ignore_index=True) if all_errors else pd.DataFrame(columns=["keyword", "error"])
    product_ids = list(dict.fromkeys(all_product_ids))

    print(f"\nAll product batches complete. Total errors: {len(all_errors_df)}", flush=True)

    return all_errors_df, product_ids


def get_tiktok_reviews_data(product_ids):
    print("Starting get_tiktok_reviews_data...", flush=True)

    endpoint_tiktok_reviews = "https://openapi.fastmoss.com/product/v1/reviewList"
    tiktok_reviews_dfs = []
    errors = []
    processed_product_ids = []

    product_ids = list(dict.fromkeys(str(product_id) for product_id in product_ids))

    cursor.execute("SELECT * FROM tiktok_reviews LIMIT 0")
    fields_tiktok_reviews = list(cursor.column_names)

    total = len(product_ids)

    for i, product_id in enumerate(product_ids, start=1):
        print(f"Processing {i}/{total} ({i/total:.1%}): {product_id}", flush=True)

        try:
            payload_tiktok_reviews = {"filter": {"product_id": product_id}, "page": 1, "pagesize": 10}
            response_tiktok_reviews = requests.post(endpoint_tiktok_reviews, headers=headers_tiktok, json=payload_tiktok_reviews, timeout=20)
            response_tiktok_reviews.raise_for_status()
            data_tiktok_reviews = response_tiktok_reviews.json()

            # Validate API response
            if not isinstance(data_tiktok_reviews, dict):
                raise ValueError(f"Unexpected API response: {data_tiktok_reviews}")

            if data_tiktok_reviews.get("code") != 0:
                raise ValueError(f"API error: {data_tiktok_reviews}")

            data = data_tiktok_reviews.get("data")

            # Handle successful responses with no reviews
            if data == []:
                print(f"No reviews found: {product_id}", flush=True)
                processed_product_ids.append(product_id)
                continue

            if not isinstance(data, dict):
                raise ValueError(f"Unexpected API data: {data_tiktok_reviews}")

            reviews_tiktok = data.get("list")

            if not isinstance(reviews_tiktok, list):
                raise ValueError(f"Unexpected review list: {data_tiktok_reviews}")

            if not reviews_tiktok:
                print(f"No reviews found: {product_id}", flush=True)
                processed_product_ids.append(product_id)
                continue

            # Collect reviews
            tiktok_reviews_df = pd.json_normalize(reviews_tiktok).reindex(columns=fields_tiktok_reviews)
            tiktok_reviews_df["product_id"] = product_id
            tiktok_reviews_dfs.append(tiktok_reviews_df)
            processed_product_ids.append(product_id)

            # Convert create_time from bigint timestamp to datetime(3) compatible format
            if "create_time" in tiktok_reviews_df.columns:
                ts = pd.to_numeric(tiktok_reviews_df["create_time"], errors="coerce")
                is_seconds = ts < 10**11
                dt_seconds = pd.to_datetime(ts.where(is_seconds), unit="s", errors="coerce")
                dt_milliseconds = pd.to_datetime(ts.where(~is_seconds), unit="ms", errors="coerce")
                tiktok_reviews_df["create_time"] = dt_seconds.combine_first(dt_milliseconds)
                tiktok_reviews_df["create_time"] = pd.to_datetime(tiktok_reviews_df["create_time"], utc=True).dt.tz_localize(None)
                
        except Exception as e:
            errors.append({"product_id": product_id, "error": str(e)})
            print(f"Error: {product_id} — {e}", flush=True)
            continue

    tiktok_reviews_df = pd.concat(tiktok_reviews_dfs, ignore_index=True) if tiktok_reviews_dfs else pd.DataFrame(columns=fields_tiktok_reviews + ["product_id"])
    errors_df = pd.DataFrame(errors, columns=["product_id", "error"])

    print(f"Finished processing {total} product IDs.", flush=True)
    print(f"Successfully processed: {len(processed_product_ids)}", flush=True)
    print(f"Review records collected: {len(tiktok_reviews_df)}", flush=True)
    print(f"Errors: {len(errors_df)}", flush=True)

    return tiktok_reviews_df, errors_df, processed_product_ids


def batch_tiktok_reviews_data(product_ids, batch_size=20):
    print("Starting batch_tiktok_reviews_data...", flush=True)

    product_ids = list(dict.fromkeys(str(product_id) for product_id in product_ids))
    all_errors = []
    total = len(product_ids)
    total_batches = (total + batch_size - 1) // batch_size

    for i in range(0, total, batch_size):
        batch = product_ids[i:i + batch_size]
        batch_number = i // batch_size + 1

        print(f"\nBatch {batch_number}/{total_batches} | Product IDs {i + 1}-{min(i + batch_size, total)} of {total}", flush=True)

        tiktok_reviews_df, errors_df, processed_review_ids = get_tiktok_reviews_data(batch)
        all_errors.append(errors_df)

        insert_tiktok_data(tiktok_reviews_df=tiktok_reviews_df, processed_review_ids=processed_review_ids)

        print(f"Batch {batch_number}/{total_batches} complete | Overall progress: {min(i + batch_size, total)}/{total} ({min(i + batch_size, total)/total:.1%})", flush=True)

    all_errors_df = pd.concat(all_errors, ignore_index=True) if all_errors else pd.DataFrame(columns=["product_id", "error"])

    print(f"\nAll review batches complete. Total errors: {len(all_errors_df)}", flush=True)

    return all_errors_df


def get_tiktok_videos_data(product_ids):
    print("Starting get_tiktok_videos_data...", flush=True)

    endpoint_tiktok_videos = "https://openapi.fastmoss.com/product/v1/videoList"
    tiktok_videos_dfs = []
    errors = []
    processed_product_ids = []

    cursor.execute("SELECT * FROM tiktok_videos LIMIT 0")
    fields_tiktok_videos = list(cursor.column_names)

    product_ids = list(dict.fromkeys(str(product_id) for product_id in product_ids))
    total = len(product_ids)

    for i, product_id in enumerate(product_ids, start=1):
        print(f"Processing {i}/{total} ({i/total:.1%}): {product_id}", flush=True)

        try:
            payload_tiktok_videos = {"filter": {"product_id": product_id}, "page": 1, "pagesize": 10}
            response_tiktok_videos = requests.post(endpoint_tiktok_videos, headers=headers_tiktok, json=payload_tiktok_videos, timeout=60)
            response_tiktok_videos.raise_for_status()
            data_tiktok_videos = response_tiktok_videos.json()

            # Validate API response
            if not isinstance(data_tiktok_videos, dict):
                raise ValueError(f"Unexpected API response: {data_tiktok_videos}")

            if data_tiktok_videos.get("code") != 0:
                raise ValueError(f"API error: {data_tiktok_videos}")

            data = data_tiktok_videos.get("data")

            # Handle successful responses with no videos
            if data == []:
                print(f"No videos found: {product_id}", flush=True)
                processed_product_ids.append(product_id)
                continue

            if not isinstance(data, dict):
                raise ValueError(f"Unexpected API data: {data_tiktok_videos}")

            videos_tiktok = data.get("list")

            if not isinstance(videos_tiktok, list):
                raise ValueError(f"Unexpected video list: {data_tiktok_videos}")

            if not videos_tiktok:
                print(f"No videos found: {product_id}", flush=True)
                processed_product_ids.append(product_id)
                continue

            # Collect videos
            tiktok_videos_df = pd.json_normalize(videos_tiktok).rename(columns=lambda col: col.replace(".", "_")).reindex(columns=fields_tiktok_videos)
            tiktok_videos_df["product_id"] = product_id
            tiktok_videos_dfs.append(tiktok_videos_df)

            # Convert timestamp from bigint timestamp to datetime(3) compatible format
            if "video_create_time" in tiktok_videos_df.columns:
                ts = pd.to_numeric(tiktok_videos_df["video_create_time"], errors="coerce")
                is_seconds = ts < 10**11
                dt_seconds = pd.to_datetime(ts.where(is_seconds), unit="s", errors="coerce")
                dt_milliseconds = pd.to_datetime(ts.where(~is_seconds), unit="ms", errors="coerce")
                tiktok_videos_df["video_create_time"] = dt_seconds.combine_first(dt_milliseconds)
                tiktok_videos_df["video_create_time"] = pd.to_datetime(tiktok_videos_df["video_create_time"], utc=True).dt.tz_localize(None)

            processed_product_ids.append(product_id)

        except Exception as e:
            errors.append({"product_id": product_id, "error": str(e)})
            print(f"Error: {product_id} — {e}", flush=True)
            continue

    tiktok_videos_df = pd.concat(tiktok_videos_dfs, ignore_index=True) if tiktok_videos_dfs else pd.DataFrame(columns=fields_tiktok_videos + ["product_id"])
    errors_df = pd.DataFrame(errors, columns=["product_id", "error"])

    print(f"Finished processing {total} product IDs.", flush=True)
    print(f"Successfully processed: {len(processed_product_ids)}", flush=True)
    print(f"Video records collected: {len(tiktok_videos_df)}", flush=True)
    print(f"Errors: {len(errors_df)}", flush=True)

    return tiktok_videos_df, errors_df, processed_product_ids


def batch_tiktok_videos_data(product_ids, batch_size=20):
    print("Starting batch_tiktok_videos_data...", flush=True)

    product_ids = list(dict.fromkeys(str(product_id) for product_id in product_ids))
    all_errors = []
    total = len(product_ids)
    total_batches = (total + batch_size - 1) // batch_size

    for i in range(0, total, batch_size):
        batch = product_ids[i:i + batch_size]
        batch_number = i // batch_size + 1

        print(f"\nBatch {batch_number}/{total_batches} | Product IDs {i + 1}-{min(i + batch_size, total)} of {total}", flush=True)

        tiktok_videos_df, errors_df, processed_video_ids = get_tiktok_videos_data(batch)
        all_errors.append(errors_df)

        insert_tiktok_data(tiktok_videos_df=tiktok_videos_df, processed_video_ids=processed_video_ids)

        print(f"Batch {batch_number}/{total_batches} complete | Overall progress: {min(i + batch_size, total)}/{total} ({min(i + batch_size, total)/total:.1%})", flush=True)

    all_errors_df = pd.concat(all_errors, ignore_index=True) if all_errors else pd.DataFrame(columns=["product_id", "error"])
    print(f"\nAll video batches complete. Total errors: {len(all_errors_df)}", flush=True)

    return all_errors_df


def insert_tiktok_data(tiktok_products_df=None, tiktok_reviews_df=None, tiktok_videos_df=None, processed_keywords=None, processed_review_ids=None, processed_video_ids=None):

    print("Starting insert_tiktok_data...", flush=True)

    try:
        # 'tiktok_products' table
        if tiktok_products_df is not None and not tiktok_products_df.empty:

            tiktok_products_df = tiktok_products_df.astype(object).where(pd.notna(tiktok_products_df), None)

            sql = "INSERT INTO tiktok_products (product_id, title, launch_time, category_l1_name, category_l2_name, category_l3_name, floor_price, product_rating, total_units_sold, total_gmv, yday_units_sold, day7_units_sold, day28_units_sold, day90_units_sold, day7_gmv, day28_gmv, day90_gmv, creator_count, video_count, shop_seller_id, shop_name, shop_total_units_sold, cover, tiktok_url, fastmoss_url) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE product_id = product_id"

            values = []

            for index, row in tiktok_products_df.iterrows():
                values.append((row["product_id"], row["title"], row["launch_time"], row["category_l1_name"], row["category_l2_name"], row["category_l3_name"], row["floor_price"], row["product_rating"], row["total_units_sold"], row["total_gmv"], row["yday_units_sold"], row["day7_units_sold"], row["day28_units_sold"], row["day90_units_sold"], row["day7_gmv"], row["day28_gmv"], row["day90_gmv"], row["creator_count"], row["video_count"], row["shop_seller_id"], row["shop_name"], row["shop_total_units_sold"], row["cover"], row["tiktok_url"], row["fastmoss_url"]))

            cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

            print(f"Product records submitted: {len(values)}", flush=True)

            # 'tiktok_products_keywords' table
            sql = "INSERT INTO tiktok_products_keywords (keyword, product_id) VALUES (%s, %s) ON DUPLICATE KEY UPDATE product_id = product_id"

            values = []

            for index, row in tiktok_products_df.iterrows():
                values.append((row["keyword"], row["product_id"]))

            cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

            print(f"Product-keyword associations submitted: {len(values)}", flush=True)

        # 'tiktok_reviews' table
        if tiktok_reviews_df is not None and not tiktok_reviews_df.empty:

            tiktok_reviews_df = tiktok_reviews_df.astype(object).where(pd.notna(tiktok_reviews_df), None)

            sql = "INSERT INTO tiktok_reviews (review_id, sku_id, sku_specification, create_time, rating, content, product_id) VALUES (%s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE review_id = review_id"

            values = []

            for index, row in tiktok_reviews_df.iterrows():
                values.append((row["review_id"], row["sku_id"], row["sku_specification"], row["create_time"], row["rating"], row["content"], row["product_id"]))

            cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

            print(f"Review records submitted: {len(values)}", flush=True)

        # 'tiktok_videos' table
        if tiktok_videos_df is not None and not tiktok_videos_df.empty:

            tiktok_videos_df = tiktok_videos_df.astype(object).where(pd.notna(tiktok_videos_df), None)

            sql = "INSERT INTO tiktok_videos (video_id, product_id, seller_id, video_uid, video_create_time, video_video_desc, video_duration, is_ad, play_count, comment_count, digg_count, share_count, units_sold, gmv, day7_units_sold, day28_units_sold, day90_units_sold, day7_gmv, day28_gmv, day90_gmv, video_cover, video_tiktok_url) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE video_id = video_id"

            values = []

            for index, row in tiktok_videos_df.iterrows():
                values.append((row["video_id"], row["product_id"], row["seller_id"], row["video_uid"], row["video_create_time"], row["video_video_desc"], row["video_duration"], row["is_ad"], row["play_count"], row["comment_count"], row["digg_count"], row["share_count"], row["units_sold"], row["gmv"], row["day7_units_sold"], row["day28_units_sold"], row["day90_units_sold"], row["day7_gmv"], row["day28_gmv"], row["day90_gmv"], row["video_cover"], row["video_tiktok_url"]))

            cursor.executemany(sql, [tuple(None if pd.isna(v) else v for v in row) for row in values])

            print(f"Video records submitted: {len(values)}", flush=True)

        conn.commit()
        print("TikTok data successfully inserted.", flush=True)

    except Exception as e:
        conn.rollback()
        print(f"Error inserting TikTok data: {e}", flush=True)
        raise


# -------------------------------------
# Run pipeline end to end
# -------------------------------------

def run_pipeline(new_keywords):
    new_keywords = add_update_keywords(new_keywords)
    batch_amazon_data(new_keywords)
    process_google_data(new_keywords)
    process_reddit_data(new_keywords)
    all_errors_df, product_ids = batch_tiktok_products_data(new_keywords)
    batch_tiktok_reviews_data(product_ids)
    batch_tiktok_videos_data(product_ids)
    print('Status: Completed latest update')


# End of pipeline.py