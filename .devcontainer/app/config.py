# Get credentials for DataForSEO API - Amazon
login_amazon = os.getenv("login_amazon")
password_amazon = os.getenv("password_amazon")

# Get credentials for DataForSEO API - Google
login_google = os.getenv("login_google")
password_google = os.getenv("password_google")

# Get credentials for ScrapeCreators API - Reddit
API_KEY = os.getenv("API_KEY")
headers = {"x-api-key": API_KEY}

# Get credentials for Fastmoss API - TikTok
client_id_tiktok = "dsci551project"
client_secret_tiktok = os.getenv("client_secret_tiktok")
headers_tiktok = {"Authorization": f"Bearer {client_secret_tiktok}", "Content-Type": "application/json"}

# Get credentials for OpenAI API
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))