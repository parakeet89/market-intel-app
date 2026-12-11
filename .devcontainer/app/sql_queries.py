# ============================================================
# How big is the actual revenue opportunity on Amazon right now?
# ============================================================

query_1 = """
SELECT 
    title, 
    bought_past_month,
    price_from,
    bought_past_month * price_from AS monthly_revenue,
    bought_past_month * price_from - (.33*price_from*bought_past_month + .33*price_from*bought_past_month) AS est_monthly_profit,
    price_from - (.33*price_from + .33*price_from) AS est_profit_margin_per_unit
FROM amazon
JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s
ORDER BY monthly_revenue, bought_past_month DESC;
"""

# ============================================================
# query_2: Google search interest over time (return time series chart)
# ============================================================

query_2 = """
SELECT * from google_keyword_monthly
WHERE keyword = %s
ORDER BY year, month;
"""

# ============================================================
# query_28: Google search interest over time (return time series chart) (all keywords within a topic)
# ============================================================

query_28 = """
SELECT * from google_keyword_monthly
WHERE keyword IN (SELECT keyword FROM _keywords WHERE topic_id = (SELECT topic_id FROM _keywords WHERE keyword = %s))
ORDER BY year, month;
"""



# ============================================================
# Return top 10 Reddit posts and comments mentioning the keyword
# ============================================================

query_3 = """
SELECT
    keyword,
    'Post' AS content_type,
    rp.subreddit,
    rp.title,
    rp.selftext AS content,
    rp.score,
    rp.url
FROM reddit_posts rp
JOIN reddit_posts_keywords rpk ON rp.post_id = rpk.post_id
JOIN relevant_subreddits rs ON rp.subreddit = rs.subreddit
WHERE rpk.keyword = %s

UNION ALL

SELECT
    keyword,
    'Comment' AS content_type,
    rc.subreddit_name AS subreddit,
    rc.post_title AS title,
    rc.body AS content,
    rc.votes AS score,
    rc.url
FROM reddit_comments rc
JOIN reddit_comments_keywords rck ON rc.id = rck.id
JOIN relevant_subreddits rs ON rc.subreddit_name = rs.subreddit
WHERE rck.keyword = %s

ORDER BY score DESC
LIMIT 10;
"""


# ============================================================
# Return most mentioned subreddits for the keyword
# ============================================================

query_4 = """
SELECT rpk.keyword, rp.subreddit, COUNT(*) AS mention_count
FROM reddit_posts rp
JOIN reddit_posts_keywords rpk ON rp.post_id = rpk.post_id
WHERE rpk.keyword = %s
GROUP BY rpk.keyword, rp.subreddit
ORDER BY mention_count DESC
LIMIT 5;
"""


# ============================================================
# TikTok: Total video views, likes, comments
# ============================================================

query_5 = """
SELECT tpk.keyword,
    SUM(tv.play_count) AS total_views,
    SUM(tv.digg_count) AS total_likes,
    SUM(tv.comment_count) AS total_comments
FROM tiktok_videos tv
JOIN tiktok_products_keywords tpk ON tv.product_id = tpk.product_id
WHERE tpk.keyword = %s
GROUP BY tpk.keyword;
"""


# ============================================================
# TikTok: Compare the keyword to other keywords in the same topic
# ============================================================

query_6 = """
SELECT
    k.keyword, 
    COUNT(DISTINCT tv.video_id) AS total_unique_videos,
    SUM(tv.play_count) AS total_views,
    SUM(tv.digg_count) AS total_likes,
    SUM(tv.comment_count) AS total_comments,
    SUM(tv.share_count) AS total_shares,
    ROUND(AVG(tv.play_count), 0) AS avg_views_per_video,
    ROUND(SUM(tv.digg_count) / SUM(tv.play_count) * 100, 2) AS like_rate,
    ROUND(SUM(tv.share_count) / SUM(tv.play_count) * 100, 2) AS share_rate
FROM _keywords k
LEFT JOIN tiktok_products_keywords tpk ON k.keyword = tpk.keyword
LEFT JOIN tiktok_videos tv ON tpk.product_id = tv.product_id
WHERE k.topic_id = (
    SELECT topic_id
    FROM _keywords
    WHERE keyword = %s
)
GROUP BY k.keyword
ORDER BY total_unique_videos DESC;
"""


# ============================================================
# TikTok: What people are actually saying (high-rated reviews)
# ============================================================

