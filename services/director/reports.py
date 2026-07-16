def compute_statistics(mongo_db):
    """Per-category spend/earnings, computed entirely via a Mongo aggregation
    pipeline (per the project spec's requirement to push processing into
    database queries wherever possible).

    An asset belonging to several categories contributes its buying_price to
    every one of them (via $unwind before $group), and its selling_price too,
    but only once it's actually been sold ($ifNull treats a missing
    selling_price as 0).
    """
    pipeline = [
        {"$unwind": "$categories"},
        {"$group": {
            "_id": "$categories",
            "spent": {"$sum": "$buying_price"},
            "earned": {"$sum": {"$ifNull": ["$selling_price", 0]}},
        }},
        {"$project": {"_id": 0, "category": "$_id", "spent": 1, "earned": 1}},
        {"$sort": {"earned": -1, "spent": 1, "category": 1}},
    ]
    return list(mongo_db.assets.aggregate(pipeline))
