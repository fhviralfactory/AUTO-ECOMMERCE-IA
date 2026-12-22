import csv
import hashlib
from datetime import datetime, timezone
from pathlib import Path


CHANNELS = ("tiktok", "instagram_reels", "facebook_reels", "youtube_shorts")


def enqueue_draft(db, channel, product_id, content):
    if channel not in CHANNELS:
        raise ValueError(f"Canal non pris en charge: {channel}")
    if not db.execute("SELECT 1 FROM products WHERE product_id=?", (product_id,)).fetchone():
        raise ValueError(f"Produit introuvable: {product_id}")
    content = content.strip()
    if not content:
        raise ValueError("Le contenu ne peut pas être vide")
    draft_id = hashlib.sha256(f"{channel}|{product_id}|{content}".encode()).hexdigest()
    db.execute(
        """INSERT OR IGNORE INTO social_drafts
        (draft_id, channel, product_id, content, created_at, status)
        VALUES (?, ?, ?, ?, ?, 'draft')""",
        (draft_id, channel, product_id, content, datetime.now(timezone.utc).isoformat()),
    )
    db.commit()
    return draft_id


def queue_product_drafts(db):
    queued = 0
    for row in db.execute("SELECT * FROM products ORDER BY product_id").fetchall():
        for channel in CHANNELS:
            content = (
                f"Découverte à vérifier : {row['name']} ({row['category']}). "
                "Consultez les sources officielles. Brouillon soumis à validation."
            )
            previous = db.execute(
                "SELECT count(*) FROM social_drafts WHERE channel=? AND product_id=?",
                (channel, row["product_id"]),
            ).fetchone()[0]
            enqueue_draft(db, channel, row["product_id"], content)
            if previous == 0:
                queued += 1
    return queued


def export_queue(db, output_path):
    rows = db.execute(
        "SELECT * FROM social_drafts WHERE status='draft' ORDER BY created_at, channel"
    ).fetchall()
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=(
            "draft_id", "channel", "product_id", "content", "created_at", "status",
        ))
        writer.writeheader()
        writer.writerows(dict(row) for row in rows)
    return len(rows)
