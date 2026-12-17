import json
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Address, Category, Order, OrderItem, Wishlist, product


class QuickCartBaseTestCase(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="shopper",
            email="shopper@example.com",
            password="testpassword123",
        )
        self.other_user = User.objects.create_user(
            username="other_shopper",
            email="other@example.com",
            password="testpassword123",
        )
        self.category = Category.objects.create(name="Electronics")
        self.mouse = product.objects.create(
            name="Wireless Mouse",
            description="Ergonomic wireless mouse",
            price=Decimal("599.00"),
            stock=5,
            category=self.category,
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="Test Shopper",
            phone="9876543210",
            address_line="123 MG Road",
            city="Bengaluru",
            state="Karnataka",
            pincode="560001",
            is_default=True,
        )


class CartAndWishlistTests(QuickCartBaseTestCase):
    def test_add_to_cart_does_not_exceed_stock(self):
        url = reverse("add_to_cart", args=[self.mouse.id])
        for _ in range(8):
            self.client.post(url)

        cart = self.client.session.get("cart", {})
        self.assertEqual(cart.get(str(self.mouse.id)), 5)

    def test_increase_decrease_and_remove_cart_item(self):
        self.client.post(reverse("add_to_cart", args=[self.mouse.id]))
        self.client.post(reverse("increase_quantity", args=[self.mouse.id]))
        self.assertEqual(self.client.session["cart"][str(self.mouse.id)], 2)

        self.client.post(reverse("decrease_quantity", args=[self.mouse.id]))
        self.assertEqual(self.client.session["cart"][str(self.mouse.id)], 1)

        self.client.post(reverse("remove_from_cart", args=[self.mouse.id]))
        self.assertNotIn(str(self.mouse.id), self.client.session["cart"])

    def test_wishlist_prevents_duplicates(self):
        self.client.login(username="shopper", password="testpassword123")
        url = reverse("add_to_wishlist", args=[self.mouse.id])

        self.client.post(url)
        self.client.post(url)

        self.assertEqual(
            Wishlist.objects.filter(user=self.user, product=self.mouse).count(),
            1,
        )


class CheckoutAndOrderTests(QuickCartBaseTestCase):
    def setUp(self):
        super().setUp()
        self.client.login(username="shopper", password="testpassword123")

    def test_checkout_creates_order_reduces_stock_and_clears_cart(self):
        self.client.post(reverse("add_to_cart", args=[self.mouse.id]))
        self.client.post(reverse("add_to_cart", args=[self.mouse.id]))

        response = self.client.post(
            reverse("checkout"),
            {"selected_address": self.address.id},
        )

        self.assertRedirects(response, reverse("orders"))
        self.assertEqual(Order.objects.count(), 1)

        order = Order.objects.first()
        self.assertEqual(order.total_amount, Decimal("1198.00"))
        self.assertEqual(order.items.count(), 1)

        self.mouse.refresh_from_db()
        self.assertEqual(self.mouse.stock, 3)
        self.assertEqual(self.client.session.get("cart"), {})

    def test_checkout_rolls_back_when_stock_is_insufficient(self):
        session = self.client.session
        session["cart"] = {str(self.mouse.id): 4}
        session.save()

        self.mouse.stock = 2
        self.mouse.save(update_fields=["stock"])

        response = self.client.post(
            reverse("checkout"),
            {"selected_address": self.address.id},
        )

        self.assertRedirects(response, reverse("checkout"))
        self.assertEqual(Order.objects.count(), 0)
        self.assertEqual(OrderItem.objects.count(), 0)

        self.mouse.refresh_from_db()
        self.assertEqual(self.mouse.stock, 2)

    def test_cancel_order_restores_stock_and_blocks_other_users(self):
        order = Order.objects.create(
            user=self.user,
            address=self.address,
            total_amount=Decimal("1198.00"),
            order_status="Pending",
        )
        OrderItem.objects.create(
            order=order,
            product=self.mouse,
            quantity=2,
            price=self.mouse.price,
        )
        self.mouse.stock = 3
        self.mouse.save(update_fields=["stock"])

        # Another user cannot cancel someone else's order
        self.client.login(username="other_shopper", password="testpassword123")
        self.client.post(reverse("cancel_order", args=[order.id]))
        order.refresh_from_db()
        self.assertEqual(order.order_status, "Pending")

        # Owner cancels order -> stock goes back from 3 to 5
        self.client.login(username="shopper", password="testpassword123")
        self.client.post(reverse("cancel_order", args=[order.id]))
        order.refresh_from_db()
        self.mouse.refresh_from_db()

        self.assertEqual(order.order_status, "Cancelled")
        self.assertEqual(self.mouse.stock, 5)


