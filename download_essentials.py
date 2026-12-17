
import requests
from pathlib import Path

IMAGE_DIR = Path("media/products")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

products = {
    "hand-wash": ("skin-care", "Attitude Super Leaves Hand Soap"),
    "bath-soap": ("skin-care", "Olay Ultra Moisture Shea Butter Body Wash"),
    "tissue-paper": ("groceries", "Tissue Paper Box"),
}

for filename, (category, product_name) in products.items():
    try:
        url = f"https://dummyjson.com/products/category/{category}"

        response = requests.get(url, timeout=30)
        response.raise_for_status()

        items = response.json()["products"]

        match = next(
            (item for item in items if item["title"] == product_name),
            None
        )

        if not match:
            print(f"Product not found: {product_name}")
            continue

        image_url = match["thumbnail"]

        image_response = requests.get(image_url, timeout=30)
        image_response.raise_for_status()

        image_path = IMAGE_DIR / f"{filename}.webp"
        image_path.write_bytes(image_response.content)

        print(f"Downloaded: {filename}.webp")

    except requests.RequestException as error:
        print(f"Failed: {filename} - {error}")

print("Daily Essentials download completed!")