query_7 = """
SELECT p.title, r.rating, r.content
FROM tiktok_reviews r
JOIN tiktok_products p ON r.product_id = p.product_id
JOIN tiktok_products_keywords tpk ON p.product_id = tpk.product_id
WHERE tpk.keyword = %s
AND r.rating IN (5, 4)
AND r.content IS NOT NULL
AND TRIM(r.content) != ''; -- Filter out empty comments for high ratings
"""


# ============================================================
# TikTok: What people are actually saying (low-rated reviews)
# ============================================================

query_8 = """
SELECT p.title, r.rating, r.content
FROM tiktok_reviews r
JOIN tiktok_products p ON r.product_id = p.product_id
JOIN tiktok_products_keywords tpk ON p.product_id = tpk.product_id
WHERE tpk.keyword = %s
AND r.rating IN (1, 2)
AND r.content IS NOT NULL
AND TRIM(r.content) != '';
"""


# ============================================================
# CROSS PLATFORM TIME SERIES
# ============================================================

query_9 = """
WITH reddit_posts_monthly AS (
    SELECT YEAR(rp.created_at_iso) AS year,
        MONTH(rp.created_at_iso) AS month,
        COUNT(DISTINCT rp.post_id) AS total_posts
    FROM reddit_posts rp
    JOIN reddit_posts_keywords rpk ON rp.post_id = rpk.post_id
    WHERE rpk.keyword = %s
    GROUP BY year, month
),
reddit_comments_monthly AS (
    SELECT YEAR(rc.created_at_iso) AS year,
        MONTH(rc.created_at_iso) AS month,
        COUNT(DISTINCT rc.id) AS total_comments
    FROM reddit_comments rc
    JOIN reddit_comments_keywords rck ON rc.id = rck.id
    WHERE rck.keyword = %s
    GROUP BY year, month
),
tiktok_monthly AS (
    SELECT YEAR(FROM_UNIXTIME(tv.video_create_time)) AS year,
        MONTH(FROM_UNIXTIME(tv.video_create_time)) AS month,
        SUM(tv.digg_count) AS total_likes,
        SUM(tv.comment_count) AS total_comments
    FROM tiktok_videos tv
    JOIN tiktok_products_keywords tpk ON tv.product_id = tpk.product_id
    WHERE tpk.keyword = %s
    GROUP BY year, month
)
SELECT g.keyword,
    g.year,
    g.month,
    g.search_volume AS google_search_volume,
    COALESCE(rp.total_posts, 0) AS reddit_posts,
    COALESCE(rc.total_comments, 0) AS reddit_comments,
    COALESCE(rp.total_posts, 0) + COALESCE(rc.total_comments, 0) AS reddit_engagement,
    COALESCE(t.total_likes, 0) AS tiktok_likes,
    COALESCE(t.total_comments, 0) AS tiktok_comments,
    COALESCE(t.total_likes, 0) + COALESCE(t.total_comments, 0) AS tiktok_engagement
FROM google_keyword_monthly g
LEFT JOIN reddit_posts_monthly rp ON g.year = rp.year AND g.month = rp.month
LEFT JOIN reddit_comments_monthly rc ON g.year = rc.year AND g.month = rc.month
LEFT JOIN tiktok_monthly t ON g.year = t.year AND g.month = t.month
WHERE g.keyword = %s
ORDER BY g.year, g.month;
"""


# ============================================================
# query_10: Return a list of all unique Amazon products for the keyword
# ============================================================

query_10 = """
SELECT DISTINCT a.*
FROM amazon a
JOIN amazon_keywords ak ON a.data_asin = ak.data_asin
WHERE ak.keyword = %s
ORDER BY a.bought_past_month DESC;
"""

