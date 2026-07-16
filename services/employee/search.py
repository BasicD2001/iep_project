import re

from serialization import iso_date, parse_iso_date


def build_query(body):
    """Translates a /search request body into a MongoDB filter document.

    Every field is optional; when several are given they combine with AND
    semantics (including multiple info_filters entries).
    """
    conditions = []

    name = body.get("name")
    if name:
        conditions.append({"name": {"$regex": re.escape(name)}})

    category = body.get("category")
    if category:
        conditions.append({"categories": category})

    buying_date = body.get("buying_date")
    if buying_date:
        conditions.append({"buying_date": {"$gt": parse_iso_date(buying_date)}})

    selling_date = body.get("selling_date")
    if selling_date:
        conditions.append({"selling_date": {"$exists": True, "$lt": parse_iso_date(selling_date)}})

    for info_filter in body.get("info_filters") or []:
        field = info_filter["field"]
        operator = info_filter["operator"]
        value = info_filter["value"]
        conditions.append({f"info.{field}": {f"${operator}": value}})

    return {"$and": conditions} if conditions else {}


def serialize_asset(document):
    asset = {
        "id": str(document["_id"]),
        "name": document["name"],
        "categories": document["categories"],
        "buying_date": iso_date(document["buying_date"]),
        "buying_price": document["buying_price"],
        "info": document.get("info", {}),
    }
    if "selling_price" in document:
        asset["selling_price"] = document["selling_price"]
        asset["selling_date"] = iso_date(document["selling_date"])
    return asset