class AIShoppingFeaturesTests(TestCase):
    def setUp(self):
        self.clothing = Category.objects.create(name="Clothing")
        self.shirt = product.objects.create(
            name="Casual Shirt",
            description="Casual cotton shirt",
            price=Decimal("799.00"),
            stock=25,
            category=self.clothing,
        )
        self.jacket = product.objects.create(
            name="Winter Jacket",
            description="Heavy jacket",
            price=Decimal("2499.00"),
            stock=10,
            category=self.clothing,
        )

    @override_settings(GROQ_API_KEY="")
    def test_ai_search_fallback_filters_price_and_keyword(self):
        url = reverse("ai_search")
        response = self.client.get(url, {"q": "cotton shirt under 800"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Casual Shirt")
        self.assertNotContains(response, "Winter Jacket")

    @patch("Products.views.parse_shopping_query")
    def test_ai_search_applies_parsed_filters(self, mock_parse):
        mock_parse.return_value = {
            "keyword": "shirt",
            "category": "Clothing",
            "max_price": Decimal("800.00"),
        }
        url = reverse("ai_search")
        response = self.client.get(url, {"q": "shirt under 800"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Casual Shirt")
        self.assertNotContains(response, "Winter Jacket")

    def test_ai_assistant_rejects_get_with_405(self):
        url = reverse("ai_assistant")
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)

    def test_ai_assistant_rejects_empty_message_with_400(self):
        url = reverse("ai_assistant")
        response = self.client.post(
            url,
            data=json.dumps({"message": "   "}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    @patch("Products.views.generate_shopping_reply")
    def test_ai_assistant_returns_reply_on_valid_post(self, mock_reply):
        mock_reply.return_value = "Casual Shirt is ₹799 and in stock (25)."
        url = reverse("ai_assistant")
        response = self.client.post(
            url,
            data=json.dumps({"message": "price of casual shirt?", "history": []}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["reply"], "Casual Shirt is ₹799 and in stock (25).")


class OrderCancellationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="buyer",
            email="buyer@example.com",
            password="password123",
        )
        self.address = Address.objects.create(
            user=self.user,
            full_name="Test Buyer",
            phone="9876543210",
            address_line="45 Residency Road",
            city="Bengaluru",
            state="Karnataka",
            pincode="560025",
            is_default=True,
        )
        self.client.login(username="buyer", password="password123")
        self.item = product.objects.create(
            name="Wireless Mouse",
            description="Ergonomic wireless mouse",
            price=Decimal("599.00"),
            stock=20,
        )

    def test_cancel_confirmed_order_restores_stock(self):
        order = Order.objects.create(
            user=self.user,
            address=self.address,
            total_amount=Decimal("1797.00"),
            order_status="Confirmed",
        )
        OrderItem.objects.create(
            order=order,
            product=self.item,
            quantity=3,
            price=Decimal("599.00"),
        )

        response = self.client.post(reverse("cancel_order", args=[order.id]))
        self.assertRedirects(response, reverse("orders"))

        order.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(order.order_status, "Cancelled")
        self.assertEqual(self.item.stock, 23)

    def test_cancel_shipped_order_does_not_restore_stock(self):
        order = Order.objects.create(
            user=self.user,
            address=self.address,
            total_amount=Decimal("1198.00"),
            order_status="Shipped",
        )
        OrderItem.objects.create(
            order=order,
            product=self.item,
            quantity=2,
            price=Decimal("599.00"),
        )

        response = self.client.post(reverse("cancel_order", args=[order.id]))
        self.assertRedirects(response, reverse("orders"))

        order.refresh_from_db()
        self.item.refresh_from_db()
        self.assertEqual(order.order_status, "Shipped")
        self.assertEqual(self.item.stock, 20)