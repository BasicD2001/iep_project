"""Build-time step: compiles OrderVoting.sol into an ABI+bytecode artifact
baked into the director image, so the running container never needs solc.

Invokes the solc binary directly (via --standard-json) instead of going
through py-solc-x, whose bundled binary index still points at the
decommissioned solc-bin.ethereum.org host.
"""
import json
import subprocess
from pathlib import Path

SOLC_BINARY = "/usr/local/bin/solc"
CONTRACT_PATH = Path(__file__).parent / "OrderVoting.sol"
OUTPUT_PATH = Path(__file__).parent.parent / "contract_artifact.json"


def main():
    source = CONTRACT_PATH.read_text(encoding="utf-8")
    standard_input = {
        "language": "Solidity",
        "sources": {"OrderVoting.sol": {"content": source}},
        "settings": {"outputSelection": {"*": {"*": ["abi", "evm.bytecode.object"]}}},
    }

    result = subprocess.run(
        [SOLC_BINARY, "--standard-json"],
        input=json.dumps(standard_input),
        capture_output=True,
        text=True,
        check=True,
    )
    output = json.loads(result.stdout)

    errors = [entry for entry in output.get("errors", []) if entry.get("severity") == "error"]
    if errors:
        raise RuntimeError("solc compilation failed:\n" + json.dumps(errors, indent=2))

    contract = output["contracts"]["OrderVoting.sol"]["OrderVoting"]
    bytecode = contract["evm"]["bytecode"]["object"]
    if not bytecode.startswith("0x"):
        bytecode = "0x" + bytecode

    OUTPUT_PATH.write_text(json.dumps({
        "abi": contract["abi"],
        "bytecode": bytecode,
    }), encoding="utf-8")


if __name__ == "__main__":
    main()
