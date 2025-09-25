# Decentralized Blockchain (Array-based, PoW)

- In-memory blockchain (`list`) with Proof-of-Work (leading zeros).
- Flask node: peer registration + longest-valid-chain consensus.
- Endpoints: `/explorer`, `/chain`, `/blocks/{index_or_hash}`, `/tx`, `/blocks`, `/mine`, `/nodes/register`, `/nodes`, `/nodes/resolve`.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
python node.py --port 5000
python node.py --port 5001
python node.py --port 5002