manual_keywords = ['konjac rice', 'hearts of palm pasta', 'edamame pasta', 'low carb pasta', 'low calorie tortillas', 'high protein wraps', 'low carb pizza crust', 'low calorie ramen', 'low carb ramen', 'protein ramen', 'protein buldak noodles', 'high protein instant noodles', 'low calorie sauces', 'zero sugar sauces', 'low calorie salad dressing', 'low calorie mayonnaise', 'sugar free syrup', 'low calorie coffee creamer', 'powdered peanut butter', 'cauliflower rice', 'protein ice cream', 'low calorie ice cream', 'protein pudding', 'protein cookie dough', 'high protein brownies', 'protein pancake mix', 'protein cereal', 'protein chips', 'protein popcorn', 'sugar free chocolate', 'high protein oatmeal', 'energy gum', 'caffeine gum', 'caffeine mints', 'nootropic candy', 'nootropic gummies', 'focus gummies', 'energy chews', 'l-theanine gummies', 'functional chocolate', 'creatine gummies', 'electrolyte gummies', 'prebiotic gummies', 'prebiotic soda', 'protein soda', 'fiber soda', 'collagen drinks', 'adaptogen gummies', 'korean skincare device', 'microcurrent facial device', 'led face mask', 'radiofrequency facial device', 'electroporation facial device', 'korean face massager', 'pdrn serum', 'spicule serum', 'exosome serum', 'retinal serum', 'ectoin serum', 'peptide serum', 'glutathione serum', 'volufiline serum', 'korean toner pads', 'pdrn toner pads', 'collagen wrapping mask', 'hydrogel face mask', 'korean multi balm', 'collagen multi balm stick', 'face plumping stick', 'under eye plumping stick', 'lip sleeping mask', 'caffeine eye serum', 'under eye cooling mask', 'barrier mist', 'sebum control pads', 'beef tallow moisturizer', 'minoxidil scalp spray', 'minoxidil roll on', 'redensyl hair serum', 'copper peptide hair serum', 'hair growth serum', 'scalp cooling roll on', 'red light hair growth device', 'korean scalp treatment', 'batana oil hair growth', 'deoxyribose', 'liquid protein', 'water flosser', 'nasal strips', 'compression socks', 'posture corrector', 'sleep mask', 'teeth whitening pen']

# ============================================================
# Does social media popularity translate into Amazon sales?
# ============================================================

query_11 = """
WITH video_stats AS (
    SELECT
        product_id,
        COUNT(DISTINCT video_id) AS total_videos,
        SUM(play_count) AS total_views,
        SUM(digg_count) AS total_likes,
        SUM(comment_count) AS total_comments,
        SUM(share_count) AS total_shares
    FROM tiktok_videos
    GROUP BY product_id
)
SELECT
    t.shop_name,
    COUNT(DISTINCT t.product_id) AS total_products,
    SUM(t.day28_units_sold) AS monthly_units_sold,
    SUM(t.floor_price * t.day28_units_sold) AS monthly_revenue,
    SUM(v.total_videos) AS total_videos,
    SUM(v.total_views) AS total_views,
    SUM(v.total_likes) AS total_likes,
    SUM(v.total_comments) AS total_comments,
    SUM(v.total_shares) AS total_shares
FROM tiktok_products t
JOIN video_stats v ON t.product_id = v.product_id
WHERE t.shop_name IS NOT NULL
GROUP BY t.shop_name
ORDER BY monthly_revenue DESC;
"""

# ============================================================
# Determine right price for a product based on similar products with same keyword (Overview)
# ============================================================

query_12 = """
SELECT 
    ROUND(AVG(price_from), 2) AS avg_price,
    ROUND(MAX(price_from), 2) AS max_price,
    ROUND(MIN(price_from), 2) AS min_price,
    AVG(bought_past_month) AS avg_units_sold,
    MAX(bought_past_month) AS max_units_sold,
    MIN(bought_past_month) AS min_units_sold
FROM amazon
JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s;
"""


# ============================================================
# Count # of reviews per product (Competition)
# ============================================================

query_13 = """
WITH amazon_cte AS (
SELECT
    *,
    CASE WHEN rating_votes_count IS NULL AND rating_value IS NULL THEN COALESCE(rating_votes_count, 0)
    ELSE rating_votes_count
    END AS rating_votes_count_cleaned
FROM amazon)

SELECT
    ROUND(avg(rating_votes_count_cleaned), 0) AS avg_num_reviews,
    ROUND(min(rating_votes_count_cleaned), 0) AS min_num_reviews,
    ROUND(max(rating_votes_count_cleaned), 0) AS max_num_reviews,
    ROUND(avg(rating_value), 1) AS avg_rating,
    ROUND(min(rating_value), 1) AS min_rating,
    ROUND(max(rating_value), 1) AS max_rating
FROM amazon_cte
JOIN amazon_keywords ON amazon_cte.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s
ORDER BY rating_votes_count DESC, rating_value DESC;
"""

# ============================================================
# Calculate market share by product (Amazon)
# ============================================================

