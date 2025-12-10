#
# Copyright (c) 2025, Circle Internet Group, Inc. All rights reserved.
#
# SPDX-License-Identifier: Apache-2.0
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

# CCTP Domain IDs
DOMAINS = {
    "ETHEREUM": 0,
    "AVALANCHE": 1,
    "OP": 2,
    "ARBITRUM": 3,
    "SOLANA": 5,
    "BASE": 6,
    "POLYGON": 7,
    "UNICHAIN": 10,
    "LINEA": 11,
    "CODEX": 12,
    "SONIC": 13,
    "WORLD_CHAIN": 14,
    "MONAD_TESTNET": 15,
    "SEI": 16,
    "BNB": 17,
    "XDC": 18,
    "HYPERVM": 19,
    "INK": 21,
    "PLUME": 22,
    "ARC": 26,
}

# CCTP Contract Addresses (same for all chains)
MESSAGE_TRANSMITTER_ADDRESS = "0xE737e5cEBEEBa77EFE34D4aa090756590b1CE275"
TOKEN_MESSENGER_ADDRESS = "0x8FE6B999Dc680CcFDD5Bf7EB0974218be2542DAA"

# USDC Token Addresses by Blockchain (Testnet)
USDC_ADDRESSES = {
    "ETH-SEPOLIA": "0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238",
    "ARB-SEPOLIA": "0x75faf114eafb1BDbe2F0316DF893fd58CE46AA4d",
    "ARC-TESTNET": "0x3600000000000000000000000000000000000000",
    "AVAX-FUJI": "0x5425890298aed601595a70AB815c96711a31Bc65",
    "BASE-SEPOLIA": "0x036CbD53842c5426634e7929541eC2318f3dCF7e",
    "OP-SEPOLIA": "0x5fd84259d66Cd46123540766Be93DFE6D43130D7",
    "MATIC-AMOY": "0x41E94Eb019C0762f9Bfcf9Fb1E58725BfB0e7582",
    "SOL-DEVNET": "4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU",
}

# Circle IRIS API endpoint
IRIS_API_BASE_URL = "https://iris-api-sandbox.circle.com/v2/messages"

# Block Explorer URLs
BLOCK_EXPLORERS = {
    "ETH": "https://etherscan.io/tx/{}",
    "ETH-SEPOLIA": "https://sepolia.etherscan.io/tx/{}",
    "MATIC": "https://polygonscan.com/tx/{}",
    "MATIC-AMOY": "https://amoy.polygonscan.com/tx/{}",
    "AVAX": "https://snowtrace.io/tx/{}",
    "AVAX-FUJI": "https://testnet.snowtrace.io/tx/{}",
    "ARB": "https://arbiscan.io/tx/{}",
    "ARB-SEPOLIA": "https://sepolia.arbiscan.io/tx/{}",
    "BASE": "https://basescan.org/tx/{}",
    "BASE-SEPOLIA": "https://sepolia.basescan.org/tx/{}",
    "OP": "https://optimistic.etherscan.io/tx/{}",
    "OP-SEPOLIA": "https://sepolia-optimism.etherscan.io/tx/{}",
    "SOL": "https://solscan.io/tx/{}",
    "SOL-DEVNET": "https://solscan.io/tx/{}?cluster=devnet",
    "ARC-TESTNET": "https://testnet.arcscan.app/tx/{}",
}

def get_block_explorer_url(blockchain, tx_hash):
    """Get block explorer URL for a transaction"""
    explorer_template = BLOCK_EXPLORERS.get(blockchain)
    if explorer_template:
        return explorer_template.format(tx_hash)
    return None

def get_usdc_address(blockchain):
    """Get USDC token address for a blockchain"""
    return USDC_ADDRESSES.get(blockchain)

