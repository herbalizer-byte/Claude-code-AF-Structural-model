"""Merkle tree implementation for audit trail verification."""

import hashlib
from typing import List, Dict, Optional, Tuple


class MerkleTree:
    """
    Merkle tree implementation for creating cryptographic proofs of audit events.

    Uses SHA-256 for hashing and supports:
    - Building trees from a list of content hashes
    - Generating inclusion proofs for any leaf
    - Verifying inclusion proofs
    """

    def __init__(self, leaves: List[str]):
        """
        Initialize a Merkle tree from a list of leaf hashes.

        Args:
            leaves: List of hex-encoded SHA-256 hashes (content hashes)

        Raises:
            ValueError: If leaves list is empty
        """
        if not leaves:
            raise ValueError("Cannot create Merkle tree with empty leaves list")

        self.leaves = [leaf.lower() for leaf in leaves]
        self.tree = self._build_tree()
        self.root = self.tree[-1][0] if self.tree else None

    def _hash_pair(self, left: str, right: str) -> str:
        """
        Hash a pair of nodes together.

        Args:
            left: Left node hash (hex string)
            right: Right node hash (hex string)

        Returns:
            Combined hash as hex string
        """
        # Ensure consistent ordering for deterministic results
        combined = left + right
        return hashlib.sha256(combined.encode()).hexdigest()

    def _build_tree(self) -> List[List[str]]:
        """
        Build the complete Merkle tree.

        Returns:
            List of levels, where each level is a list of hashes
            Index 0 is the leaf level, last index is the root
        """
        tree = [self.leaves[:]]  # Copy leaves to first level

        current_level = self.leaves[:]

        while len(current_level) > 1:
            next_level = []

            # Process pairs
            for i in range(0, len(current_level), 2):
                left = current_level[i]

                # If odd number of nodes, duplicate the last one
                if i + 1 < len(current_level):
                    right = current_level[i + 1]
                else:
                    right = current_level[i]

                parent = self._hash_pair(left, right)
                next_level.append(parent)

            tree.append(next_level)
            current_level = next_level

        return tree

    def get_root(self) -> str:
        """
        Get the Merkle root.

        Returns:
            Hex-encoded root hash
        """
        return self.root

    def get_proof(self, leaf_hash: str) -> Optional[List[Dict[str, str]]]:
        """
        Generate an inclusion proof for a given leaf hash.

        Args:
            leaf_hash: The leaf hash to generate proof for

        Returns:
            List of proof elements, where each element is a dict with:
            - 'hash': the sibling hash
            - 'position': 'left' or 'right' indicating where the sibling should be placed
            Returns None if leaf_hash is not in the tree
        """
        leaf_hash = leaf_hash.lower()

        # Find the index of the leaf
        try:
            leaf_index = self.leaves.index(leaf_hash)
        except ValueError:
            return None

        proof = []
        current_index = leaf_index

        # Traverse up the tree
        for level in range(len(self.tree) - 1):
            current_level = self.tree[level]

            # Determine sibling index and position
            if current_index % 2 == 0:
                # Current node is on the left
                sibling_index = current_index + 1
                position = 'right'
            else:
                # Current node is on the right
                sibling_index = current_index - 1
                position = 'left'

            # Get sibling hash (handle odd number of nodes)
            if sibling_index < len(current_level):
                sibling_hash = current_level[sibling_index]
            else:
                # Odd number of nodes, use current node as sibling (duplicate)
                sibling_hash = current_level[current_index]

            proof.append({
                'hash': sibling_hash,
                'position': position
            })

            # Move to parent index
            current_index = current_index // 2

        return proof

    @staticmethod
    def verify_proof(leaf_hash: str, proof: List[Dict[str, str]], root: str) -> bool:
        """
        Verify an inclusion proof.

        Args:
            leaf_hash: The leaf hash to verify
            proof: The inclusion proof (list of sibling hashes with positions)
            root: The expected Merkle root

        Returns:
            True if the proof is valid, False otherwise
        """
        leaf_hash = leaf_hash.lower()
        root = root.lower()

        current_hash = leaf_hash

        for proof_element in proof:
            sibling_hash = proof_element['hash'].lower()
            position = proof_element['position']

            if position == 'left':
                # Sibling is on the left
                combined = sibling_hash + current_hash
            else:
                # Sibling is on the right
                combined = current_hash + sibling_hash

            current_hash = hashlib.sha256(combined.encode()).hexdigest()

        return current_hash == root

    def get_leaf_count(self) -> int:
        """Get the number of leaves in the tree."""
        return len(self.leaves)

    def __repr__(self) -> str:
        return f"MerkleTree(leaves={len(self.leaves)}, root={self.root[:16]}...)"


def compute_content_hash(data: str) -> str:
    """
    Compute SHA-256 hash of content.

    Args:
        data: String data to hash

    Returns:
        Hex-encoded SHA-256 hash
    """
    return hashlib.sha256(data.encode('utf-8')).hexdigest()
