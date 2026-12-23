# Contents

## Report
- **Final report**: See `/final_report.ipynb` or `/docs/Casey Le Final Report.ipynb` (these files are the same. I kept the latter in `/docs` to preserve the timestamp on this upload).
- **ER diagram**: The ER diagram can be found in my final report notebook as well as in `/docs/ER diagram.png`.
If you have any issues loading the report, please check Brightspace where I submitted the report as an attachment.

## Application
- `/app/` - Code for Streamlit Application and data pipeline.
    - `app.py` - Streamlit application.
    - `pipeline.py` - Data acquisition, transformation and loading functions.
    - `sql_queries.py` - SQL queries supporting the application.
    - `config.py` - Configuration settings and environment variables.
    - `db.py` - Database connection and management functions.
    - `main.py` - Entry point for executing the data pipeline.
    - `.env.example` - Environment configuration template.
- `/data/` - Database files including:
    - `amazon_intel_db.sql` - Database export.
    - `amazon_intel_db_schema.sql` - Database schema.

# Instructions for loading the application
### 1. Install dependencies

```bash
cd /path/to/market-intel-app
pip install -r requirements.txt
```

### 2. Load the database

Extract the database archive in `/data/` and import the SQL dump into MySQL:

```bash
mysql -h 127.0.0.1 -P 3306 -u root -p < data/amazon_intel_db.sql
```

Enter your MySQL connection credentials in `app/.env`. The password is **dsci551**.

### 3. Run the application

```bash
cd /path/to/market-intel-app/app
streamlit run app.py
```

### 4. (optional) To demo the pipeline, you will need API credentials for the following services:*

- DataForSEO (https://dataforseo.com)
- ScrapeCreators (https://scrapecreators.com)
- FastMoss (https://fastmoss.com) - requires API credits for `/product/v1/search` (Products), `/product/v1/reviewList` (Product Reviews) and `/product/v1/videoList` (Product Associated Videos)
- OpenAI (https://platform.openai.com/api-keys)

Once you get your credentials, enter them into the `/app/.env.example` file and remove `.example` from the filename. Then run `main.py` and the demo keywords will add new data to the database. 

These keywords are: 
```
silicone scalp massager, lactoferrin supplements, saffron mood gummies, tremella mushroom serum, mineral sunscreen stick, glycine sleep powder, prebiotic fiber gummies, red light therapy face mask
```

`main.py` runs the demo of the reproducible pipeline. The pipeline code can be found in `pipeline.py`.

For any questions please reach out to me via email.


*This may require payment.
