# Stage 1: compile the voting contract. Downloads a real solc binary
# directly (py-solc-x's bundled index still points at the decommissioned
# solc-bin.ethereum.org host), so this stays isolated from the runtime image.
FROM python:3.11-slim AS contract-builder

ARG SOLC_VERSION=v0.8.19+commit.7dd6d404
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL -o /usr/local/bin/solc "https://binaries.soliditylang.org/linux-amd64/solc-linux-amd64-${SOLC_VERSION}" \
    && chmod +x /usr/local/bin/solc

WORKDIR /build
COPY services/director/contracts/ contracts/
RUN python contracts/compile.py

# Stage 2: runtime image.
FROM python:3.11-slim

WORKDIR /app

COPY services/director/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY common/*.py ./
COPY services/director/*.py ./
COPY --from=contract-builder /build/contract_artifact.json ./

EXPOSE 5002
CMD ["gunicorn", "--workers", "1", "--bind", "0.0.0.0:5002", "app:app"]
