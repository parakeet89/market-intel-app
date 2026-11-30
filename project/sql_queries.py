# ============================================================
# How big is the actual revenue opportunity on Amazon right now?
# ============================================================

query_1 = """
WITH products AS (
    SELECT DISTINCT a.data_asin, a.title, a.price_from, a.bought_past_month,
        a.price_from * a.bought_past_month AS monthly_revenue
    FROM amazon a
    JOIN amazon_keywords ak ON a.data_asin = ak.data_asin
    WHERE ak.keyword = %s
)
SELECT
    COUNT(*) AS total_unique_products,
    SUM(bought_past_month) AS monthly_units_sold,
    ROUND(SUM(monthly_revenue), 2) AS monthly_revenue,
    ROUND(AVG(price_from), 2) AS avg_price,
    ROUND(AVG(monthly_revenue) / SUM(monthly_revenue) * 100, 2) AS avg_product_revenue_share,
    ROUND(MAX(monthly_revenue) / SUM(monthly_revenue) * 100, 2) AS top_product_revenue_share,
    ROUND(MIN(monthly_revenue) / SUM(monthly_revenue) * 100, 2) AS min_product_revenue_share
FROM products;
"""


# ============================================================
# Google search interest over time (return time series chart)
# ============================================================

query_2 = """
SELECT * from google_keyword_monthly
WHERE keyword = %s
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
# Return a list of all unique Amazon products for the keyword
# ============================================================

query_10 = """
SELECT DISTINCT a.*
FROM amazon a
JOIN amazon_keywords ak ON a.data_asin = ak.data_asin
WHERE ak.keyword = %s
ORDER BY a.bought_past_month DESC;
"""


# ============================================================
# Does social media popularity translate into Amazon sales?
# ============================================================

query_11 = """
WITH amazon_stats AS (
    SELECT ak.keyword,
        COUNT(DISTINCT a.data_asin) AS total_products,
        SUM(a.bought_past_month) AS monthly_units_sold,
        ROUND(SUM(a.price_from * a.bought_past_month), 2) AS monthly_revenue
    FROM amazon a
    JOIN amazon_keywords ak ON a.data_asin = ak.data_asin
    GROUP BY ak.keyword
),
tiktok_stats AS (
    SELECT tpk.keyword,
        COUNT(DISTINCT tv.video_id) AS total_videos,
        SUM(tv.play_count) AS total_views,
        SUM(tv.digg_count) AS total_likes,
        SUM(tv.comment_count) AS total_comments,
        SUM(tv.share_count) AS total_shares
    FROM tiktok_videos tv
    JOIN tiktok_products_keywords tpk ON tv.product_id = tpk.product_id
    GROUP BY tpk.keyword
)
SELECT k.keyword,
    a.total_products,
    a.monthly_units_sold,
    a.monthly_revenue,
    t.total_videos,
    t.total_views,
    t.total_likes,
    t.total_comments,
    t.total_shares
FROM _keywords k
LEFT JOIN amazon_stats a ON k.keyword = a.keyword
LEFT JOIN tiktok_stats t ON k.keyword = t.keyword
WHERE k.topic_id = (
    SELECT topic_id FROM _keywords WHERE keyword = %s
)
ORDER BY a.monthly_revenue DESC;
"""