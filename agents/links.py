from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from catalog.catalog import valid_url


def verify_links(db, *, online=False, timeout=6, max_links=200):
    seen = set()
    results = []
    for row in db.execute(
        """SELECT product_id, source_url, official_site_url, affiliate_program_url,
        commission_source_url, affiliate_url, affiliation_authorized, partnership_status
        FROM products ORDER BY product_id"""
    ):
        for field in ("source_url", "official_site_url", "affiliate_program_url", "commission_source_url"):
            url = row[field]
            if url and url not in seen:
                seen.add(url)
                results.append({"product_id": row["product_id"], "field": field, "url": url})
        if (row["partnership_status"] == "approved" and row["affiliation_authorized"]
                and row["affiliate_url"] and row["affiliate_url"] not in seen):
            seen.add(row["affiliate_url"])
            results.append({
                "product_id": row["product_id"], "field": "affiliate_url",
                "url": row["affiliate_url"],
            })
        if len(results) >= max_links:
            break
    for result in results:
        if not valid_url(result["url"], https_only=result["field"] != "source_url"):
            result.update(status="invalid_url", detail="URL HTTPS invalide")
            continue
        if not online:
            result.update(status="syntax_valid", detail="Vérification HTTP non exécutée")
            continue
        try:
            request = Request(result["url"], method="HEAD", headers={"User-Agent": "TechSmartLife-LinkCheck/1.0"})
            with urlopen(request, timeout=timeout) as response:
                result.update(status="reachable" if response.status < 400 else "http_error",
                              detail=f"HTTP {response.status}")
        except HTTPError as exc:
            result.update(status="http_error", detail=f"HTTP {exc.code}")
        except (URLError, TimeoutError, OSError) as exc:
            result.update(status="unreachable", detail=type(exc).__name__)
    return results
