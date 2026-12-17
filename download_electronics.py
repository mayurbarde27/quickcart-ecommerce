
import requests
from pathlib import Path

IMAGE_DIR = Path("media/products")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

# Existing laptop.webp is already downloaded.
products = {
    "smartphone": "smartphone",
    "wireless-mouse": "mouse",
    "keyboard": "computer",
    "headphones": "headphones",
    "smart-watch": "smartwatch",
    "bluetooth-speaker": "speaker",
    "power-bank": "power bank",
    "monitor": "monitor",
    "tablet": "tablet",
}

for filename, search_term in products.items():
    try:
        response = requests.get(
            "https://dummyjson.com/products/search",
            params={"q": search_term},
            timeout=30
        )
        response.raise_for_status()

        results = response.json()["products"]

        if not results:
            print(f"No matching product found: {search_term}")
            continue

        image_url = results[0].get("thumbnail")

        if not image_url:
            print(f"No image available: {search_term}")
            continue

        image_response = requests.get(image_url, timeout=30)
        image_response.raise_for_status()

        image_path = IMAGE_DIR / f"{filename}.webp"
        image_path.write_bytes(image_response.content)

        print(f"Downloaded: {filename}.webp")

    except requests.RequestException as error:
        print(f"Failed: {filename} - {error}")

print("Electronics image download completed!")
