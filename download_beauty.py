
import requests
from pathlib import Path
from io import BytesIO
from PIL import Image

IMAGE_DIR = Path("media/products")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

# Only the five images that failed previously
images = {
    "face-wash":
        "https://images.unsplash.com/photo-1745141063798-7fa04698ea80?auto=format&fit=crop&w=800",

    "sunscreen":
        "https://images.unsplash.com/photo-1623676714504-edd78728155e?auto=format&fit=crop&w=800",

    "face-cream":
        "https://images.unsplash.com/photo-1764694071508-e4b1efcd39bc?auto=format&fit=crop&w=800",

    "hair-oil":
        "https://images.unsplash.com/photo-1671493229066-f36e86b35841?auto=format&fit=crop&w=800",

    "perfume":
        "https://images.unsplash.com/photo-1666621630026-862eea07236c?auto=format&fit=crop&w=800",
}

for filename, url in images.items():
    try:
        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=30
        )
        response.raise_for_status()

        image = Image.open(BytesIO(response.content))
        image = image.convert("RGB")

        image_path = IMAGE_DIR / f"{filename}.webp"
        image.save(image_path, "WEBP", quality=85)

        print(f"Downloaded: {filename}.webp")

    except Exception as error:
        print(f"Failed: {filename} - {error}")

print("Beauty image download completed!")
