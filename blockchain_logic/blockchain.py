import hashlib
import json
import os
import time


class BloodBlockchain:
    def __init__(self):
        self.storage_path = os.path.join(os.path.dirname(__file__), "blockchain_data.json")
        self.chain = []
        self._load_chain()
        self._ensure_current_hashes()
        if not self.chain:
            # Create Genesis Block
            self.create_block(previous_hash="0", data={"event_type": "GENESIS", "payload": "Initial System Block"})

    def _load_chain(self):
        if os.path.exists(self.storage_path):
            try:
                with open(self.storage_path, "r", encoding="utf-8") as file:
                    data = json.load(file)
                    if isinstance(data, list):
                        self.chain = data
            except (json.JSONDecodeError, OSError):
                self.chain = []

    def _ensure_current_hashes(self):
        """Backfill current_hash for legacy JSON blocks (old schema had proof, no current_hash)."""
        changed = False
        for block in self.chain:
            if not block.get("current_hash"):
                # Same rule as create_block: digest = SHA256(JSON(block)) before current_hash existed
                block["current_hash"] = self.hash(block)
                changed = True
        if changed:
            self._save_chain()

    def _save_chain(self):
        with open(self.storage_path, "w", encoding="utf-8") as file:
            json.dump(self.chain, file, indent=2)

    def create_block(self, previous_hash, data):
        block = {
            "index": len(self.chain) + 1,
            "timestamp": time.ctime(),
            "previous_hash": previous_hash,
            "data": data,
        }
        block["current_hash"] = self.hash(block)
        self.chain.append(block)
        self._save_chain()
        return block

    def get_last_block(self):
        return self.chain[-1]

    def hash(self, block):
        encoded_block = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(encoded_block).hexdigest()

# Global instance
blood_blockchain = BloodBlockchain()