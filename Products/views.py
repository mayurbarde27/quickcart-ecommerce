import json
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static

from .ai_assistant import generate_shopping_reply
from .ai_search import parse_shopping_query
from .models import (
    Address,
    Category,
    Coupon,
    Order,
    OrderItem,
    Review,
    Wishlist,
    product,
)


# =========================================
# REUSABLE CART HELPERS
# =========================================

def get_cart(request):
    return request.session.get("cart", {})


def save_cart(request, cart):
    request.session["cart"] = cart
    request.session.modified = True


def get_cart_data(cart, include_images=False):
    """Fetch cart products together and calculate totals."""
    quantities = {}

    for product_id, quantity in cart.items():
        try:
            product_id_int = int(product_id)
            quantity_int = int(quantity)
        except (ValueError, TypeError):
            continue

        if quantity_int > 0:
            quantities[product_id_int] = quantity_int

    products = product.objects.filter(id__in=quantities.keys())
    product_map = {item.id: item for item in products}

    cart_items = []
    grand_total = Decimal("0.00")
    total_items = 0

    for product_id_int, quantity_int in quantities.items():
        item = product_map.get(product_id_int)
        if not item:
            continue

        subtotal = item.price * quantity_int
        cart_item = {
            "product": item,
            "name": item.name,
            "price": item.price,
            "quantity": quantity_int,
            "subtotal": subtotal,
        }

        if include_images:
            cart_item["image_url"] = (
                item.image.url
                if getattr(item, "image", None)
                else static("images/product-placeholder.png")
            )

        cart_items.append(cart_item)
        grand_total += subtotal
        total_items += quantity_int

    return cart_items, grand_total, total_items


# =========================================
# STOREFRONT VIEWS
# =========================================

def home(request):
    context = {
        "categories": Category.objects.all().order_by("name"),
        "products": product.objects.select_related("category").all(),
    }
    return render(request, "Products/home.html", context)


def category_products(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    context = {
        "category": category,
        "categories": Category.objects.all().order_by("name"),
        "products": product.objects.filter(category=category),
    }
    return render(request, "Products/category.html", context)


# =========================================
# CART & COUPON OPERATIONS
# =========================================

def add_to_cart(request, product_id):
    if request.method != "POST":
        return redirect("home")

    selected_product = get_object_or_404(product, id=product_id)
    cart = get_cart(request)
    product_key = str(product_id)

    try:
        quantity_to_add = int(request.POST.get("quantity", 1))
    except (ValueError, TypeError):
        quantity_to_add = 1

    if quantity_to_add < 1:
        quantity_to_add = 1

    current_quantity = int(cart.get(product_key, 0) or 0)
    new_quantity = min(current_quantity + quantity_to_add, selected_product.stock)

    if new_quantity > 0:
        cart[product_key] = new_quantity

    save_cart(request, cart)
    return redirect(request.META.get("HTTP_REFERER") or "home")


def increase_quantity(request, product_id):
    if request.method != "POST":
        return redirect("cart")

    selected_product = get_object_or_404(product, id=product_id)
    cart = get_cart(request)
    product_key = str(product_id)

    if product_key in cart and cart[product_key] < selected_product.stock:
        cart[product_key] += 1
        save_cart(request, cart)

    return redirect("cart")


def decrease_quantity(request, product_id):
    if request.method != "POST":
        return redirect("cart")

    cart = get_cart(request)
    product_key = str(product_id)

    if product_key in cart:
        if cart[product_key] <= 1:
            del cart[product_key]
        else:
            cart[product_key] -= 1
        save_cart(request, cart)

    return redirect("cart")


def remove_from_cart(request, product_id):
    if request.method != "POST":
        return redirect("cart")

    cart = get_cart(request)
    if str(product_id) in cart:
        cart.pop(str(product_id), None)
        save_cart(request, cart)

    return redirect("cart")


def get_applied_coupon(request, subtotal):
    code = request.session.get("coupon_code")
    if not code:
        return None, Decimal("0.00"), None

    coupon = Coupon.objects.filter(code__iexact=code).first()
    if not coupon:
        request.session.pop("coupon_code", None)
        return None, Decimal("0.00"), "Applied coupon is no longer valid."

    valid, reason = coupon.is_valid_for(subtotal)
    if not valid:
        return None, Decimal("0.00"), reason

    discount = coupon.calculate_discount(subtotal)
    return coupon, discount, None


def apply_coupon(request):
    if request.method != "POST":
        return redirect("cart")

    code = (request.POST.get("coupon_code") or "").strip().upper()
    _, grand_total, _ = get_cart_data(get_cart(request))

    if not code:
        request.session.pop("coupon_code", None)
        messages.info(request, "Coupon removed.")
        return redirect("cart")

    coupon = Coupon.objects.filter(code__iexact=code).first()
    if not coupon:
        messages.error(request, f"Coupon '{code}' does not exist.")
        return redirect("cart")

    valid, reason = coupon.is_valid_for(grand_total)
    if not valid:
        messages.warning(request, reason)
        return redirect("cart")

    request.session["coupon_code"] = coupon.code
    messages.success(request, f"Applied {coupon.code} ({coupon.discount_percent}% off)!")
    return redirect("cart")


def remove_coupon(request):
    if request.method == "POST":
        request.session.pop("coupon_code", None)
        messages.info(request, "Coupon removed.")
    return redirect("cart")


def cart_view(request):
    cart_items, grand_total, total_items = get_cart_data(
        get_cart(request),
        include_images=True,
    )
    applied_coupon, discount_amount, coupon_notice = get_applied_coupon(
        request,
        grand_total,
    )
    final_total = max(Decimal("0.00"), grand_total - discount_amount)

    context = {
        "cart_items": cart_items,
        "total_items": total_items,
        "grand_total": grand_total,
        "applied_coupon": applied_coupon,
        "discount_amount": discount_amount,
        "final_total": final_total,
        "coupon_notice": coupon_notice,
    }
    return render(request, "Products/cart.html", context)


# =========================================
# CUSTOMER AUTH & PROFILE
# =========================================

def signup(request):
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        email = (request.POST.get("email") or "").strip()
        password = request.POST.get("password") or ""
        confirm_password = request.POST.get("confirm_password") or ""

        if not username:
            return render(request, "Products/signup.html", {"error": "Username is required"})

        if password != confirm_password:
            return render(request, "Products/signup.html", {"error": "Passwords do not match"})

        if User.objects.filter(username=username).exists():
            return render(request, "Products/signup.html", {"error": "Username already exists"})

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )
        login(request, user)
        return redirect("home")

    return render(request, "Products/signup.html")


