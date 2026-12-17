
import requests
from pathlib import Path
from io import BytesIO
from PIL import Image

IMAGE_DIR = Path("media/products")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

session = requests.Session()

# Existing products from DummyJSON
products = {
    "backpack": ("womens-bags", "White Faux Leather Backpack"),
    "sports-shoes": ("mens-shoes", "Nike Air Jordan 1 Red And Black"),
    "handbag": ("womens-bags", "Blue Women's Handbag"),
    "wrist-watch": ("mens-watches", "Rolex Datejust"),
    "sunglasses": ("sunglasses", "Sunglasses"),
}

# Direct image URLs for missing accessories
replacement_images = {
    "wallet":
        "https://images.unsplash.com/photo-1697551894947-25fba13585e6?auto=format&fit=crop&w=600",

    "belt":
        "https://images.unsplash.com/photo-1732257119896-5c16140c4c49?auto=format&fit=crop&w=600",

    "cap":
        "https://images.unsplash.com/photo-1589743560375-1b6984253af9?auto=format&fit=crop&w=600",

    "travel-bag":
        "https://images.unsplash.com/photo-1562870152-e9b679706659?auto=format&fit=crop&w=600",

    "socks":
        "https://images.unsplash.com/photo-1660873056464-60ee501042f5?auto=format&fit=crop&w=600",
}


def download_image(filename, image_url):
    response = session.get(image_url, timeout=30)
    response.raise_for_status()

    image = Image.open(BytesIO(response.content))
    image = image.convert("RGB")

    image_path = IMAGE_DIR / f"{filename}.webp"
    image.save(image_path, "WEBP", quality=85)

    print(f"Downloaded: {filename}.webp")


# Download existing products from DummyJSON
for filename, (category, product_name) in products.items():
    try:
        url = f"https://dummyjson.com/products/category/{category}"

        response = session.get(url, timeout=30)
        response.raise_for_status()

        items = response.json()["products"]

        match = next(
            (item for item in items if item["title"] == product_name),
            None
        )

        if not match:
            print(f"Product not found: {product_name}")
            continue

        download_image(filename, match["thumbnail"])

    except Exception as error:
        print(f"Failed: {filename} - {error}")


# Download remaining accessories
for filename, image_url in replacement_images.items():
    try:
        download_image(filename, image_url)

    except Exception as error:
        print(f"Failed: {filename} - {error}")


print("Accessories download completed!")