query_14 = """
WITH amazon_market_share_cte AS
(
    SELECT 
        amazon.data_asin,
        amazon.title,
        amazon.bought_past_month,
        amazon.price_from,
        AVG(amazon.bought_past_month) OVER() AS avg_units_sold,
        COUNT(amazon.data_asin) OVER() AS num_products,
        SUM(amazon.bought_past_month) OVER() AS total_units_sold,
        SUM(amazon.price_from * amazon.bought_past_month) OVER() AS total_revenue
    FROM amazon
    JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
    WHERE amazon_keywords.keyword = %s
)

SELECT 
    data_asin,
    title,
    bought_past_month AS units_sold_past_month,
    ROUND((bought_past_month / total_units_sold) * 100, 0) AS pct_market_share,
    ROUND((price_from * bought_past_month / total_revenue) * 100, 2) AS pct_revenue_share,
    num_products,
    total_units_sold
FROM amazon_market_share_cte
ORDER BY pct_market_share DESC;
"""



# ============================================================
# Calculate market share and revenue share by brand inference
# ============================================================

query_15 = """
WITH amazon_cte AS (
SELECT
    amazon.data_asin,
    title,
    LOWER(TRIM(SUBSTRING_INDEX(title, ' ', 1))) AS brand_inference,
    bought_past_month,
    price_from,
    bought_past_month * price_from AS revenue_by_product,
    SUM(bought_past_month * price_from) OVER() AS total_revenue,
    SUM(bought_past_month) OVER() AS total_units_sold,
    COUNT(amazon.data_asin) OVER() AS total_num_brands
FROM amazon
JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s
)
SELECT
    CONCAT(UPPER(LEFT(brand_inference, 1)), SUBSTRING(brand_inference, 2)) AS brand_inference,
    SUM(bought_past_month) AS units_sold_by_brand,
    ROUND(AVG(price_from), 2) AS brand_avg_price,
    ROUND((sum(bought_past_month) / AVG(total_units_sold)) * 100, 2) AS pct_market_share_by_brand,
    SUM(revenue_by_product) AS revenue_by_brand,
    ROUND((sum(revenue_by_product) / AVG(total_revenue))*100, 2) AS pct_revenue_share_by_brand,
    AVG(total_revenue) AS total_revenue_for_keyword,
    COUNT(data_asin) AS num_products_by_brand,
    ROUND(AVG(total_num_brands), 0) AS total_num_brands
FROM amazon_cte
GROUP BY brand_inference
ORDER BY pct_market_share_by_brand DESC, brand_inference ASC;
"""


# ============================================================
# Metrics by Amazon keyword within topic
# ============================================================

query_16 = """
WITH cte AS (
SELECT 
    amazon.data_asin,
    _keywords.keyword,
    _topics.topic_name,
    amazon.price_from,
    amazon.bought_past_month,
    price_from * bought_past_month AS revenue,
    amazon.rating_votes_count
FROM amazon
JOIN amazon_keywords ON amazon_keywords.data_asin = amazon.data_asin
JOIN _keywords ON _keywords.keyword = amazon_keywords.keyword
JOIN _topics ON _topics.topic_id = _keywords.topic_id
WHERE _keywords.topic_id IN (
    SELECT topic_id
    FROM _keywords
    WHERE keyword = %s)
)

SELECT
    keyword,
    topic_name,
    ROUND(MAX(price_from), 2) AS max_price,
    ROUND(MIN(price_from), 2) AS min_price,
    SUM(bought_past_month) AS units_sold,
    ROUND(AVG(rating_votes_count)) AS avg_num_reviews,
    SUM(rating_votes_count) AS total_num_reviews,
    MAX(rating_votes_count) AS max_num_reviews,
    MIN(rating_votes_count) AS min_num_reviews,
    SUM(revenue) AS revenue_by_keyword
FROM cte
GROUP BY keyword, topic_name;
"""

# ============================================================
# Metrics by Google keyword within topic
# ============================================================

query_17 = """
WITH cte AS (
SELECT 
    _keywords.keyword,
    _topics.topic_name,
    search_volume
FROM google_keyword_summary
JOIN _keywords ON _keywords.keyword = google_keyword_summary.keyword
JOIN _topics ON _topics.topic_id = _keywords.topic_id
WHERE _keywords.topic_id IN (
    SELECT topic_id
    FROM _keywords
    WHERE _keywords.keyword = %s)
)

SELECT
    keyword,
    topic_name,
    ROUND(avg(search_volume), 0) AS avg_search_volume,
    MAX(search_volume) AS max_search_volume,
    MIN(search_volume) AS min_search_volume,
    SUM(search_volume) AS total_search_volume,
    RANK() OVER (ORDER BY AVG(search_volume) DESC, MAX(search_volume) DESC) AS search_rank
FROM cte
GROUP BY keyword
"""


