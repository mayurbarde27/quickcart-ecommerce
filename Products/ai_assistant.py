from django.conf import settings
from groq import Groq

from .models import Category, product

DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_CATALOG_LIMIT = 80
MAX_HISTORY_TURNS = 6


def _get_groq_model():
    configured = getattr(settings, "GROQ_MODEL", DEFAULT_GROQ_MODEL)
    if not isinstance(configured, str):
        return DEFAULT_GROQ_MODEL
    return configured.strip() or DEFAULT_GROQ_MODEL


def _build_catalog_snapshot(limit=DEFAULT_CATALOG_LIMIT):
    """Build a concise, grounded text snapshot of QuickCart categories and products."""
    categories = list(Category.objects.values_list("name", flat=True))
    items = list(
        product.objects.select_related("category")
        .order_by("category__name", "name")[:limit]
    )

    lines = [
        f"Categories ({len(categories)}): "
        + (", ".join(categories) if categories else "None"),
        f"Products ({len(items)} shown):",
    ]
    for item in items:
        cat_name = item.category.name if item.category else "Uncategorized"
        stock_status = f"In stock ({item.stock})" if item.stock > 0 else "Out of stock"
        desc = (item.description or "").strip()
        desc_part = f" — {desc}" if desc else ""
        lines.append(
            f"- [{cat_name}] {item.name}: ₹{item.price} | {stock_status}{desc_part}"
        )

    return "\n".join(lines)


def _fallback_assistant_reply(user_message, snapshot):
    """Provide a helpful catalog-grounded response if Groq is unavailable."""
    msg = (user_message or "").strip().lower()
    words = [w for w in msg.split() if len(w) > 2]

    matching_lines = []
    if words:
        for line in snapshot.splitlines():
            if line.startswith("- ["):
                lower_line = line.lower()
                if any(w in lower_line for w in words):
                    matching_lines.append(line[2:])

    if matching_lines:
        top_matches = "\n".join(f"• {m}" for m in matching_lines[:5])
        return (
            "Here are a few QuickCart items related to your message:\n"
            f"{top_matches}\n\n"
            "Ask me to compare specific items or filter by a budget!"
        )

    return (
        "I'm QuickCart's shopping assistant! I can help you find products, "
        "compare prices and stock availability, or narrow down picks within your budget."
    )


def _build_messages(system_prompt, cleaned_message, history):
    messages = [{"role": "system", "content": system_prompt}]

    if isinstance(history, list):
        for turn in history[-MAX_HISTORY_TURNS:]:
            if not isinstance(turn, dict):
                continue
            role = turn.get("role")
            raw_content = turn.get("content")
            content = raw_content.strip() if isinstance(raw_content, str) else ""
            if role in ("user", "assistant") and content:
                messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": cleaned_message})
    return messages


def generate_shopping_reply(user_message, history=None):
    """
    Generate a concise, helpful shopping assistant response grounded in QuickCart's catalog.
    `history` is an optional list of dicts: [{"role": "user" | "assistant", "content": "..."}].
    """
    cleaned_message = (user_message or "").strip()
    snapshot = _build_catalog_snapshot()

    if not cleaned_message:
        return "Ask me anything about QuickCart products, categories, prices, or stock!"

    raw_api_key = getattr(settings, "GROQ_API_KEY", "")
    api_key = raw_api_key.strip() if isinstance(raw_api_key, str) else ""
    model_name = _get_groq_model()

    if not api_key:
        return _fallback_assistant_reply(cleaned_message, snapshot)

    try:
        client = Groq(api_key=api_key)

        system_prompt = (
            "You are the helpful AI Shopping Assistant for QuickCart, an Indian e-commerce store "
            "(prices in ₹ INR). Answer questions using ONLY the store catalog provided below. "
            "Never invent products, prices, or stock counts not present in the catalog. "
            "Keep responses clear, concise, and practical for shoppers (comparisons, budget picks, "
            "and stock availability).\n\n"
            f"{snapshot}"
        )

        messages = _build_messages(system_prompt, cleaned_message, history)

        completion = client.chat.completions.create(
            model=model_name,
            temperature=0.3,
            max_tokens=400,
            messages=messages,
        )

        content = completion.choices[0].message.content if completion.choices else ""
        reply = content.strip() if isinstance(content, str) else ""
        return reply or _fallback_assistant_reply(cleaned_message, snapshot)

    except Exception as exc:
        print(f"[AI Assistant] Groq API error: {exc}")
        return _fallback_assistant_reply(cleaned_message, snapshot)