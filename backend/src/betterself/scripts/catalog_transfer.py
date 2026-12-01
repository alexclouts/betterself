import gzip
import json
import sys
from collections.abc import Iterator

from sqlalchemy import func, select

from betterself.core.database import engine
from betterself.models.catalog_models import PRODUCT_COLUMNS, products, replace_catalog

"""
Copie le catalogue d'une base à une autre, sans refaire l'import Open Food Facts
(build_catalog) : utile pour remplir la base de production à partir de celle de
développement. Le fichier ne contient que les colonnes de PRODUCT_COLUMNS ; les
colonnes de recherche sont recalculées à l'import, comme dans build_catalog.

Usage (depuis backend/, la base est celle de DATABASE_URL) :
    uv run python -m betterself.scripts.catalog_transfer export catalogue.jsonl.gz
    uv run python -m betterself.scripts.catalog_transfer import catalogue.jsonl.gz
"""

USAGE = "Usage : python -m betterself.scripts.catalog_transfer (export|import) <fichier.jsonl.gz>"


def export_catalog(path: str) -> int:
    columns = [products.c[name] for name in PRODUCT_COLUMNS]
    count = 0
    with engine.connect() as connection, gzip.open(path, "wt", encoding="utf-8") as file:
        result = connection.execution_options(stream_results=True).execute(
            select(*columns).order_by(products.c.code)
        )
        for row in result:
            file.write(json.dumps(list(row), ensure_ascii=False) + "\n")
            count += 1
    return count


def read_rows(path: str) -> Iterator[tuple]:
    with gzip.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            yield tuple(json.loads(line))


# Le nouveau catalogue remplace l'ancien d'un seul coup (voir replace_catalog).
def import_catalog(path: str) -> int:
    with engine.begin() as connection:
        replace_catalog(connection, read_rows(path))
        return connection.scalar(select(func.count()).select_from(products))


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in ("export", "import"):
        sys.exit(USAGE)
    action, path = sys.argv[1], sys.argv[2]
    if action == "export":
        print(f"{export_catalog(path)} produits exportés vers {path}")
    else:
        print(f"Catalogue remplacé : {import_catalog(path)} produits")


if __name__ == "__main__":
    main()
