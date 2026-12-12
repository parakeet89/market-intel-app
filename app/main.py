from pipeline import run_pipeline
import client

# NOTE: Add keywords manually to this list to update existing keywords or add new ones to the database
# Example keywords added here for demonstration purposes

new_keywords = [
    "silicone scalp massager",
    "lactoferrin supplements",
    "saffron mood gummies",
    "tremella mushroom serum",
    "mineral sunscreen stick",
    "glycine sleep powder",
    "prebiotic fiber gummies",
    "red light therapy face mask"
]

run_pipeline(new_keywords)