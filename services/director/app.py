import threading

from flask import Flask, jsonify, request
from flask_jwt_extended import JWTManager
from web3 import Web3

from blockchain import VotingChain
from config import Config
from datastores import connect_mongo, connect_redis
from decisions import apply_order
from jwt_auth import role_required
from orders import (
    clear_order_contract_address,
    get_orders_with_contract_addresses,
    get_pending_order,
    get_pending_orders,
    is_valid_uuid,
    remove_pending_order,
    set_order_contract_address,
)
from reports import compute_statistics
from validation import ValidationError, require_field


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    JWTManager(app)

    mongo_db = connect_mongo(app.config["MONGO_URI"], app.config["MONGO_DATABASE"])
    redis_client = connect_redis(app.config["REDIS_HOST"], app.config["REDIS_PORT"])

    voting_chain = None
    if app.config["BLOCKCHAIN_ENABLED"]:
        voting_chain = VotingChain(app.config["PROVIDER_URL"])
        _resume_watching(voting_chain, redis_client)
        _start_poller(voting_chain, mongo_db, redis_client)

    register_routes(app, mongo_db, redis_client, voting_chain)
    return app


def _resume_watching(voting_chain, redis_client):
    """Re-attaches the poller to contracts deployed before a restart."""
    for order_uuid, contract_address in get_orders_with_contract_addresses(redis_client).items():
        voting_chain.watch(contract_address, order_uuid)


def _start_poller(voting_chain, mongo_db, redis_client):
    def on_resolved(order_uuid, approved):
        order = get_pending_order(redis_client, order_uuid)
        if order is not None:
            if approved:
                apply_order(mongo_db, order)
            remove_pending_order(redis_client, order_uuid)
        clear_order_contract_address(redis_client, order_uuid)

    thread = threading.Thread(target=voting_chain.run_poll_loop, args=(on_resolved,), daemon=True)
    thread.start()


def register_routes(app, mongo_db, redis_client, voting_chain):
    @app.get("/health")
    def health():
        return "", 200

    @app.get("/pending_orders")
    @role_required("DIRECTOR_ROLE")
    def pending_orders():
        return jsonify(orders=get_pending_orders(redis_client)), 200

    @app.post("/decision")
    @role_required("DIRECTOR_ROLE")
    def decision():
        body = request.get_json(silent=True) or {}
        blockchain_enabled = app.config["BLOCKCHAIN_ENABLED"]
        try:
            order_uuid = require_field(body, "uuid")
            if not is_valid_uuid(order_uuid):
                raise ValidationError("Invalid uuid.")

            order = get_pending_order(redis_client, order_uuid)
            if order is None:
                raise ValidationError("Invalid uuid.")

            if blockchain_enabled:
                voters = _validate_voters(body)
            else:
                approved = require_field(body, "approved")
                if not isinstance(approved, bool):
                    raise ValidationError("Invalid decision.")
        except ValidationError as error:
            return jsonify(message=str(error)), 400

        if blockchain_enabled:
            contract_address = voting_chain.deploy_voting_contract(voters)
            set_order_contract_address(redis_client, order_uuid, contract_address)
            voting_chain.watch(contract_address, order_uuid)
            approve_tx, reject_tx = voting_chain.build_vote_transactions(contract_address)
            return jsonify(approve_transaction=approve_tx, reject_transaction=reject_tx), 200

        if approved:
            apply_order(mongo_db, order)
        remove_pending_order(redis_client, order_uuid)
        return "", 200

    @app.get("/report")
    @role_required("DIRECTOR_ROLE")
    def report():
        return jsonify(statistics=compute_statistics(mongo_db)), 200


def _validate_voters(body):
    voters = require_field(body, "voters")
    if not isinstance(voters, list) or len(voters) == 0:
        raise ValidationError("Field voters is missing.")
    if not all(Web3.is_address(address) for address in voters):
        raise ValidationError("Invalid voter address.")
    if len(voters) % 2 == 0:
        raise ValidationError("Even number of voters.")
    return voters


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
