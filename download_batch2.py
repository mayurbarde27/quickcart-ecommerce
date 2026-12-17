
from pathlib import Path
from urllib.request import urlretrieve

IMAGE_DIR = Path("media") / "products"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

images = {
    "shampoo.webp":
        "https://images.unsplash.com/photo-1740046701720-1601d477326a?w=600&fit=crop&fm=webp",

    "detergent.webp":
        "https://images.unsplash.com/photo-1642764732251-9dacf60eb423?w=600&fit=crop&fm=webp",

    "toothpaste.webp":
        "https://images.unsplash.com/photo-1711779187543-78c33ee515c0?w=600&fit=crop&fm=webp",

    "toothbrush.webp":
        "https://images.unsplash.com/photo-1695073621652-600b8699ceea?w=600&fit=crop&fm=webp",

    "dishwash-liquid.webp":
        "https://images.unsplash.com/photo-1653248773863-d7a474f90ec8?w=600&fit=crop&fm=webp",

    "floor-cleaner.webp":
        "https://images.unsplash.com/photo-1722842253242-1a40ba701095?w=600&fit=crop&fm=webp",

    "garbage-bags.webp":
        "https://images.unsplash.com/photo-1611284446314-60a58ac0deb9?w=600&fit=crop&fm=webp",
}

for filename, url in images.items():
    file_path = IMAGE_DIR / filename

    try:
        urlretrieve(url, file_path)
        print(f"Downloaded: {filename}")
    except Exception as error:
        print(f"Failed: {filename} - {error}")
