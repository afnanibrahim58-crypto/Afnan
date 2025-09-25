import hashlib, json, time
from typing import Any, Dict, List, Optional, Union

class Block:
    def __init__(self, index: int, prev_hash: str, data: Any,
                 timestamp: Optional[int] = None, nonce: int = 0):
        self.index = index
        self.prev_hash = prev_hash
        self.data = data
        self.timestamp = timestamp or int(time.time())
        self.nonce = nonce
        self.hash = self.calculate_hash()

    def calculate_hash(self) -> str:
        payload = f"{self.index}|{self.prev_hash}|{json.dumps(self.data, sort_keys=True)}|{self.timestamp}|{self.nonce}"
        return hashlib.sha256(payload.encode()).hexdigest()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "index": self.index,
            "prev_hash": self.prev_hash,
            "data": self.data,
            "timestamp": self.timestamp,
            "nonce": self.nonce,
            "hash": self.hash,
        }

class Blockchain:
    """سلسلة كتل لا-مركزية على الذاكرة (list) مع إثبات عمل بسيط"""
    def __init__(self, difficulty: int = 4):
        self.chain: List[Block] = []
        self.difficulty = difficulty
        self.mempool: List[Any] = []  # معاملات/بيانات تنتظر التعدين
        self._create_genesis()

    def _create_genesis(self):
        g = Block(0, "0"*64, {"genesis": True}, timestamp=1730000000, nonce=0)
        self.mineBlock(g)  # التزام بقيد الصعوبة
        self.chain.append(g)

    def getLatestBlock(self) -> Block:
        return self.chain[-1]

    # === الدوال المطلوبة ===
    def mineBlock(self, block: 'Block') -> 'Block':
        target = "0"*self.difficulty
        while not block.hash.startswith(target):
            block.nonce += 1
            block.hash = block.calculate_hash()
        return block

    def setBlock(self, data: Any) -> 'Block':
        prev = self.getLatestBlock()
        b = Block(len(self.chain), prev.hash, data)
        self.mineBlock(b)
        self.chain.append(b)
        return b

    def getBlock(self, query: Union[int, str]) -> Optional['Block']:
        if isinstance(query, int):
            return self.chain[query] if 0 <= query < len(self.chain) else None
        if isinstance(query, str):
            for b in self.chain:
                if b.hash == query:
                    return b
        return None

    def blocksExplorer(self) -> List[Dict[str, Any]]:
        return [
            {
                "index": b.index,
                "time": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(b.timestamp)),
                "hash": b.hash,
                "prev": b.prev_hash,
                "nonce": b.nonce,
                "data": b.data,
            } for b in self.chain
        ]

    # === أدوات سلامة وإجماع ===
    def is_valid(self, chain: Optional[List[Dict[str, Any]]] = None) -> bool:
        """تحقق من سلسلة محوّلة لقواميس أو من السلسلة الحالية"""
        def _valid(lst: List[Dict[str, Any]]) -> bool:
            if not lst: return False
            for i in range(1, len(lst)):
                curr, prev = lst[i], lst[i-1]
                payload = f"{curr['index']}|{curr['prev_hash']}|{json.dumps(curr['data'], sort_keys=True)}|{curr['timestamp']}|{curr['nonce']}"
                calc = hashlib.sha256(payload.encode()).hexdigest()
                if curr["hash"] != calc: return False
                if curr["prev_hash"] != prev["hash"]: return False
                if not curr["hash"].startswith("0"*self.difficulty): return False
            return True

        if chain is None:
            return _valid([b.to_dict() for b in self.chain])
        return _valid(chain)

    def replace_chain(self, new_chain: List[Dict[str, Any]]) -> bool:
        """اعتماد أطول سلسلة صالحة (قانون الإجماع البسيط)"""
        if len(new_chain) <= len(self.chain): return False
        if not self.is_valid(new_chain): return False
        rebuilt: List[Block] = []
        for blk in new_chain:
            rebuilt.append(Block(
                blk["index"], blk["prev_hash"], blk["data"],
                timestamp=blk["timestamp"], nonce=blk["nonce"]
            ))
            rebuilt[-1].hash = blk["hash"]
        self.chain = rebuilt
        return True

    def to_dict(self) -> Dict[str, Any]:
        return {"length": len(self.chain), "difficulty": self.difficulty,
                "chain": [b.to_dict() for b in self.chain]}
