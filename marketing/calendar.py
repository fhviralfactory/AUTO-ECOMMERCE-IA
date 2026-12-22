import json
from datetime import date, timedelta
from pathlib import Path


CHANNELS = ("tiktok", "youtube_shorts", "instagram_reels", "facebook_reels")


def generate_calendar(db, output_path, *, start_date=None, days=28):
    if days < 1 or days > 90:
        raise ValueError("days doit être compris entre 1 et 90")
    start = start_date or date.today()
    products = [dict(row) for row in db.execute(
        "SELECT product_id, name, category, source_url FROM products ORDER BY product_id"
    )]
    entries = []
    if products:
        for offset in range(days):
            current = start + timedelta(days=offset)
            if current.weekday() >= 5:
                continue
            product = products[len(entries) % len(products)]
            channel = CHANNELS[len(entries) % len(CHANNELS)]
            entries.append({
                "proposed_date": current.isoformat(),
                "channel": channel,
                "product_id": product["product_id"],
                "format": "short_video_or_post",
                "editorial_angle": "présentation factuelle à partir des sources, sans promesse de performance",
                "content_draft": (
                    f"Découverte à vérifier : {product['name']} ({product['category']}). "
                    "Consulter l'éditeur et les sources officielles avant publication."
                ),
                "source_url": product["source_url"],
                "status": "draft",
                "approval_required": True,
                "publish_authorized": False,
            })
    payload = {
        "notice": "Calendrier indicatif de brouillons; aucune publication n'est planifiée ou autorisée.",
        "start_date": start.isoformat(),
        "days": days,
        "entries": entries,
    }
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(entries)
