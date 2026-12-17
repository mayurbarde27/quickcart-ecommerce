
from pathlib import Path
from urllib.request import urlretrieve

# Existing media folder
IMAGE_DIR = Path("media") / "products"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

# Product image URLs
images = {
    "wireless-mouse.webp": "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=600&auto=format&fit=crop",
    "keyboard.webp": "https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=600&auto=format&fit=crop",
    "power-bank.webp": "https://images.unsplash.com/photo-1601898532138-9f145a2ad69e?fit=crop&fm=webp&w=600",   
    "shorts.webp": "https://images.unsplash.com/photo-1591195853828-11db59a44f6b?w=600&auto=format&fit=crop",
}

for filename, url in images.items():
    file_path = IMAGE_DIR / filename

    try:
        urlretrieve(url, file_path)
        print(f"Downloaded: {filename}")
    except Exception as error:
        print(f"Failed: {filename} - {error}")

