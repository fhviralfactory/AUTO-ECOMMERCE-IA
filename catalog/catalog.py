import csv
import json
import math
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from data.database import transaction


SCORE_FIELDS = (
    "demand_score",
    "competition_score",
    "price_competitiveness_score",
    "merchant_reliability_score",
    "availability_score",
    "france_relevance_score",
    "video_demo_score",
)
SCORE_EVIDENCE = {
    "demand_score": "demand_evidence",
    "competition_score": "competition_evidence",
    "price_competitiveness_score": "price_competitiveness_evidence",
    "merchant_reliability_score": "merchant_reliability_evidence",
    "availability_score": "availability_evidence",
    "france_relevance_score": "france_relevance_evidence",
    "video_demo_score": "video_demo_evidence",
}
PRODUCT_FIELDS = (
    "product_id", "name", "category", "description", "market",
    "source_name", "source_url", "merchant_name", "merchant_url", "observed_at",
    "official_site_url", "affiliate_program_url", "affiliate_url",
    "commission_source_url", "eligibility_conditions", "payment_terms",
    "accepted_countries", "partnership_status",
    "availability_status", "price_eur", "demand_score", "demand_evidence",
    "competition_score", "competition_evidence", "price_competitiveness_score",
    "price_competitiveness_evidence", "commission_rate",
    "commission_type", "commission_duration_months", "merchant_reliability_score",
    "merchant_reliability_evidence", "availability_score", "availability_evidence", "france_relevance_score",
    "france_relevance_evidence", "video_demo_score", "video_demo_evidence",
    "affiliation_authorized",
)
WEIGHTS = {
    "demand_score": 20,
    "competition_score": 15,
    "price_competitiveness_score": 15,
    "merchant_reliability_score": 15,
    "availability_score": 10,
    "france_relevance_score": 15,
    "video_demo_score": 10,
}
AI_CATEGORIES = (
    "IA vidéo", "IA image", "IA audio", "IA rédaction",
    "Automatisation", "Productivité", "Développement",
)


def valid_url(value, *, https_only=False):
    try:
        parsed = urlsplit((value or "").strip())
        return (
            parsed.scheme in (("https",) if https_only else ("http", "https"))
            and bool(parsed.hostname)
            and not parsed.username
            and not parsed.password
        )
    except ValueError:
        return False


def _number(value, field, minimum=0, maximum=None):
    value = (value or "").strip()
    if not value:
        return None
    try:
        number = float(value.replace(",", "."))
    except ValueError as exc:
        raise ValueError(f"{field}: valeur numérique invalide") from exc
    if not math.isfinite(number) or number < minimum or (maximum is not None and number > maximum):
        bound = f"{minimum}..{maximum}" if maximum is not None else f">={minimum}"
        raise ValueError(f"{field}: valeur attendue {bound}")
    return number


def _authorized(value):
    normalized = (value or "").strip().lower()
    if normalized in ("", "no", "false", "0"):
        return 0
    if normalized in ("yes", "true", "1"):
        return 1
    raise ValueError("affiliation_authorized: utiliser yes ou no")


def _key(value):
    return re.sub(r"\s+", " ", (value or "").strip()).casefold()


def import_products(csv_path, db):
    with transaction(db):
        return _import_products(csv_path, db)