# ============================================================
# Top 5 Amazon brands by rating
# ============================================================

query_18 = """
WITH CTE_OUTER AS (
WITH cte AS (
SELECT
    amazon.data_asin,
    title,
    LOWER(TRIM(SUBSTRING_INDEX(title, ' ', 1))) AS brand_inference,
    bought_past_month,
    price_from,
    bought_past_month * price_from AS revenue_by_product,
    rating_votes_count,
    rating_value,
    SUM(bought_past_month * price_from) OVER() AS total_revenue,
    SUM(bought_past_month) OVER() AS total_units_sold,
    COUNT(amazon.data_asin) OVER() AS total_num_brands
FROM amazon
JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s
)

SELECT 
    brand_inference,
    sum(total_revenue) AS total_revenue_by_brand,
    ROUND(avg(rating_value), 1) AS avg_rating_by_brand,
    sum(rating_votes_count) AS total_review_count_by_brand,
    rank() OVER (ORDER BY AVG(rating_value)*sum(rating_votes_count) DESC) AS rank_by_rating 
FROM cte
GROUP BY brand_inference
ORDER BY rank_by_rating, total_review_count_by_brand
)

SELECT brand_inference, total_revenue_by_brand, avg_rating_by_brand, total_review_count_by_brand, rank_by_rating FROM CTE_OUTER
WHERE rank_by_rating <= 5
ORDER BY rank_by_rating ASC;
"""


# ============================================================
# Bottom 5 amazon brands by rating
# ============================================================

query_19 = """
WITH CTE_OUTER AS (
WITH cte AS (
SELECT
    amazon.data_asin,
    title,
    LOWER(TRIM(SUBSTRING_INDEX(title, ' ', 1))) AS brand_inference,
    bought_past_month,
    price_from,
    bought_past_month * price_from AS revenue_by_product,
    rating_votes_count,
    rating_value,
    SUM(bought_past_month * price_from) OVER() AS total_revenue,
    SUM(bought_past_month) OVER() AS total_units_sold,
    COUNT(amazon.data_asin) OVER() AS total_num_brands
FROM amazon
JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s
)

SELECT 
    brand_inference,
    sum(total_revenue) AS total_revenue_by_brand,
    ROUND(avg(rating_value), 1) AS avg_rating_by_brand,
    sum(rating_votes_count) AS total_review_count_by_brand,
    rank() OVER (ORDER BY AVG(rating_value)*sum(rating_votes_count) DESC) AS rank_by_rating,
    COUNT(brand_inference) OVER(PARTITION BY brand_inference) AS num_brands
FROM cte
GROUP BY brand_inference
ORDER BY rank_by_rating, total_review_count_by_brand
)

SELECT brand_inference, total_revenue_by_brand, avg_rating_by_brand, total_review_count_by_brand, rank_by_rating
FROM CTE_OUTER
WHERE rank_by_rating >= (SELECT MAX(rank_by_rating) FROM CTE_OUTER) - 4
ORDER BY rank_by_rating ASC;
"""

# ============================================================
# num_products (distinct)
# ============================================================

query_20 = """
SELECT 
    COUNT(DISTINCT amazon.data_asin) AS num_products
FROM amazon 
JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s
"""


query_21 = """
WITH cte AS (
SELECT
    amazon.data_asin,
    title,
    LOWER(TRIM(SUBSTRING_INDEX(title, ' ', 1))) AS brand_inference,
    bought_past_month,
    price_from,
    bought_past_month * price_from AS revenue_by_product,
    rating_votes_count,
    rating_value,
    SUM(bought_past_month * price_from) OVER() AS total_revenue,
    SUM(bought_past_month) OVER() AS total_units_sold,
    COUNT(amazon.data_asin) OVER() AS total_num_products
FROM amazon
JOIN amazon_keywords ON amazon.data_asin = amazon_keywords.data_asin
WHERE amazon_keywords.keyword = %s
)

SELECT 
    COUNT(brand_inference) AS num_brands
FROM cte
"""

# ============================================================
# TikTok's query_15 equivalent (Market Share by Brand Inference)
# ============================================================

