from flask import Flask, request, jsonify
from urllib.parse import urlparse
import requests

from blockchain import Blockchain, Block

app = Flask(__name__)
bc = Blockchain(difficulty=4)

neighbors = set()

@app.get("/explorer")
def explorer():
    return jsonify(bc.blocksExplorer())

@app.get("/chain")
def get_chain():
    return jsonify(bc.to_dict())

@app.get("/blocks/<idx_or_hash>")
def get_block(idx_or_hash):
    try:
        idx = int(idx_or_hash)
        b = bc.getBlock(idx)
    except ValueError:
        b = bc.getBlock(idx_or_hash)
    if not b:
        return jsonify({"error": "not found"}), 404
    return jsonify(b.to_dict())

@app.post("/blocks")
def post_block():
    payload = request.get_json(silent=True) or {}
    data = payload.get("data")
    if data is None:
        if not bc.mempool:
            return jsonify({"error": "no data or mempool empty"}), 400
        data = {"txs": bc.mempool.copy()}
        bc.mempool.clear()
    blk = bc.setBlock(data)
    return jsonify(blk.to_dict()), 201

@app.post("/mine")
def mine_only():
    payload = request.get_json(silent=True) or {}
    test_data = payload.get("data", "test")
    tmp = Block(len(bc.chain), bc.getLatestBlock().hash, test_data)
    bc.mineBlock(tmp)
    return jsonify(tmp.to_dict()), 200

@app.post("/tx")
def new_tx():
    payload = request.get_json(silent=True) or {}
    if not payload:
        return jsonify({"error": "empty body"}), 400
    bc.mempool.append(payload)
    return jsonify({"queued": len(bc.mempool)}), 201

@app.post("/nodes/register")
def register_nodes():
    payload = request.get_json(silent=True) or {}
    nodes = payload.get("nodes", [])
    if not isinstance(nodes, list) or not nodes:
        return jsonify({"error": "nodes must be a non-empty list"}), 400
    for n in nodes:
        parsed = urlparse(n)
        if parsed.scheme and parsed.netloc:
            neighbors.add(f"{parsed.scheme}://{parsed.netloc}")
    return jsonify({"neighbors": list(neighbors)}), 201

@app.get("/nodes")
def list_nodes():
    return jsonify({"neighbors": list(neighbors)})

@app.get("/nodes/resolve")
def consensus():
    longest = None
    max_len = len(bc.chain)
    for n in list(neighbors):
        try:
            r = requests.get(f"{n}/chain", timeout=5)
            if r.status_code == 200:
                foreign = r.json()
                length = foreign.get("length", 0)
                chain = foreign.get("chain", [])
                if length > max_len and bc.is_valid(chain):
                    max_len = length
                    longest = chain
        except Exception:
            continue
    if longest and bc.replace_chain(longest):
        return jsonify({"replaced": True, "length": len(bc.chain)})
    return jsonify({"replaced": False, "length": len(bc.chain)})

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=5000)
    args = p.parse_args()
    app.run(host="0.0.0.0", port=args.port, debug=False)
