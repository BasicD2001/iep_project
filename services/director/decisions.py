from bson import ObjectId

from serialization import utc_now


def apply_order(mongo_db, order):
    """Materializes an approved order into the assets collection: a BUY
    order inserts a new asset, a SELL order stamps selling price/date onto
    an existing one."""
    if order["order_type"] == "BUY":
        mongo_db.assets.insert_one({
            "name": order["name"],
            "categories": order["categories"],
            "buying_price": order["buying_price"],
            "buying_date": utc_now(),
            "info": order["info"],
        })
    else:
        mongo_db.assets.update_one(
            {"_id": ObjectId(order["id"])},
            {"$set": {"selling_price": order["selling_price"], "selling_date": utc_now()}},
        )