query_22 = """
WITH tiktok_cte AS (
SELECT
    tiktok_products.product_id,
    title,
    shop_name AS brand,
    day28_units_sold,
    floor_price,
    day28_units_sold * floor_price AS revenue_by_product,
    SUM(day28_units_sold * floor_price) OVER() AS total_revenue,
    SUM(day28_units_sold) OVER() AS total_units_sold
FROM tiktok_products
JOIN tiktok_products_keywords ON tiktok_products.product_id = tiktok_products_keywords.product_id
WHERE tiktok_products_keywords.keyword = %s
)

SELECT
    brand,
    SUM(day28_units_sold) AS units_sold_by_brand,
    ROUND(AVG(floor_price), 2) AS brand_avg_price,
    ROUND((sum(day28_units_sold) / AVG(total_units_sold)) * 100, 2) AS pct_market_share_by_brand,
    SUM(revenue_by_product) AS revenue_by_brand,
    ROUND((sum(revenue_by_product) / AVG(total_revenue))*100, 2) AS pct_revenue_share_by_brand,
    AVG(total_revenue) AS total_revenue_for_keyword,
    COUNT(product_id) AS num_products_by_brand
FROM tiktok_cte
GROUP BY brand
ORDER BY pct_market_share_by_brand DESC, brand ASC;
"""

# ============================================================
# query_220: COUNT TikTok shops by keyword
# ============================================================

query_220 = """
SELECT 
    COUNT(DISTINCT tiktok_products.shop_name) AS num_shops
FROM tiktok_products
JOIN tiktok_products_keywords ON tiktok_products.product_id = tiktok_products_keywords.product_id
WHERE tiktok_products_keywords.keyword = %s
"""


# ============================================================
# TikTok's query_14 equivalent (Market Share by Product)
# ============================================================

query_23 = """
WITH tiktok_market_share_cte AS
(
    SELECT 
        tiktok_products.product_id,
        title,
        shop_name AS brand,
        day28_units_sold,
        floor_price,
        AVG(day28_units_sold) OVER() AS avg_units_sold,
        COUNT(tiktok_products.product_id) OVER() AS num_products,
        SUM(day28_units_sold) OVER() AS total_units_sold,
        SUM(floor_price * day28_units_sold) OVER() AS total_revenue
    FROM tiktok_products
    JOIN tiktok_products_keywords ON tiktok_products.product_id = tiktok_products_keywords.product_id
    WHERE tiktok_products_keywords.keyword = %s
)

SELECT 
    product_id,
    title,
    brand,
    day28_units_sold,
    ROUND((day28_units_sold / total_units_sold) * 100, 0) AS pct_market_share,
    ROUND((floor_price * day28_units_sold / total_revenue) * 100, 2) AS pct_revenue_share,
    num_products,
    total_units_sold
FROM tiktok_market_share_cte
ORDER BY pct_market_share DESC;
"""



# ============================================================
# query_24: Metrics by TikTok keyword within topic (query_16 equivalent)
# ============================================================

query_24 = """
WITH cte AS (
SELECT 
    tiktok_products.product_id,
    _keywords.keyword,
    _topics.topic_name,
    tiktok_products.floor_price AS price,
    tiktok_products.day28_units_sold AS day28_units_sold,
    tiktok_products.floor_price * tiktok_products.day28_units_sold AS revenue
FROM tiktok_products
JOIN tiktok_products_keywords ON tiktok_products_keywords.product_id = tiktok_products.product_id
JOIN _keywords ON _keywords.keyword = tiktok_products_keywords.keyword
JOIN _topics ON _topics.topic_id = _keywords.topic_id
WHERE _keywords.topic_id IN (
    SELECT topic_id
    FROM _keywords
    WHERE keyword = %s)
)

SELECT
    keyword,
    topic_name,
    ROUND(MAX(price), 2) AS max_price,
    ROUND(MIN(price), 2) AS min_price,
    SUM(day28_units_sold) AS units_sold,
    SUM(revenue) AS revenue_by_keyword
FROM cte
GROUP BY keyword, topic_name;
"""


# ============================================================
# query_25: TikTok reviews
# ============================================================

query_25 = """
WITH cte AS (
    SELECT 
        a.product_id,
        a.title,
        a.shop_name,
        a.floor_price AS price,
        a.day28_units_sold,
        a.floor_price * a.day28_units_sold AS revenue
    FROM tiktok_products a
    JOIN tiktok_products_keywords b ON b.product_id = a.product_id
    WHERE b.keyword LIKE %s
)

SELECT 
    cte.product_id,
    cte.title,
    cte.shop_name,
    cte.price,
    cte.day28_units_sold,
    cte.revenue,
    ROUND(AVG(r.rating), 2) AS avg_rating,
    MAX(r.rating) AS max_rating,
    MIN(r.rating) AS min_rating,
    MIN(FROM_UNIXTIME(r.create_time)) AS first_review_date,
    MAX(FROM_UNIXTIME(r.create_time)) AS last_review_date,
    COUNT(DISTINCT r.review_id) AS num_reviews
FROM cte
LEFT JOIN tiktok_reviews r ON cte.product_id = r.product_id
GROUP BY cte.product_id, cte.title, cte.shop_name, cte.price, cte.day28_units_sold, cte.revenue;
"""

