from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    # Categories & Search
    path(
        "category/<int:category_id>/",
        views.category_products,
        name="category_products",
    ),
    path("search/", views.search_products, name="search_products"),
    path("ai-search/", views.ai_search_view, name="ai_search"),
    path("ai-assistant/", views.ai_assistant_view, name="ai_assistant"),
    # Product detail & reviews
    path("product/<int:product_id>/", views.product_detail, name="product_detail"),
    path("product/<int:product_id>/review/", views.submit_review, name="submit_review"),
    # Cart & coupons
    path("cart/", views.cart_view, name="cart"),
    path("add-to-cart/<int:product_id>/", views.add_to_cart, name="add_to_cart"),
    path("increase-quantity/<int:product_id>/", views.increase_quantity, name="increase_quantity"),
    path("decrease-quantity/<int:product_id>/", views.decrease_quantity, name="decrease_quantity"),
    path("remove-from-cart/<int:product_id>/", views.remove_from_cart, name="remove_from_cart"),
    path("apply-coupon/", views.apply_coupon, name="apply_coupon"),
    path("remove-coupon/", views.remove_coupon, name="remove_coupon"),
    # Authentication
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    # Customer account
    path("profile/", views.profile_view, name="profile"),
    path("orders/", views.orders_view, name="orders"),
    # Shopping & checkout
    path("coupons/", views.coupons_view, name="coupons"),
    path("gift-cards/", views.gift_card_view, name="gift_card"),
    path("checkout/", views.checkout_view, name="checkout"),
    path("cancel-order/<int:order_id>/", views.cancel_order_view, name="cancel_order"),
    # Saved addresses
    path("saved-address/", views.saved_address_view, name="saved_address"),
    path("delete-address/<int:address_id>/", views.delete_address_view, name="delete_address"),
    # Wishlist
    path("wishlist/", views.wishlist_view, name="wishlist"),
    path("add-to-wishlist/<int:product_id>/", views.add_to_wishlist, name="add_to_wishlist"),
    path("remove-from-wishlist/<int:wishlist_id>/", views.remove_from_wishlist, name="remove_from_wishlist"),
]