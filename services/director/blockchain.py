"""Ethereum-backed majority voting for director decisions.

Deploys one OrderVoting contract per decision, hands back unsigned vote
transactions for the caller to sign, and polls each active contract in a
background thread until it resolves -- at which point `on_resolved` is
invoked to apply the outcome to Mongo/Redis.
"""
import json
import threading
import time
from pathlib import Path

from web3 import Web3

from waiting import retry_until_ready

_ARTIFACT_PATH = Path(__file__).parent / "contract_artifact.json"


class VotingChain:
    def __init__(self, provider_url, poll_interval_seconds=2):
        self.web3 = Web3(Web3.HTTPProvider(provider_url))
        artifact = json.loads(_ARTIFACT_PATH.read_text(encoding="utf-8"))
        self._abi = artifact["abi"]
        self._bytecode = artifact["bytecode"]
        # Ganache may still be starting up when this container boots; retry
        # until it actually answers RPC calls instead of failing fast.
        self._payer = retry_until_ready(lambda: self.web3.eth.accounts[0])
        self._poll_interval_seconds = poll_interval_seconds
        self._lock = threading.Lock()
        self._active_contracts = {}  # contract_address -> order_uuid

    def deploy_voting_contract(self, voter_addresses):
        checksum_voters = [Web3.to_checksum_address(address) for address in voter_addresses]
        contract = self.web3.eth.contract(abi=self._abi, bytecode=self._bytecode)
        tx_hash = contract.constructor(checksum_voters).transact({"from": self._payer})
        receipt = self.web3.eth.wait_for_transaction_receipt(tx_hash)
        return receipt.contractAddress

    def build_vote_transactions(self, contract_address):
        contract = self.web3.eth.contract(address=contract_address, abi=self._abi)
        base = {"to": contract_address}
        return (
            {**base, "data": contract.encodeABI(fn_name="vote", args=[True])},
            {**base, "data": contract.encodeABI(fn_name="vote", args=[False])},
        )

    def get_status(self, contract_address):
        contract = self.web3.eth.contract(address=contract_address, abi=self._abi)
        ended, approved = contract.functions.status().call()
        return ended, approved

    def watch(self, contract_address, order_uuid):
        with self._lock:
            self._active_contracts[contract_address] = order_uuid

    def run_poll_loop(self, on_resolved):
        while True:
            time.sleep(self._poll_interval_seconds)
            with self._lock:
                contracts = list(self._active_contracts.items())

            for contract_address, order_uuid in contracts:
                try:
                    ended, approved = self.get_status(contract_address)
                except Exception:
                    continue
                if not ended:
                    continue
                with self._lock:
                    self._active_contracts.pop(contract_address, None)
                on_resolved(order_uuid, approved)
