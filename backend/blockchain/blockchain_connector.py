"""Blockchain connector for Base Sepolia testnet using Web3.py."""

import os
import json
from typing import Optional, Dict, Any
from web3 import Web3

# Handle different Web3 versions for PoA middleware
try:
    from web3.middleware import geth_poa_middleware
except ImportError:
    try:
        from web3.middleware.geth_poa import geth_poa_middleware
    except ImportError:
        # If middleware not available, create a dummy
        geth_poa_middleware = None


class BlockchainConnector:
    """
    Handles interactions with Base Sepolia blockchain.

    Manages:
    - Connection to Base Sepolia RPC
    - Anchoring Merkle roots on-chain
    - Querying transaction status
    - ERC-1155 token interactions (future use)
    """

    def __init__(self):
        """Initialize blockchain connector with environment variables."""
        self.rpc_url = os.getenv('BASE_SEPOLIA_RPC_URL', 'https://sepolia.base.org')
        self.private_key = os.getenv('BLOCKCHAIN_PRIVATE_KEY')
        self.contract_address = os.getenv('AUDIT_CONTRACT_ADDRESS')

        # Initialize Web3
        self.w3 = Web3(Web3.HTTPProvider(self.rpc_url))

        # Add PoA middleware for testnets (if available)
        if geth_poa_middleware is not None:
            try:
                self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
            except Exception:
                # Middleware injection failed, continue without it
                pass

        # Set up account if private key is available
        self.account = None
        if self.private_key:
            self.account = self.w3.eth.account.from_key(self.private_key)

        # Simple ABI for audit contract (event anchoring)
        # In production, this would be loaded from a file
        self.audit_contract_abi = [
            {
                "inputs": [{"name": "merkleRoot", "type": "bytes32"}],
                "name": "anchorMerkleRoot",
                "outputs": [],
                "stateMutability": "nonpayable",
                "type": "function"
            },
            {
                "anonymous": False,
                "inputs": [
                    {"indexed": True, "name": "rootHash", "type": "bytes32"},
                    {"indexed": False, "name": "timestamp", "type": "uint256"},
                    {"indexed": False, "name": "eventCount", "type": "uint256"}
                ],
                "name": "MerkleRootAnchored",
                "type": "event"
            }
        ]

        self.contract = None
        if self.contract_address and self.w3.is_address(self.contract_address):
            self.contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(self.contract_address),
                abi=self.audit_contract_abi
            )

    def is_connected(self) -> bool:
        """Check if connected to blockchain."""
        try:
            return self.w3.is_connected()
        except Exception:
            return False

    def get_balance(self, address: Optional[str] = None) -> float:
        """
        Get ETH balance for an address.

        Args:
            address: Address to check (defaults to configured account)

        Returns:
            Balance in ETH
        """
        if address is None and self.account:
            address = self.account.address

        if not address:
            return 0.0

        balance_wei = self.w3.eth.get_balance(Web3.to_checksum_address(address))
        return self.w3.from_wei(balance_wei, 'ether')

    def anchor_merkle_root(
        self,
        merkle_root: str,
        event_count: int,
        gas_limit: int = 100000
    ) -> Optional[Dict[str, Any]]:
        """
        Anchor a Merkle root on-chain.

        Args:
            merkle_root: Hex-encoded Merkle root hash
            event_count: Number of events in this batch
            gas_limit: Gas limit for transaction

        Returns:
            Dictionary with transaction details or None if failed:
            {
                'transaction_hash': '0x...',
                'block_number': 12345,
                'status': 1,
                'gas_used': 50000
            }
        """
        if not self.account:
            raise ValueError("No private key configured for signing transactions")

        if not self.contract:
            raise ValueError("No audit contract address configured")

        # Convert merkle root to bytes32
        if merkle_root.startswith('0x'):
            merkle_root = merkle_root[2:]

        merkle_root_bytes = bytes.fromhex(merkle_root)

        try:
            # Build transaction
            nonce = self.w3.eth.get_transaction_count(self.account.address)

            # Get current gas price
            gas_price = self.w3.eth.gas_price

            # Build the transaction
            transaction = self.contract.functions.anchorMerkleRoot(
                merkle_root_bytes
            ).build_transaction({
                'from': self.account.address,
                'nonce': nonce,
                'gas': gas_limit,
                'gasPrice': gas_price,
            })

            # Sign transaction
            signed_txn = self.w3.eth.account.sign_transaction(
                transaction,
                private_key=self.private_key
            )

            # Send transaction
            tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)

            # Wait for receipt
            receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash, timeout=120)

            return {
                'transaction_hash': receipt['transactionHash'].hex(),
                'block_number': receipt['blockNumber'],
                'status': receipt['status'],
                'gas_used': receipt['gasUsed']
            }

        except Exception as e:
            print(f"Error anchoring Merkle root: {e}")
            return None

    def get_transaction_status(self, tx_hash: str) -> Optional[Dict[str, Any]]:
        """
        Get the status of a transaction.

        Args:
            tx_hash: Transaction hash

        Returns:
            Transaction receipt details or None
        """
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return {
                'transaction_hash': receipt['transactionHash'].hex(),
                'block_number': receipt['blockNumber'],
                'status': receipt['status'],
                'gas_used': receipt['gasUsed']
            }
        except Exception as e:
            print(f"Error getting transaction status: {e}")
            return None

    def verify_merkle_root_on_chain(
        self,
        merkle_root: str,
        transaction_hash: str
    ) -> bool:
        """
        Verify that a Merkle root was anchored in a specific transaction.

        Args:
            merkle_root: Expected Merkle root
            transaction_hash: Transaction hash to check

        Returns:
            True if the Merkle root is found in the transaction logs
        """
        try:
            receipt = self.w3.eth.get_transaction_receipt(transaction_hash)

            if not receipt or receipt['status'] != 1:
                return False

            # Parse logs for MerkleRootAnchored event
            for log in receipt['logs']:
                try:
                    event = self.contract.events.MerkleRootAnchored().process_log(log)
                    anchored_root = event['args']['rootHash'].hex()

                    # Compare roots
                    if merkle_root.startswith('0x'):
                        merkle_root = merkle_root[2:]

                    if anchored_root == merkle_root or anchored_root == '0x' + merkle_root:
                        return True
                except Exception:
                    continue

            return False

        except Exception as e:
            print(f"Error verifying Merkle root on chain: {e}")
            return False


# Global blockchain connector instance
blockchain = BlockchainConnector()
