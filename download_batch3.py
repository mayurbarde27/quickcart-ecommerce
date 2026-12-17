
from pathlib import Path
from urllib.request import Request, urlopen

IMAGE_DIR = Path("media") / "products"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

images = {
    "water-bottle.webp":
        "https://images.unsplash.com/photo-1700506844206-ec2f9e2a65cd?w=600&fit=crop&fm=webp",

    "electric-kettle.webp":
        "https://images.unsplash.com/photo-1738520420652-0c47cea3922b?w=600&fit=crop&fm=webp",

    "storage-container.webp":
        "https://images.unsplash.com/photo-1704524853986-605716a8e775?auto=format&fit=crop&fm=webp&w=600",

    "bedsheet.webp":
        "https://images.unsplash.com/photo-1520179432903-03d08e6ef07a?auto=format&fit=crop&fm=webp&w=600",

    "wall-clock.webp":
        "https://images.unsplash.com/photo-1597935258269-c94aca687fbd?w=600&fit=crop&fm=webp",
}

for filename, url in images.items():
    try:
        if url.startswith("YOUR_EXISTING_"):
            print(f"Skipped: Add your existing URL for {filename}")
            continue

        request = Request(
            url,
            headers={"User-Agent": "Mozilla/5.0"}
        )

        with urlopen(request, timeout=30) as response:
            content = response.read()

        if not (
            content.startswith(b"RIFF")
            or content.startswith(b"\xff\xd8")
            or content.startswith(b"\x89PNG")
        ):
            raise ValueError("Downloaded file is not a valid image")

        (IMAGE_DIR / filename).write_bytes(content)
        print(f"Downloaded: {filename}")

    except Exception as error:
        print(f"Failed: {filename} - {error}")