# ============================================================
# query_26: Return a list of all unique TikTok products for the keyword (equivalent to query_10 for Amazon)
# ============================================================

query_26 = """
SELECT DISTINCT a.*
FROM tiktok_products a
JOIN tiktok_products_keywords ak ON a.product_id = ak.product_id
WHERE ak.keyword = %s
ORDER BY a.day28_units_sold DESC;
"""

# ============================================================
# query_27: TikTok shops rating
# ============================================================

query_27 = """
SELECT 
    shop_name,
    ROUND(AVG(rating), 1) AS avg_rating,
    MAX(rating) AS max_rating,
    MIN(rating) AS min_rating,
    COUNT(DISTINCT review_id) AS num_reviews
FROM tiktok_products
JOIN tiktok_products_keywords ak ON tiktok_products.product_id = ak.product_id
LEFT JOIN tiktok_reviews ON ak.product_id = tiktok_reviews.product_id
WHERE ak.keyword = %s
GROUP BY shop_name
ORDER BY avg_rating DESC;
"""

# ============================================================
# query_280: Get the topic that a keyword belongs to
# ============================================================

query_280 = """
SELECT topic_name
FROM _topics t
JOIN _keywords k ON t.topic_id = k.topic_id
WHERE k.keyword = %s;
"""


# ============================================================
# query_29: Get all keywords that belong to the same topic as a given keyword
# ============================================================

query_29 = """
SELECT k.keyword
FROM _topics JOIN _keywords k ON _topics.topic_id = k.topic_id
WHERE topic_name IN (SELECT topic_name
FROM _topics t
JOIN _keywords k ON t.topic_id = k.topic_id
WHERE k.keyword = %s)
"""


# ============================================================
# query_30: Revenue, profit and per-unit margin by keyword within category/topic
# ============================================================

query_30 = """
SELECT 
  b.keyword,
  d.topic_name,
  ROUND(AVG(a.price_from),2) AS avg_price,
  ROUND(AVG(bought_past_month * price_from),2) AS avg_monthly_revenue,
  ROUND(AVG(bought_past_month * price_from - (.33*price_from*bought_past_month + .33*price_from*bought_past_month)), 2) AS avg_monthly_profit,
  ROUND(AVG(price_from - (.33*price_from + .33*price_from)), 2) AS est_profit_margin_per_unit
FROM amazon a
JOIN amazon_keywords b ON a.data_asin = b.data_asin
JOIN _keywords c ON b.keyword = c.keyword
JOIN _topics d ON c.topic_id = d.topic_id
WHERE c.topic_id IN (
    SELECT topic_id
    FROM _keywords
    WHERE keyword = %s)
GROUP BY b.keyword
ORDER BY est_profit_margin_per_unit DESC;
"""


# ============================================================
# query_31: Revenue metrics for TikTok and Amazon products
# ============================================================

