
import requests
from pathlib import Path

# Folder where product images will be stored
IMAGE_DIR = Path("media/products")
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

# Laptop image from DummyJSON
image_url = "https://cdn.dummyjson.com/product-images/laptops/asus-zenbook-pro-dual-screen-laptop/thumbnail.webp"

# Download image
response = requests.get(image_url, timeout=30)
response.raise_for_status()

# Save image
image_path = IMAGE_DIR / "laptop.webp"
image_path.write_bytes(response.content)

print("Laptop image downloaded successfully!")
print("Saved at:", image_path)
