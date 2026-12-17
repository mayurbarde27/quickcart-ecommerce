from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from Products.models import Category, product


class Command(BaseCommand):
    help = "Seed QuickCart categories and products"

    def handle(self, *args, **kwargs):
        catalogue = {
            "Electronics": [
                ("Laptop", "High performance laptop", "50000", 10, "laptop.jpg"),
                ("Smartphone", "Android smartphone", "18000", 15, "smartphone.jpg"),
                ("Wireless Mouse", "Ergonomic wireless mouse", "599", 30, "wireless-mouse.jpg"),
                ("Keyboard", "USB mechanical keyboard", "1299", 20, "keyboard.jpg"),
                ("Headphones", "Wireless Bluetooth headphones", "1499", 25, "headphones.jpg"),
                ("Smart Watch", "Fitness tracking smartwatch", "2499", 12, "smart-watch.jpg"),
                ("Bluetooth Speaker", "Portable Bluetooth speaker", "1999", 18, "bluetooth-speaker.jpg"),
                ("Power Bank", "20000mAh power bank", "1799", 15, "power-bank.jpg"),
                ("Monitor", "24 inch LED monitor", "9500", 8, "monitor.jpg"),
                ("Tablet", "10 inch Android tablet", "14000", 10, "tablet.jpg"),
            ],
            "Clothing": [
                ("Men T-shirt", "Cotton casual T-shirt", "499", 40, "men-tshirt.jpg"),
                ("Women Kurti", "Printed cotton kurti", "899", 25, "women-kurti.jpg"),
                ("Blue Jeans", "Regular fit denim jeans", "1199", 20, "blue-jeans.jpg"),
                ("Formal Shirt", "Men formal full sleeve shirt", "999", 20, "formal-shirt.jpg"),
                ("Casual Shirt", "Casual cotton shirt", "799", 25, "casual-shirt.jpg"),
                ("Women Dress", "Casual western dress", "1299", 15, "women-dress.jpg"),
                ("Hoodie", "Winter cotton hoodie", "1499", 18, "hoodie.jpg"),
                ("Track Pants", "Comfortable sports track pants", "699", 30, "track-pants.jpg"),
                ("Saree", "Traditional printed saree", "1599", 12, "saree.jpg"),
                ("Shorts", "Men casual shorts", "499", 20, "shorts.jpg"),
            ],
            "Daily Essentials": [
                ("Shampoo", "Daily care shampoo bottle", "249", 40, "shampoo.jpg"),
                ("Hand Wash", "Liquid hand wash", "99", 50, "hand-wash.jpg"),
                ("Detergent", "Laundry detergent powder", "199", 35, "detergent.jpg"),
                ("Bath Soap", "Refreshing bathing soap", "45", 60, "bath-soap.jpg"),
                ("Toothpaste", "Fluoride toothpaste", "99", 45, "toothpaste.jpg"),
                ("Toothbrush", "Soft bristle toothbrush", "50", 50, "toothbrush.jpg"),
                ("Dishwash Liquid", "Dish cleaning liquid", "120", 30, "dishwash-liquid.jpg"),
                ("Floor Cleaner", "Multi-surface floor cleaner", "180", 25, "floor-cleaner.jpg"),
                ("Tissue Paper", "Soft facial tissue pack", "75", 40, "tissue-paper.jpg"),
                ("Garbage Bags", "Large household garbage bags", "110", 30, "garbage-bags.jpg"),
            ],
            "Home & Kitchen": [
                ("Mixer Grinder", "750W kitchen mixer grinder", "2500", 10, "mixer-grinder.jpg"),
                ("Pressure Cooker", "3 litre pressure cooker", "1800", 12, "pressure-cooker.jpg"),
                ("Water Bottle", "Stainless steel water bottle", "399", 30, "water-bottle.jpg"),
                ("Dinner Set", "Melamine dinner set", "1499", 10, "dinner-set.jpg"),
                ("Non Stick Pan", "Non stick cooking pan", "799", 15, "non-stick-pan.jpg"),
                ("Electric Kettle", "1.5 litre electric kettle", "999", 12, "electric-kettle.jpg"),
                ("Storage Container", "Kitchen storage container set", "499", 25, "storage-container.jpg"),
                ("Bedsheet", "Double bed cotton bedsheet", "899", 15, "bedsheet.jpg"),
                ("Table Lamp", "LED study table lamp", "699", 18, "table-lamp.jpg"),
                ("Wall Clock", "Modern decorative wall clock", "599", 12, "wall-clock.jpg"),
            ],
            "Beauty": [
                ("Face Wash", "Gentle daily face wash", "199", 30, "face-wash.jpg"),
                ("Moisturizer", "Daily skin moisturizer", "299", 25, "moisturizer.jpg"),
                ("Sunscreen", "SPF 50 sunscreen", "349", 20, "sunscreen.jpg"),
                ("Lip Balm", "Moisturizing lip balm", "99", 40, "lip-balm.jpg"),
                ("Face Serum", "Vitamin C face serum", "399", 15, "face-serum.jpg"),
                ("Body Lotion", "Hydrating body lotion", "249", 25, "body-lotion.jpg"),
                ("Face Cream", "Daily face cream", "199", 30, "face-cream.jpg"),
                ("Hair Oil", "Nourishing hair oil", "180", 35, "hair-oil.jpg"),
                ("Makeup Kit", "Basic makeup essentials kit", "999", 10, "makeup-kit.jpg"),
                ("Perfume", "Long lasting fragrance", "599", 15, "perfume.jpg"),
            ],
            "Accessories": [
                ("Backpack", "Everyday laptop backpack", "999", 15, "backpack.jpg"),
                ("Wallet", "Men synthetic leather wallet", "399", 25, "wallet.jpg"),
                ("Sunglasses", "UV protection sunglasses", "599", 20, "sunglasses.jpg"),
                ("Wrist Watch", "Classic analog wrist watch", "1299", 12, "wrist-watch.jpg"),
                ("Sports Shoes", "Comfortable running shoes", "1799", 15, "sports-shoes.jpg"),
                ("Handbag", "Women's casual handbag", "999", 12, "handbag.jpg"),
                ("Belt", "Men casual leather belt", "399", 20, "belt.jpg"),
                ("Cap", "Adjustable cotton cap", "249", 30, "cap.jpg"),
                ("Travel Bag", "Large travel duffel bag", "1499", 10, "travel-bag.jpg"),
                ("Socks", "Pack of three cotton socks", "199", 35, "socks.jpg"),
            ],
        }

        created_count = 0
        updated_count = 0

        for category_name, items in catalogue.items():
            category, _ = Category.objects.get_or_create(name=category_name)

            for name, description, price, stock, image in items:
                image_filename = image.replace(".jpg", ".webp")
                image_file = Path(settings.MEDIA_ROOT) / "products" / image_filename
                image_path = f"products/{image_filename}" if image_file.is_file() else ""

                _, created = product.objects.update_or_create(
                    name=name,
                    defaults={
                        "description": description,
                        "price": Decimal(price),
                        "stock": int(stock),
                        "category": category,
                        "image": image_path,
                    },
                )
                if created:
                    created_count += 1
                else:
                    updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Products created: {created_count}, Products updated: {updated_count}"
            )
        )