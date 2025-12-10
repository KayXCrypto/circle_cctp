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

import os
from dotenv import load_dotenv
from circle.web3 import developer_controlled_wallets
from cctp_constants import DOMAINS, MESSAGE_TRANSMITTER_ADDRESS, TOKEN_MESSENGER_ADDRESS, USDC_ADDRESSES
from cctp_utils import address_to_bytes32, poll_transaction, poll_attestation, transactions_api

load_dotenv(override=True)

# Ensure CIRCLE_WEB3_API_KEY is set for SDK compatibility
if not os.getenv("CIRCLE_WEB3_API_KEY") and os.getenv("CIRCLE_API_KEY"):
    os.environ["CIRCLE_WEB3_API_KEY"] = os.getenv("CIRCLE_API_KEY")

def approve_usdc(wallet_id, blockchain, amount, usdc_address):
    request = developer_controlled_wallets.CreateContractExecutionTransactionForDeveloperRequest.from_dict({
        "walletId": wallet_id,
        "blockchain": blockchain,
        "contractAddress": usdc_address,
        "abiFunctionSignature": "approve(address,uint256)",
        "abiParameters": [TOKEN_MESSENGER_ADDRESS, amount],
        "feeLevel": "MEDIUM"
    })
    response = transactions_api.create_developer_transaction_contract_execution(create_contract_execution_transaction_for_developer_request=request)
    print(response.json())
    return response

def deposit_for_burn(wallet_id, blockchain, amount, destination_domain, mint_recipient, usdc_address, destination_caller):
    max_fee = str(int(amount) - 1)
    abi_params = [amount, str(destination_domain), mint_recipient, usdc_address, destination_caller, max_fee, "1000"]
    request = developer_controlled_wallets.CreateContractExecutionTransactionForDeveloperRequest.from_dict({
        "walletId": wallet_id,
        "blockchain": blockchain,
        "contractAddress": TOKEN_MESSENGER_ADDRESS,
        "abiFunctionSignature": "depositForBurn(uint256,uint32,bytes32,address,bytes32,uint256,uint32)",
        "abiParameters": abi_params,
        "feeLevel": "MEDIUM"
    })
    response = transactions_api.create_developer_transaction_contract_execution(create_contract_execution_transaction_for_developer_request=request)
    print(response.json())
    return response

def receive_message(wallet_id, blockchain, message, attestation):
    request = developer_controlled_wallets.CreateContractExecutionTransactionForDeveloperRequest.from_dict({
        "walletId": wallet_id,
        "blockchain": blockchain,
        "contractAddress": MESSAGE_TRANSMITTER_ADDRESS,
        "abiFunctionSignature": "receiveMessage(bytes,bytes)",
        "abiParameters": [message, attestation],
        "feeLevel": "MEDIUM"
    })
    response = transactions_api.create_developer_transaction_contract_execution(create_contract_execution_transaction_for_developer_request=request)
    print(response.json())
    return response

if __name__ == "__main__":
    source_wallet_id = "455cab41-4816-5155-b242-7414284bfbdb"
    source_blockchain = "ARC-TESTNET"
    source_domain = DOMAINS["ARC"]
    
    destination_wallet_id = "a8a2cd09-cdde-5250-8b33-f00933c6b1c2"
    destination_blockchain = "ETH-SEPOLIA"
    destination_domain = DOMAINS["ETHEREUM"]
    destination_address = "0xf5e7d5c6a8717855b6965bb5bd18486856caacba"
    
    usdc_address = USDC_ADDRESSES.get(source_blockchain)
    if not usdc_address:
        print(f"❌ USDC not supported on {source_blockchain}")
        exit(1)
    
    amount = "100000"  # 0.1 USDC
    mint_recipient = address_to_bytes32(destination_address)
    destination_caller = address_to_bytes32(destination_address)
    
    print(f"\n💵 Transferring {int(amount)/1000000} USDC")
    print(f"From: {source_blockchain}")
    print(f"To:   {destination_blockchain} ({destination_address})")
    
    print("\n1. Approve USDC")
    approve_tx = approve_usdc(source_wallet_id, source_blockchain, amount, usdc_address)
    approve_hash = poll_transaction(approve_tx.data.id, source_blockchain)
    if not approve_hash:
        exit(1)
    
    print("\n2. Burn USDC")
    burn_tx = deposit_for_burn(source_wallet_id, source_blockchain, amount, destination_domain, mint_recipient, usdc_address, destination_caller)
    burn_hash = poll_transaction(burn_tx.data.id, source_blockchain)
    if not burn_hash:
        exit(1)
    
    print("\n3. Get attestation")
    message, attestation = poll_attestation(source_domain, burn_hash)
    if not message or not attestation:
        exit(1)
    
    print("\n4. Mint USDC")
    mint_tx = receive_message(destination_wallet_id, destination_blockchain, message, attestation)
    mint_hash = poll_transaction(mint_tx.data.id, destination_blockchain)
    
    if mint_hash:
        print(f"\n✨ Transfer Complete!")
        print(f"Burn: {burn_hash}")
        print(f"Mint: {mint_hash}")
