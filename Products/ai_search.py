import json
import re
from decimal import Decimal, InvalidOperation

from django.conf import settings
from groq import Groq

PRICE_PATTERN = re.compile(
    r"\b(?:under|below|less than|upto|up to|max)\s*₹?\s*(\d+(?:\.\d+)?)\b",
    flags=re.IGNORECASE,
)
STOP_WORDS = frozenset(
    {"for", "with", "and", "or", "the", "a", "an", "in", "of", "rs", "inr"}
)
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"


def _get_groq_model():
    configured = getattr(settings, "GROQ_MODEL", DEFAULT_GROQ_MODEL)
    if not isinstance(configured, str):
        return DEFAULT_GROQ_MODEL
    return configured.strip() or DEFAULT_GROQ_MODEL


def _match_category(raw_category, category_names, *, substring=False):
    if not raw_category or not category_names:
        return None

    candidate = raw_category.strip().lower()
    if not candidate:
        return None

    for cat_name in category_names:
        cat_lower = cat_name.lower()
        if substring and cat_lower in candidate:
            return cat_name
        if not substring and cat_lower == candidate:
            return cat_name

    return None


def _parse_positive_decimal(value):
    if value is None or value == "":
        return None
    try:
        parsed = Decimal(str(value).strip())
    except InvalidOperation:
        return None
    return parsed if parsed > 0 else None


def _local_fallback_parse(query_text, category_names):
    """Extract 'under <price>' and strip filler words if Groq is unavailable."""
    text = (query_text or "").strip()
    max_price = None

    price_match = PRICE_PATTERN.search(text)
    if price_match:
        max_price = _parse_positive_decimal(price_match.group(1))
        text = (text[: price_match.start()] + " " + text[price_match.end() :]).strip()

    matched_category = _match_category(text, category_names, substring=True)
    words = [
        w for w in re.findall(r"[a-zA-Z0-9-]+", text) if w.lower() not in STOP_WORDS
    ]
    keyword = " ".join(words).strip()

    return {
        "keyword": keyword,
        "category": matched_category,
        "max_price": max_price,
    }


def parse_shopping_query(query_text, category_names):
    """
    Convert a natural-language shopper query into structured filters:
    {"keyword": str, "category": str | None, "max_price": Decimal | None}
    """
    cleaned_query = (query_text or "").strip()
    if not cleaned_query:
        return {"keyword": "", "category": None, "max_price": None}

    categories = list(category_names or [])
    raw_api_key = getattr(settings, "GROQ_API_KEY", "")
    api_key = raw_api_key.strip() if isinstance(raw_api_key, str) else ""
    model_name = _get_groq_model()

    if not api_key:
        print("[AI Search] GROQ_API_KEY is empty; using local parser.")
        return _local_fallback_parse(cleaned_query, categories)

    try:
        client = Groq(api_key=api_key)
        categories_list = ", ".join(categories)

        completion = client.chat.completions.create(
            model=model_name,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You extract e-commerce search filters from a shopper's query. "
                        f"Available categories: [{categories_list}]. "
                        "Return ONLY valid JSON with keys:\n"
                        '- "keyword": core product noun only (e.g., "shirt", "mouse", "speaker"), excluding price/budget words and overly specific adjectives if needed.\n'
                        '- "category": exact matching category name from the available list, or null.\n'
                        '- "max_price": numeric upper budget in INR without currency symbols, or null.'
                    ),
                },
                {
                    "role": "user",
                    "content": cleaned_query,
                },
            ],
        )

        raw_content = (
            completion.choices[0].message.content if completion.choices else "{}"
        ) or "{}"
        parsed = json.loads(raw_content)
        if not isinstance(parsed, dict):
            parsed = {}

        raw_keyword = parsed.get("keyword")
        keyword = raw_keyword.strip() if isinstance(raw_keyword, str) else ""

        raw_category = parsed.get("category")
        matched_category = _match_category(
            raw_category if isinstance(raw_category, str) else "",
            categories,
            substring=False,
        )

        max_price = _parse_positive_decimal(parsed.get("max_price"))

        return {
            "keyword": keyword,
            "category": matched_category,
            "max_price": max_price,
        }

    except Exception as exc:
        print(f"[AI Search] Groq API error: {exc}")
        return _local_fallback_parse(cleaned_query, categories)