def _import_products(csv_path, db):
    inserted = duplicates = 0
    with Path(csv_path).open(newline="", encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        if not reader.fieldnames or not set(PRODUCT_FIELDS).issubset(reader.fieldnames):
            missing = sorted(set(PRODUCT_FIELDS) - set(reader.fieldnames or []))
            raise ValueError(f"Colonnes produits manquantes: {', '.join(missing)}")
        seen_sources = set()
        for line, row in enumerate(reader, start=2):
            item = {field: (row.get(field) or "").strip() for field in PRODUCT_FIELDS}
            try:
                required = (
                    "product_id", "name", "category", "market", "source_name",
                    "source_url", "merchant_name", "merchant_url", "observed_at",
                    "official_site_url",
                )
                if not all(item[field] for field in required):
                    raise ValueError("champs requis manquants")
                try:
                    date.fromisoformat(item["observed_at"][:10])
                except ValueError as exc:
                    raise ValueError("observed_at doit contenir une date ISO YYYY-MM-DD") from exc
                if item["market"].casefold() not in ("france", "fr"):
                    raise ValueError("market doit être France")
                if item["category"] not in AI_CATEGORIES:
                    raise ValueError(f"category doit être l'une de: {', '.join(AI_CATEGORIES)}")
                if not valid_url(item["source_url"]):
                    raise ValueError("source_url doit être une URL HTTP(S) valide")
                if not valid_url(item["merchant_url"], https_only=True):
                    raise ValueError("merchant_url doit être une URL HTTPS valide")
                if not valid_url(item["official_site_url"], https_only=True):
                    raise ValueError("official_site_url doit être une URL HTTPS valide")
                for field in ("affiliate_program_url", "commission_source_url", "affiliate_url"):
                    if item[field] and not valid_url(item[field], https_only=True):
                        raise ValueError(f"{field} doit être une URL HTTPS valide")
                if item["partnership_status"] not in ("", "identified", "applied", "approved", "rejected"):
                    raise ValueError("partnership_status doit être identified, applied, approved ou rejected")
                item["partnership_status"] = item["partnership_status"] or "identified"
                for field in SCORE_FIELDS:
                    item[field] = _number(item[field], field, 0, 5)
                    evidence_field = SCORE_EVIDENCE[field]
                    if item[field] is not None and not item[evidence_field]:
                        raise ValueError(f"{evidence_field} requis lorsque {field} est renseigné")
                item["price_eur"] = _number(item["price_eur"], "price_eur")
                item["commission_rate"] = _number(item["commission_rate"], "commission_rate", 0, 100)
                if item["commission_rate"] is not None and not item["commission_source_url"]:
                    raise ValueError("commission_source_url requise si le taux est renseigné")
                item["commission_duration_months"] = _number(
                    item["commission_duration_months"], "commission_duration_months", 1
                )
                if item["commission_duration_months"] is not None:
                    if not item["commission_duration_months"].is_integer():
                        raise ValueError("commission_duration_months doit être un entier")
                    item["commission_duration_months"] = int(item["commission_duration_months"])
                if item["commission_type"] not in ("", "unknown", "one_time", "recurring"):
                    raise ValueError("commission_type doit être unknown, one_time ou recurring")
                item["commission_type"] = item["commission_type"] or "unknown"
                item["affiliation_authorized"] = _authorized(item["affiliation_authorized"])
                if item["partnership_status"] != "approved" or not item["affiliation_authorized"]:
                    item["affiliate_url"] = ""
                elif not item["affiliate_url"]:
                    raise ValueError("affiliate_url requis pour un partenariat approuvé et autorisé")
                if item["commission_type"] != "recurring":
                    item["commission_duration_months"] = None
                source_key = _key(item["source_url"])
                if source_key in seen_sources:
                    duplicates += 1
                    continue
                seen_sources.add(source_key)
                exists = db.execute(
                    "SELECT 1 FROM products WHERE product_id=? OR lower(source_url)=lower(?)",
                    (item["product_id"], item["source_url"]),
                ).fetchone()
                if exists:
                    duplicates += 1
                    continue
                columns = list(item)
                db.execute(
                    f"INSERT INTO products ({','.join(columns)}) VALUES "
                    f"({','.join('?' for _ in columns)})",
                    [item[column] for column in columns],
                )
                inserted += 1
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Ligne {line}: {exc}") from exc
    return {"inserted": inserted, "duplicates": duplicates}


def export_products(db, output_path):
    rows = [dict(row) for row in db.execute("SELECT * FROM products ORDER BY category, name")]
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(rows)


def public_catalog(db):
    products = []
    for row in db.execute("SELECT * FROM products ORDER BY category, name"):
        product = dict(row)
        is_active = (
            product["partnership_status"] == "approved"
            and product["affiliation_authorized"]
            and valid_url(product["affiliate_url"], https_only=True)
        )
        product["affiliate_url"] = product["affiliate_url"] if is_active else None
        product["merchant_url"] = product["merchant_url"] if is_active else None
        product["affiliate_link_active"] = is_active
        products.append(product)
    return products