def login_view(request):
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect("home")

        return render(request, "Products/login.html", {
            "error": "Invalid username or password",
        })

    return render(request, "Products/login.html")


def logout_view(request):
    if request.method != "POST":
        return redirect("home")

    logout(request)
    return redirect("home")


@login_required
def profile_view(request):
    user = request.user

    if request.method == "POST":
        first_name = (request.POST.get("first_name") or "").strip()
        last_name = (request.POST.get("last_name") or "").strip()
        email = (request.POST.get("email") or "").strip()

        if email and User.objects.filter(email=email).exclude(id=user.id).exists():
            return render(request, "Products/profile.html", {
                "error": "This email is already registered.",
                "profile_user": user,
            })

        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.save()

        return render(request, "Products/profile.html", {
            "success": "Profile updated successfully!",
            "profile_user": user,
        })

    return render(request, "Products/profile.html", {"profile_user": user})


# =========================================
# ORDERS & CANCELLATION
# =========================================

@login_required
def orders_view(request):
    orders = (
        Order.objects.filter(user=request.user)
        .select_related("address")
        .prefetch_related("items__product")
        .order_by("-created_at")
    )
    return render(request, "Products/orders.html", {"orders": orders})


@login_required
def cancel_order_view(request, order_id):
    if request.method != "POST":
        return redirect("orders")

    with transaction.atomic():
        order = (
            Order.objects.select_for_update()
            .filter(id=order_id, user=request.user)
            .first()
        )
        if not order or order.order_status not in ["Pending", "Confirmed"]:
            return redirect("orders")

        for order_item in order.items.select_related("product"):
            item = product.objects.select_for_update().get(id=order_item.product_id)
            item.stock += order_item.quantity
            item.save(update_fields=["stock"])

        order.order_status = "Cancelled"
        order.save(update_fields=["order_status"])

    return redirect("orders")


# =========================================
# COUPONS, GIFT CARDS & ADDRESSES
# =========================================

@login_required
def coupons_view(request):
    coupons = Coupon.objects.filter(active=True).order_by("discount_percent")
    return render(request, "Products/coupons.html", {"coupons": coupons})


@login_required
def gift_card_view(request):
    return render(request, "Products/gift_card.html")


