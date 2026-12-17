
import requests
from pathlib import Path

IMAGE_DIR = Path("media/products")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

products = {
    "mixer-grinder": ("kitchen-accessories", "Boxed Blender"),
    "pressure-cooker": ("kitchen-accessories", "Silver Pot With Glass Cap"),
    "dinner-set": ("kitchen-accessories", "Plate"),
    "non-stick-pan": ("kitchen-accessories", "Pan"),
    "table-lamp": ("home-decoration", "Table Lamp"),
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

print("Home & Kitchen download completed!")
