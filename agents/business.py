from catalog.catalog import SCORE_EVIDENCE, WEIGHTS


def rank_opportunities(db):
    results = []
    for row in db.execute("SELECT * FROM products"):
        product = dict(row)
        used = {}
        missing = []
        weighted_total = weight_total = 0.0
        for field, weight in WEIGHTS.items():
            raw = product.get(field)
            if raw is None:
                missing.append(field)
                continue
            score = float(raw)
            if field == "competition_score":
                score = 5 - score
            used[field] = {
                "observed_score_0_to_5": float(raw),
                "normalized_score_0_to_5": round(score, 2),
                "weight": weight,
                "evidence": product[SCORE_EVIDENCE[field]],
                "source_url": product["source_url"],
            }
            weighted_total += score / 5 * weight
            weight_total += weight
        commission = product["commission_rate"]
        results.append({
            "product_id": product["product_id"],
            "name": product["name"],
            "category": product["category"],
            "source_url": product["source_url"],
            "official_site_url": product["official_site_url"],
            "score": round(weighted_total / weight_total * 100, 1) if weight_total else None,
            "coverage_percent": round(weight_total, 1),
            "criteria_used": used,
            "missing_data": missing,
            "commercial_terms": {
                "commission_rate_percent": commission,
                "commission_type": product["commission_type"],
                "commission_duration_months": product["commission_duration_months"],
                "commission_source_url": product["commission_source_url"] or None,
            },
            "warning": "Classement éditorial indicatif; la commission n'influence pas le score. Aucune rentabilité n'est garantie.",
        })
    return sorted(results, key=lambda item: (
        item["score"] is not None,
        item["score"] if item["score"] is not None else -1,
        item["name"].casefold(),
    ), reverse=True)


def rank_report(db):
    return {
        "method": "Moyenne pondérée des seuls critères renseignés; concurrence faible = meilleur score. Les commissions sont affichées séparément et exclues du classement.",
        "weights": WEIGHTS,
        "results": rank_opportunities(db),
    }


def business_metrics(db):
    return {
        "programs_identified": db.execute("SELECT count(*) FROM products").fetchone()[0],
        "partnerships_approved": db.execute(
            "SELECT count(*) FROM products WHERE partnership_status='approved'"
        ).fetchone()[0],
        "active_affiliate_links": db.execute(
            """SELECT count(*) FROM products
            WHERE partnership_status='approved' AND affiliation_authorized=1
            AND affiliate_url LIKE 'https://%'"""
        ).fetchone()[0],
    }


def stale_programs(db, max_age_days=30, today=None):
    from datetime import date, datetime, timedelta

    reference = today or date.today()
    if isinstance(reference, datetime):
        reference = reference.date()
    cutoff = reference - timedelta(days=max_age_days)
    stale = []
    for row in db.execute("SELECT product_id, name, observed_at FROM products"):
        try:
            verified = date.fromisoformat(row["observed_at"][:10])
        except ValueError:
            verified = None
        if verified is None or verified < cutoff:
            stale.append({
                "product_id": row["product_id"],
                "name": row["name"],
                "verified_at": row["observed_at"] or None,
            })
    return stale
