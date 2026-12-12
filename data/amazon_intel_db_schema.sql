-- MySQL dump 10.13  Distrib 26.10.0, for macos27.2 (arm64)
--
-- Host: 127.0.0.1    Database: amazon_intel
-- ------------------------------------------------------
-- Server version	8.4.11

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Current Database: `amazon_intel`
--

CREATE DATABASE /*!32312 IF NOT EXISTS*/ `amazon_intel` /*!40100 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci */ /*!80016 DEFAULT ENCRYPTION='N' */;

USE `amazon_intel`;

--
-- Table structure for table `_keywords`
--

DROP TABLE IF EXISTS `_keywords`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `_keywords` (
  `keyword` varchar(255) NOT NULL,
  `topic_id` int DEFAULT NULL,
  PRIMARY KEY (`keyword`),
  KEY `_keywords_ibfk_1` (`topic_id`),
  CONSTRAINT `_keywords_ibfk_1` FOREIGN KEY (`topic_id`) REFERENCES `_topics` (`topic_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `_topics`
--

DROP TABLE IF EXISTS `_topics`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `_topics` (
  `topic_id` int NOT NULL AUTO_INCREMENT,
  `topic_name` varchar(255) DEFAULT NULL,
  PRIMARY KEY (`topic_id`)
) ENGINE=InnoDB AUTO_INCREMENT=115 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `amazon`
--

DROP TABLE IF EXISTS `amazon`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `amazon` (
  `data_asin` varchar(20) NOT NULL,
  `title` text,
  `bought_past_month` int DEFAULT NULL,
  `price_from` decimal(12,2) DEFAULT NULL,
  `rating_value` decimal(4,2) DEFAULT NULL,
  `rating_votes_count` int DEFAULT NULL,
  `is_amazon_choice` tinyint(1) DEFAULT NULL,
  `is_best_seller` tinyint(1) DEFAULT NULL,
  `type` varchar(50) DEFAULT NULL,
  `url` text,
  `image_url` text,
  `date_first_available` date DEFAULT NULL,
  PRIMARY KEY (`data_asin`),
  KEY `idx_amazon_title` (`title`(100))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `amazon_keywords`
--

DROP TABLE IF EXISTS `amazon_keywords`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `amazon_keywords` (
  `keyword` varchar(255) NOT NULL,
  `data_asin` varchar(20) NOT NULL,
  `rank_group` int DEFAULT NULL,
  `rank_absolute` int DEFAULT NULL,
  PRIMARY KEY (`keyword`,`data_asin`),
  KEY `amazon_keywords_ibfk_2` (`data_asin`),
  CONSTRAINT `amazon_keywords_ibfk_1` FOREIGN KEY (`keyword`) REFERENCES `_keywords` (`keyword`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `amazon_keywords_ibfk_2` FOREIGN KEY (`data_asin`) REFERENCES `amazon` (`data_asin`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `google_keyword_monthly`
--

DROP TABLE IF EXISTS `google_keyword_monthly`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `google_keyword_monthly` (
  `keyword` varchar(255) NOT NULL,
  `year` int NOT NULL,
  `month` int NOT NULL,
  `search_volume` int DEFAULT NULL,
  PRIMARY KEY (`keyword`,`year`,`month`),
  CONSTRAINT `google_keyword_monthly_ibfk_1` FOREIGN KEY (`keyword`) REFERENCES `google_keyword_summary` (`keyword`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `google_keyword_summary`
--

DROP TABLE IF EXISTS `google_keyword_summary`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `google_keyword_summary` (
  `keyword` varchar(255) NOT NULL,
  `competition` varchar(50) DEFAULT NULL,
  `competition_index` int DEFAULT NULL,
  `search_volume` int DEFAULT NULL,
  `low_top_of_page_bid` decimal(12,4) DEFAULT NULL,
  `high_top_of_page_bid` decimal(12,4) DEFAULT NULL,
  `cpc` decimal(12,4) DEFAULT NULL,
  PRIMARY KEY (`keyword`),
  CONSTRAINT `google_keyword_summary_ibfk_1` FOREIGN KEY (`keyword`) REFERENCES `_keywords` (`keyword`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `reddit_comments`
--

DROP TABLE IF EXISTS `reddit_comments`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reddit_comments` (
  `id` varchar(100) NOT NULL,
  `post_id` varchar(100) DEFAULT NULL,
  `created_at_iso` datetime(3) DEFAULT NULL,
  `subreddit_name` varchar(255) DEFAULT NULL,
  `body` text,
  `votes` int DEFAULT NULL,
  `parent_comment_id` varchar(100) DEFAULT NULL,
  `is_reply_to_comment` tinyint(1) DEFAULT NULL,
  `url` text,
  `post_title` text,
  `post_created_at_iso` datetime(3) DEFAULT NULL,
  `post_votes` int DEFAULT NULL,
  `post_url` text,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `reddit_comments_keywords`
--

DROP TABLE IF EXISTS `reddit_comments_keywords`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reddit_comments_keywords` (
  `keyword` varchar(255) NOT NULL,
  `id` varchar(100) NOT NULL,
  PRIMARY KEY (`keyword`,`id`),
  KEY `reddit_comments_keywords_ibfk_2` (`id`),
  CONSTRAINT `reddit_comments_keywords_ibfk_1` FOREIGN KEY (`keyword`) REFERENCES `_keywords` (`keyword`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `reddit_comments_keywords_ibfk_2` FOREIGN KEY (`id`) REFERENCES `reddit_comments` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `reddit_posts`
--

DROP TABLE IF EXISTS `reddit_posts`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reddit_posts` (
  `post_id` varchar(100) NOT NULL,
  `created_at_iso` datetime(3) DEFAULT NULL,
  `subreddit` varchar(255) DEFAULT NULL,
  `title` text,
  `selftext` mediumtext,
  `ups` int DEFAULT NULL,
  `downs` int DEFAULT NULL,
  `score` int DEFAULT NULL,
  `num_comments` int DEFAULT NULL,
  `url` text,
  PRIMARY KEY (`post_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `reddit_posts_keywords`
--

DROP TABLE IF EXISTS `reddit_posts_keywords`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `reddit_posts_keywords` (
  `keyword` varchar(255) NOT NULL,
  `post_id` varchar(100) NOT NULL,
  PRIMARY KEY (`keyword`,`post_id`),
  KEY `reddit_posts_keywords_ibfk_2` (`post_id`),
  CONSTRAINT `reddit_posts_keywords_ibfk_1` FOREIGN KEY (`keyword`) REFERENCES `_keywords` (`keyword`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `reddit_posts_keywords_ibfk_2` FOREIGN KEY (`post_id`) REFERENCES `reddit_posts` (`post_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `relevant_subreddits`
--

DROP TABLE IF EXISTS `relevant_subreddits`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `relevant_subreddits` (
  `subreddit` varchar(255) NOT NULL,
  `subreddit_tier` int NOT NULL,
  PRIMARY KEY (`subreddit`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `tiktok_products`
--

DROP TABLE IF EXISTS `tiktok_products`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tiktok_products` (
  `product_id` varchar(100) NOT NULL,
  `title` text,
  `launch_time` datetime(3) DEFAULT NULL,
  `category_l1_name` varchar(255) DEFAULT NULL,
  `category_l2_name` varchar(255) DEFAULT NULL,
  `category_l3_name` varchar(255) DEFAULT NULL,
  `floor_price` decimal(18,4) DEFAULT NULL,
  `product_rating` decimal(5,2) DEFAULT NULL,
  `total_units_sold` bigint DEFAULT NULL,
  `total_gmv` decimal(20,4) DEFAULT NULL,
  `yday_units_sold` bigint DEFAULT NULL,
  `day7_units_sold` bigint DEFAULT NULL,
  `day28_units_sold` bigint DEFAULT NULL,
  `day90_units_sold` bigint DEFAULT NULL,
  `day7_gmv` decimal(20,4) DEFAULT NULL,
  `day28_gmv` decimal(20,4) DEFAULT NULL,
  `day90_gmv` decimal(20,4) DEFAULT NULL,
  `creator_count` int DEFAULT NULL,
  `video_count` int DEFAULT NULL,
  `shop_seller_id` varchar(100) DEFAULT NULL,
  `shop_name` text,
  `shop_total_units_sold` bigint DEFAULT NULL,
  `cover` text,
  `tiktok_url` text,
  `fastmoss_url` text,
  `date_created` datetime(3) DEFAULT NULL,
  PRIMARY KEY (`product_id`),
  KEY `idx_shop_name` (`shop_name`(50)),
  KEY `idx_tiktok_products_title` (`title`(100))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `tiktok_products_keywords`
--

DROP TABLE IF EXISTS `tiktok_products_keywords`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tiktok_products_keywords` (
  `keyword` varchar(255) NOT NULL,
  `product_id` varchar(100) NOT NULL,
  PRIMARY KEY (`keyword`,`product_id`),
  KEY `tiktok_products_keywords_ibfk_2` (`product_id`),
  CONSTRAINT `tiktok_products_keywords_ibfk_1` FOREIGN KEY (`keyword`) REFERENCES `_keywords` (`keyword`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `tiktok_products_keywords_ibfk_2` FOREIGN KEY (`product_id`) REFERENCES `tiktok_products` (`product_id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `tiktok_products_processed`
--

DROP TABLE IF EXISTS `tiktok_products_processed`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tiktok_products_processed` (
  `keyword` varchar(255) NOT NULL,
  PRIMARY KEY (`keyword`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `tiktok_reviews`
--

DROP TABLE IF EXISTS `tiktok_reviews`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tiktok_reviews` (
  `review_id` varchar(100) NOT NULL,
  `sku_id` varchar(100) DEFAULT NULL,
  `sku_specification` text,
  `create_time` datetime(3) DEFAULT NULL,
  `rating` decimal(5,2) DEFAULT NULL,
  `content` text,
  `product_id` varchar(100) DEFAULT NULL,
  `date_created` datetime(3) DEFAULT NULL,
  PRIMARY KEY (`review_id`),
  KEY `tiktok_reviews_ibfk_1` (`product_id`),
  CONSTRAINT `tiktok_reviews_ibfk_1` FOREIGN KEY (`product_id`) REFERENCES `tiktok_products` (`product_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `tiktok_videos`
--

DROP TABLE IF EXISTS `tiktok_videos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `tiktok_videos` (
  `video_id` varchar(100) NOT NULL,
  `product_id` varchar(100) DEFAULT NULL,
  `seller_id` varchar(100) DEFAULT NULL,
  `video_uid` varchar(100) DEFAULT NULL,
  `video_create_time` datetime(3) DEFAULT NULL,
  `video_video_desc` text,
  `video_duration` int DEFAULT NULL,
  `is_ad` tinyint(1) DEFAULT NULL,
  `play_count` bigint DEFAULT NULL,
  `comment_count` bigint DEFAULT NULL,
  `digg_count` bigint DEFAULT NULL,
  `share_count` bigint DEFAULT NULL,
  `units_sold` bigint DEFAULT NULL,
  `gmv` decimal(20,4) DEFAULT NULL,
  `day7_units_sold` bigint DEFAULT NULL,
  `day28_units_sold` bigint DEFAULT NULL,
  `day90_units_sold` bigint DEFAULT NULL,
  `day7_gmv` decimal(20,4) DEFAULT NULL,
  `day28_gmv` decimal(20,4) DEFAULT NULL,
  `day90_gmv` decimal(20,4) DEFAULT NULL,
  `video_cover` text,
  `video_tiktok_url` text,
  `date_created` datetime(3) DEFAULT NULL,
  PRIMARY KEY (`video_id`),
  KEY `tiktok_videos_ibfk_1` (`product_id`),
  CONSTRAINT `tiktok_videos_ibfk_1` FOREIGN KEY (`product_id`) REFERENCES `tiktok_products` (`product_id`) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-11 18:02:17
