
import requests
from pathlib import Path

IMAGE_DIR = Path("media/products")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

# Match our QuickCart products to DummyJSON categories.
products = {
    "men-tshirt": "mens-shirts",
    "women-kurti": "womens-dresses",
    "blue-jeans": "mens-shirts",
    "formal-shirt": "mens-shirts",
    "casual-shirt": "mens-shirts",
    "women-dress": "womens-dresses",
    "hoodie": "tops",
    "track-pants": "mens-shirts",
    "saree": "womens-dresses",
    "shorts": "mens-shorts",
}

for filename, category in products.items():
    try:
        url = f"https://dummyjson.com/products/category/{category}"
        response = requests.get(url, timeout=30)
        response.raise_for_status()

        results = response.json()["products"]

        if not results:
            print(f"No products found: {category}")
            continue

        image_url = results[0].get("thumbnail")

        image_response = requests.get(image_url, timeout=30)
        image_response.raise_for_status()

        image_path = IMAGE_DIR / f"{filename}.webp"
        image_path.write_bytes(image_response.content)

        print(f"Downloaded: {filename}.webp")

    except requests.RequestException as error:
        print(f"Failed: {filename} - {error}")

print("Clothing download completed!")