query_31 = """
WITH tiktok_ratings AS (
    SELECT
        product_id,
        COUNT(DISTINCT review_id) AS num_reviews,
        AVG(rating) AS avg_rating
    FROM tiktok_reviews
    GROUP BY product_id
),
cte AS (
    SELECT
        a.title,
        a.data_asin AS product_id,
        NULL AS shop_name,
        ak.keyword,
        'Amazon' AS platform,
        a.bought_past_month AS units_sold,
        a.price_from * a.bought_past_month AS monthly_revenue,
        a.price_from * .34 AS profit_per_unit,
        a.rating_votes_count AS num_reviews,
        a.rating_value AS avg_rating
    FROM amazon a
    JOIN amazon_keywords ak ON a.data_asin = ak.data_asin
    WHERE ak.keyword = %s

    UNION ALL

    SELECT
        t.title,
        t.product_id,
        t.shop_name,
        tk.keyword,
        'TikTok' AS platform,
        t.day28_units_sold AS units_sold,
        t.floor_price * t.day28_units_sold AS monthly_revenue,
        t.floor_price * .34 AS profit_per_unit,
        COALESCE(tr.num_reviews, 0) AS num_reviews,
        tr.avg_rating
    FROM tiktok_products t
    JOIN tiktok_products_keywords tk ON t.product_id = tk.product_id
    LEFT JOIN tiktok_ratings tr ON t.product_id = tr.product_id
    WHERE tk.keyword = %s
)
SELECT
    title,
    shop_name,
    platform,
    COUNT(*) AS product_count,
    SUM(units_sold) AS total_units_sold,
    SUM(monthly_revenue) AS market_revenue,
    SUM(profit_per_unit * units_sold) AS market_profit,
    AVG(units_sold) AS avg_product_units_sold,
    AVG(monthly_revenue) AS avg_revenue_by_product,
    AVG(profit_per_unit) AS avg_profit_per_unit,
    SUM(num_reviews) AS total_reviews,
    AVG(num_reviews) AS avg_reviews_per_product,
    AVG(avg_rating) AS avg_product_rating,
    MAX(num_reviews) AS max_reviews_per_product,
    MAX(avg_rating) AS max_product_rating,
    MIN(num_reviews) AS min_reviews_per_product,
    MIN(avg_rating) AS min_product_rating
FROM cte
GROUP BY title, shop_name, platform
ORDER BY market_revenue DESC;
"""



# ============================================================
# query_32: Market data; SELECTED data: my own
# ============================================================
query_32 = """
SELECT 
    tk.keyword,
    COUNT(DISTINCT product_id) AS unique_products,
    COALESCE(SUM(total_units_sold), 0) AS total_units_sold,
    SUM(day28_units_sold) AS monthly_units_sold,
    ROUND(SUM(floor_price * day28_units_sold), 2) AS monthly_revenue
FROM tiktok_products a
JOIN tiktok_products_keywords tk ON product_id = tk.product_id
WHERE shop_name LIKE %s
GROUP BY tk.keyword
ORDER BY monthly_revenue DESC, unique_products DESC;
"""


# ============================================================
# query_33: Show me what my sales profile page looks like
# ============================================================

query_33 = """
SELECT 
    tp.launch_time AS launch_date, 
    tp.product_id AS product_id, 
    tp.shop_name AS shop_name, 
    tp.floor_price AS floor_price, 
    tp.total_units_sold AS units_sold, 
    tp.day28_units_sold AS day28_units_sold
FROM tiktok_products tp
JOIN tiktok_products_keywords tk ON tp.product_id = tk.product_id
WHERE tk.keyword = %s
GROUP BY product_id
ORDER BY launch_date ASC, product_id, shop_name;
"""


# ============================================================
# query_34: Get # of months since launch date among keyword-specific products
# ============================================================

query_34 = """
WITH cte AS (
SELECT 
    a.launch_time AS launch_time,
    a.shop_name AS shop_name,
    a.product_id AS product_id,
    a.title AS title,
    a.floor_price AS floor_price,
    a.total_units_sold AS units_sold
FROM tiktok_products a
JOIN tiktok_products_keywords b ON a.product_id = b.product_id
WHERE b.keyword = %s
)
SELECT 
    shop_name,
    title,
    product_id,
    floor_price,
    units_sold,
    DATE(launch_time) AS launch_date,
    ROUND(DATEDIFF(CURDATE(), launch_time)/365.25, 1) AS years_since_launch,
    ROUND(DATEDIFF(CURDATE(), launch_time)/30.4375, 1) AS months_since_launch
FROM cte;
"""

# ============================================================
# query_35: Get # of years or months since launch date
# ============================================================

query_35 = """
SELECT 
    a.launch_time AS launch_time,
    ROUND(-1 * DATEDIFF(a.launch_time, CURDATE())/365, 1) AS years_since_launch,
    ROUND(-1 * DATEDIFF(MIN(a.launch_time), CURDATE())/12, 1) AS months_since_launch,
    DATE(a.launch_time) AS launch_date,
    MAX(a.launch_time) AS date_of_most_recent_launch,
    MIN(a.launch_time) AS date_of_first_launch,
    a.shop_name AS shop_name,
    a.product_id AS product_id,
    a.title AS title,
    a.floor_price AS floor_price,
    a.total_units_sold AS units_sold
FROM tiktok_products a
JOIN tiktok_products_keywords b ON a.product_id = b.product_id
WHERE b.keyword = %s AND shop_name = input("Shop or brand name: ")
ORDER BY launch_date DESC, shop_name ASC;
"""
