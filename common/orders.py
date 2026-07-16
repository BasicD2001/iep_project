"""Pending buy/sell orders, held in Redis between employee submission and
director decision. Written by the employee service, read/removed by the
director service.
"""
import json
import uuid as uuid_module

PENDING_SET_KEY = "orders:pending"


def _order_key(order_id):
    return f"order:{order_id}"


def _store(redis_client, order_id, payload):
    redis_client.set(_order_key(order_id), json.dumps(payload))
    redis_client.sadd(PENDING_SET_KEY, order_id)


def create_buy_order(redis_client, name, categories, buying_price, info):
    order_id = str(uuid_module.uuid4())
    _store(redis_client, order_id, {
        "order_type": "BUY",
        "name": name,
        "categories": categories,
        "buying_price": buying_price,
        "info": info,
    })
    return order_id


def create_sell_order(redis_client, asset_id, selling_price):
    order_id = str(uuid_module.uuid4())
    _store(redis_client, order_id, {
        "order_type": "SELL",
        "id": asset_id,
        "selling_price": selling_price,
    })
    return order_id


def get_pending_orders(redis_client):
    orders = []
    for order_id in redis_client.smembers(PENDING_SET_KEY):
        order = get_pending_order(redis_client, order_id)
        if order is not None:
            orders.append(order)
    return orders


def get_pending_order(redis_client, order_id):
    raw = redis_client.get(_order_key(order_id))
    if raw is None:
        redis_client.srem(PENDING_SET_KEY, order_id)
        return None
    payload = json.loads(raw)
    payload["uuid"] = order_id
    return payload


def remove_pending_order(redis_client, order_id):
    redis_client.delete(_order_key(order_id))
    redis_client.srem(PENDING_SET_KEY, order_id)


CONTRACT_ADDRESS_HASH_KEY = "orders:contract_addresses"


def set_order_contract_address(redis_client, order_id, contract_address):
    """Tracks which on-chain voting contract belongs to which pending order.

    Kept separate from the order payload itself so it never leaks into the
    /pending_orders response, whose field set is spec-fixed.
    """
    redis_client.hset(CONTRACT_ADDRESS_HASH_KEY, order_id, contract_address)


def get_orders_with_contract_addresses(redis_client):
    return redis_client.hgetall(CONTRACT_ADDRESS_HASH_KEY)


def clear_order_contract_address(redis_client, order_id):
    redis_client.hdel(CONTRACT_ADDRESS_HASH_KEY, order_id)


def is_valid_uuid(value):
    if not isinstance(value, str):
        return False
    try:
        uuid_module.UUID(value)
        return True
    except ValueError:
        return False
