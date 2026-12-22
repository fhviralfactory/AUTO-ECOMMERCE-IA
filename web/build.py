import json
import shutil
from pathlib import Path

from agents.business import rank_opportunities
from catalog.catalog import public_catalog


def build_site(db, output_dir="build/site"):
    output = Path(output_dir)
    static = Path(__file__).parent / "static"
    output.mkdir(parents=True, exist_ok=True)
    for path in static.iterdir():
        target = output / path.name
        if path.is_dir():
            shutil.copytree(path, target, dirs_exist_ok=True)
        else:
            shutil.copy2(path, target)
    data_dir = output / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    products = public_catalog(db)
    (data_dir / "catalog.json").write_text(
        json.dumps(products, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (data_dir / "ranking.json").write_text(
        json.dumps(rank_opportunities(db), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return {"products": len(products), "output": str(output)}
