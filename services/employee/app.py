from bson import ObjectId
from bson.errors import InvalidId
from flask import Flask, jsonify, request
from flask_jwt_extended import JWTManager

from config import Config
from datastores import connect_mongo, connect_redis
from jwt_auth import role_required
from orders import create_buy_order, create_sell_order
from search import build_query, serialize_asset
from validation import ValidationError, is_valid_object_id, require_field


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    JWTManager(app)

    mongo_db = connect_mongo(app.config["MONGO_URI"], app.config["MONGO_DATABASE"])
    redis_client = connect_redis(app.config["REDIS_HOST"], app.config["REDIS_PORT"])

    register_routes(app, mongo_db, redis_client)
    return app


def register_routes(app, mongo_db, redis_client):
    @app.get("/health")
    def health():
        return "", 200

    @app.post("/search")
    @role_required("EMPLOYEE_ROLE")
    def search():
        body = request.get_json(silent=True) or {}
        query = build_query(body)
        assets = [serialize_asset(document) for document in mongo_db.assets.find(query)]
        return jsonify(assets=assets), 200

    @app.post("/create_buy_order")
    @role_required("EMPLOYEE_ROLE")
    def create_buy_order_route():
        body = request.get_json(silent=True) or {}
        try:
            name = require_field(body, "name")
            categories = require_field(body, "categories")
            buying_price = require_field(body, "buying_price")
            info = require_field(body, "info")

            if not isinstance(categories, list) or len(categories) == 0:
                raise ValidationError("Categories list is empty.")
            if not _is_positive_number(buying_price):
                raise ValidationError("Invalid buying price.")
        except ValidationError as error:
            return jsonify(message=str(error)), 400

        create_buy_order(redis_client, name, categories, buying_price, info)
        return "", 200

    @app.post("/create_sell_order")
    @role_required("EMPLOYEE_ROLE")
    def create_sell_order_route():
        body = request.get_json(silent=True) or {}
        try:
            asset_id = require_field(body, "id")
            if not is_valid_object_id(asset_id) or not _asset_exists(mongo_db, asset_id):
                raise ValidationError("Invalid id.")

            selling_price = require_field(body, "selling_price")
            if not _is_positive_number(selling_price):
                raise ValidationError("Invalid selling price.")
        except ValidationError as error:
            return jsonify(message=str(error)), 400

        create_sell_order(redis_client, asset_id, selling_price)
        return "", 200


def _is_positive_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value > 0


def _asset_exists(mongo_db, asset_id):
    try:
        return mongo_db.assets.find_one({"_id": ObjectId(asset_id)}) is not None
    except InvalidId:
        return False


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