@login_required
def saved_address_view(request):
    if request.method == "POST":
        address_data = {
            "full_name": (request.POST.get("full_name") or "").strip(),
            "phone": (request.POST.get("phone") or "").strip(),
            "address_line": (request.POST.get("address_line") or "").strip(),
            "city": (request.POST.get("city") or "").strip(),
            "state": (request.POST.get("state") or "").strip(),
            "pincode": (request.POST.get("pincode") or "").strip(),
        }
        is_default = request.POST.get("is_default") == "on"

        if not Address.objects.filter(user=request.user).exists():
            is_default = True

        if is_default:
            Address.objects.filter(user=request.user, is_default=True).update(
                is_default=False
            )

        Address.objects.create(
            user=request.user,
            is_default=is_default,
            **address_data,
        )
        return redirect("saved_address")

    addresses = Address.objects.filter(user=request.user).order_by("-created_at")
    return render(request, "Products/saved_address.html", {"addresses": addresses})


@login_required
def delete_address_view(request, address_id):
    if request.method == "POST":
        Address.objects.filter(id=address_id, user=request.user).delete()
    return redirect("saved_address")


# =========================================
# CHECKOUT
# =========================================

@login_required
def checkout_view(request):
    cart = get_cart(request)
    if not cart:
        return redirect("cart")

    addresses = Address.objects.filter(user=request.user)
    cart_items, grand_total, _ = get_cart_data(cart)
    if not cart_items:
        return redirect("cart")

    if request.method == "POST":
        selected_address_id = request.POST.get("selected_address")
        address = Address.objects.filter(
            id=selected_address_id,
            user=request.user,
        ).first()

        if not address:
            return render(request, "Products/checkout.html", {
                "cart_items": cart_items,
                "grand_total": grand_total,
                "addresses": addresses,
                "error": "Please select a valid delivery address.",
            })

        try:
            with transaction.atomic():
                order_items_data = []
                order_total = Decimal("0.00")

                for product_id, quantity in cart.items():
                    item = product.objects.select_for_update().get(id=int(product_id))
                    qty = int(quantity)
                    if qty <= 0 or item.stock < qty:
                        raise ValueError(f"Insufficient stock for {item.name}.")

                    order_total += item.price * qty
                    order_items_data.append((item, qty))

                order = Order.objects.create(
                    user=request.user,
                    address=address,
                    total_amount=order_total,
                )

                for item, qty in order_items_data:
                    OrderItem.objects.create(
                        order=order,
                        product=item,
                        quantity=qty,
                        price=item.price,
                    )
                    item.stock -= qty
                    item.save(update_fields=["stock"])

            save_cart(request, {})
            return redirect("orders")

        except (product.DoesNotExist, ValueError, TypeError):
            return redirect("checkout")

    return render(request, "Products/checkout.html", {
        "cart_items": cart_items,
        "grand_total": grand_total,
        "addresses": addresses,
    })


# =========================================
# WISHLIST
# =========================================

@login_required
def add_to_wishlist(request, product_id):
    if request.method != "POST":
        return redirect("home")

    selected_product = get_object_or_404(product, id=product_id)
    Wishlist.objects.get_or_create(user=request.user, product=selected_product)
    return redirect(request.META.get("HTTP_REFERER") or "home")


@login_required
def wishlist_view(request):
    wishlist_items = Wishlist.objects.filter(user=request.user).select_related("product")
    return render(request, "Products/wishlist.html", {"wishlist_items": wishlist_items})


@login_required
def remove_from_wishlist(request, wishlist_id):
    if request.method != "POST":
        return redirect("wishlist")

    wishlist_item = get_object_or_404(Wishlist, id=wishlist_id, user=request.user)
    wishlist_item.delete()
    return redirect("wishlist")


# =========================================
# SEARCH, PRODUCT DETAIL & REVIEWS
# =========================================

