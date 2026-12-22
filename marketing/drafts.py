import json
from datetime import datetime, timezone
from pathlib import Path


def product_drafts(product):
    price = (
        f"Prix public relevé : {product['price_eur']:.2f} €."
        if product["price_eur"] is not None else "Prix public : non disponible."
    )
    commission = (
        f"Commission déclarée : {product['commission_rate']:g}% "
        f"({product['commission_type']})."
        if product["commission_rate"] is not None
        else "Conditions de commission : non disponibles."
    )
    source = product["source_url"]
    title = product["name"]
    usage = product["category"]
    return [
        {
            "type": "seo_article",
            "title": f"Découvrir {title} : informations et sources",
            "body": (
                f"{title} est répertorié dans la catégorie {usage}. "
                f"{price} {commission} "
                "Vérifiez les fonctionnalités, tarifs et conditions actuels sur les sites officiels."
            ),
        },
        {
            "type": "comparison_entry",
            "title": title,
            "body": json.dumps({
                "category": usage,
                "price_eur": product["price_eur"],
                "commission_rate_percent": product["commission_rate"],
                "commission_type": product["commission_type"],
                "commission_duration_months": product["commission_duration_months"],
                "eligibility_conditions": product["eligibility_conditions"] or None,
                "payment_terms": product["payment_terms"] or None,
                "accepted_countries": product["accepted_countries"] or None,
                "source_url": source,
                "verified_at": product["observed_at"],
                "ranking_note": "Les conditions commerciales sont affichées séparément du score éditorial.",
            }, ensure_ascii=False),
        },
        {
            "type": "tutorial_outline",
            "title": f"Guide de vérification : {title}",
            "body": (
                "1. Consultez le site officiel et vérifiez les fonctionnalités présentées. "
                "2. Vérifiez le prix et les conditions applicables en France. "
                "3. Consultez la source des informations avant de vous inscrire."
            ),
        },
        {
            "type": "short_video_script",
            "title": f"Présentation à préparer : {title}",
            "body": (
                f"Présenter {title} dans l'univers {usage}. "
                "Ne montrer que des fonctions constatées et des médias autorisés. "
                f"Vérifier les informations à la source : {source}"
            ),
        },
        {
            "type": "social_post",
            "title": f"À explorer : {title}",
            "body": (
                f"Découverte d'un outil classé en {usage}. "
                "Consultez les informations à jour auprès de l'éditeur. "
                "Brouillon à relire; toute mention commerciale et tout lien affilié "
                "doivent être vérifiés avant publication."
            ),
        },
    ]


def generate_drafts(db, output_path):
    all_drafts = []
    for row in db.execute("SELECT * FROM products ORDER BY product_id"):
        product = dict(row)
        for draft in product_drafts(product):
            all_drafts.append({
                "product_id": product["product_id"],
                **draft,
                "source_url": product["source_url"],
                "status": "draft",
                "approval_required": True,
            })
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "notice": "Brouillons fondés uniquement sur les données importées; validation humaine requise.",
        "drafts": all_drafts,
    }
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(all_drafts)
