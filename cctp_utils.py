# cctp_utils.py (PHIÊN BẢN ĐÃ SỬA)

import os
import time
import requests
from dotenv import load_dotenv
# BỎ QUA: from circle.web3 import developer_controlled_wallets, utils
from cctp_constants import IRIS_API_BASE_URL, get_block_explorer_url

load_dotenv(override=True)

# BỎ QUA: Khởi tạo SDK và API client
# if not os.getenv("CIRCLE_WEB3_API_KEY") and os.getenv("CIRCLE_API_KEY"):
#     os.environ["CIRCLE_WEB3_API_KEY"] = os.getenv("CIRCLE_API_KEY")

# client = utils.init_developer_controlled_wallets_client(...)
# transactions_api = developer_controlled_wallets.TransactionsApi(client)


# === Conversion Utilities (GIỮ NGUYÊN) ===

def address_to_bytes32(address):
    """Convert Ethereum address to bytes32 format"""
    if address.startswith("0x") or address.startswith("0X"):
        address = address[2:]
    return f"0x{address.lower().zfill(64)}"

def string_to_hex(message):
    """Convert string message to hex format"""
    return f"0x{message.encode('utf-8').hex()}"

def hex_to_string(hex_string):
    """Convert hex string back to regular string"""
    if hex_string.startswith("0x") or hex_string.startswith("0X"):
        hex_string = hex_string[2:]
    return bytes.fromhex(hex_string).decode('utf-8')

# === Transaction Utilities (CẦN XÓA/THAY THẾ) ===

# HÀM NÀY CẦN ĐƯỢC XÓA VÌ NÓ DỰA VÀO SDK:
# def get_transaction(transaction_id):
#     """Get transaction details by ID"""
#     return transactions_api.get_transaction(id=transaction_id)

# HÀM NÀY CŨNG CẦN ĐƯỢC XÓA/THAY THẾ BẰNG web3.py's wait_for_transaction_receipt:
# def poll_transaction(transaction_id, blockchain, max_wait=300, interval=5):
#     ... (logic cũ) ...
#     return tx_hash

# HÀM poll_attestation (GIỮ NGUYÊN - VÌ NÓ GỌI IRIS API (REST), KHÔNG PHẢI SDK CIRCLE)
def poll_attestation(source_domain_id, tx_hash, max_wait=600, interval=5):
    """Poll Circle IRIS API for attestation"""
    # ... (logic không thay đổi) ...
    url = f"{IRIS_API_BASE_URL}/{source_domain_id}?transactionHash={tx_hash}"
    start_time = time.time()
    print(f"\nPolling attestation...\n")
    
    while True:
        elapsed = time.time() - start_time
        if elapsed > max_wait:
            print(f"⏱️  Timeout")
            return None, None
        
        response = requests.get(url, headers={"Content-Type": "application/json"})
        print(f"⏳ Attestation ({int(elapsed)}s) - {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            messages = data.get("messages", [])
            if messages and len(messages) > 0:
                msg_data = messages[0]
                status = msg_data.get("status", "").lower()
                if status == "complete":
                    message = msg_data.get("message")
                    attestation = msg_data.get("attestation")
                    if message and attestation and attestation != "pending":
                        print(f"✅ Attestation received")
                        return message, attestation
        
        time.sleep(interval)