def search_products(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    min_price_raw = request.GET.get("min_price", "").strip()
    max_price_raw = request.GET.get("max_price", "").strip()
    in_stock = request.GET.get("in_stock") == "1"
    sort = request.GET.get("sort", "newest")

    products = product.objects.select_related("category").all()

    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    selected_category = None
    if category_id.isdigit():
        selected_category = int(category_id)
        products = products.filter(category_id=selected_category)

    if min_price_raw:
        try:
            min_price = Decimal(min_price_raw)
            if min_price >= 0:
                products = products.filter(price__gte=min_price)
        except InvalidOperation:
            min_price_raw = ""

    if max_price_raw:
        try:
            max_price = Decimal(max_price_raw)
            if max_price >= 0:
                products = products.filter(price__lte=max_price)
        except InvalidOperation:
            max_price_raw = ""

    if in_stock:
        products = products.filter(stock__gt=0)

    sort_options = {
        "newest": "-created_at",
        "price_asc": "price",
        "price_desc": "-price",
        "name_asc": "name",
    }
    order_field = sort_options.get(sort, "-created_at")
    products = products.order_by(order_field, "id")

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    query_params = request.GET.copy()
    query_params.pop("page", None)

    context = {
        "page_obj": page_obj,
        "products": page_obj.object_list,
        "total_results": paginator.count,
        "categories": Category.objects.all().order_by("name"),
        "query": query,
        "selected_category": selected_category,
        "min_price": min_price_raw,
        "max_price": max_price_raw,
        "in_stock": in_stock,
        "sort": sort,
        "querystring": query_params.urlencode(),
    }
    return render(request, "Products/search_results.html", context)


def product_detail(request, product_id):
    selected_product = get_object_or_404(
        product.objects.select_related("category"),
        id=product_id,
    )

    reviews = selected_product.reviews.select_related("user").all()
    rating_stats = reviews.aggregate(avg_rating=Avg("rating"))
    avg_rating = rating_stats["avg_rating"] or 0
    review_count = reviews.count()

    user_review = None
    in_wishlist = False
    if request.user.is_authenticated:
        user_review = reviews.filter(user=request.user).first()
        in_wishlist = Wishlist.objects.filter(
            user=request.user,
            product=selected_product,
        ).exists()

    related_products = (
        product.objects.filter(category=selected_product.category)
        .exclude(id=selected_product.id)
        .order_by("-created_at")[:4]
        if selected_product.category
        else product.objects.none()
    )

    context = {
        "product": selected_product,
        "reviews": reviews,
        "avg_rating": round(avg_rating, 1),
        "review_count": review_count,
        "user_review": user_review,
        "in_wishlist": in_wishlist,
        "related_products": related_products,
        "rating_choices": [5, 4, 3, 2, 1],
    }
    return render(request, "Products/product_detail.html", context)


@login_required
def submit_review(request, product_id):
    if request.method != "POST":
        return redirect("product_detail", product_id=product_id)

    selected_product = get_object_or_404(product, id=product_id)

    try:
        rating = int(request.POST.get("rating", 0))
    except (ValueError, TypeError):
        rating = 0

    comment = (request.POST.get("comment") or "").strip()

    if 1 <= rating <= 5:
        Review.objects.update_or_create(
            product=selected_product,
            user=request.user,
            defaults={
                "rating": rating,
                "comment": comment,
            },
        )

    return redirect("product_detail", product_id=product_id)


# =========================================
# AI SEARCH & SHOPPING ASSISTANT
# =========================================

def ai_search_view(request):
    raw_query = request.GET.get("q", "").strip()
    categories = list(Category.objects.all().order_by("name"))
    category_names = [cat.name for cat in categories]

    filters = parse_shopping_query(raw_query, category_names)
    queryset = product.objects.select_related("category").all()

    if raw_query:
        if filters.get("category"):
            queryset = queryset.filter(category__name__iexact=filters["category"])

        max_price = filters.get("max_price")
        if max_price is not None:
            queryset = queryset.filter(price__lte=max_price)

        keyword = (filters.get("keyword") or "").strip()
        if keyword:
            words = [w for w in keyword.split() if len(w) > 1]
            if words:
                and_q = Q()
                for word in words:
                    and_q &= Q(name__icontains=word) | Q(description__icontains=word)

                strict_qs = queryset.filter(and_q).distinct()
                if strict_qs.exists():
                    queryset = strict_qs
                else:
                    or_q = Q()
                    for word in words:
                        or_q |= Q(name__icontains=word) | Q(description__icontains=word)
                    queryset = queryset.filter(or_q).distinct()

    context = {
        "query": raw_query,
        "parsed_filters": filters,
        "products": queryset,
        "categories": categories,
    }
    return render(request, "Products/ai_search.html", context)


def ai_assistant_view(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Method not allowed. Use POST."},
            status=405,
        )

    try:
        payload = json.loads((request.body or b"{}").decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON payload."},
            status=400,
        )

    message = (payload.get("message") or "").strip()
    if not message:
        return JsonResponse(
            {"error": "Please enter a question or message."},
            status=400,
        )

    history = payload.get("history")
    if not isinstance(history, list):
        history = []

    reply = generate_shopping_reply(message, history=history)
    return JsonResponse({"reply": reply})