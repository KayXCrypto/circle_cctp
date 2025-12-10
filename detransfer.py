
import os
import time
from web3 import Web3, Account
from web3.exceptions import TransactionNotFound, ContractCustomError, ContractLogicError
from dotenv import load_dotenv

# Import các hằng số và tiện ích
from cctp_constants import (
    DOMAINS,
    MESSAGE_TRANSMITTER_ADDRESS,
    TOKEN_MESSENGER_ADDRESS,
    USDC_ADDRESSES,
    get_block_explorer_url
)
from cctp_utils import address_to_bytes32, poll_attestation

load_dotenv(override=True)

# --- KHAI BÁO ABI (Tối thiểu cần thiết) ---

# USDC ABI (approve)
USDC_ABI = [
    {
        "constant": False,
        "inputs": [
            {"name": "spender", "type": "address"},
            {"name": "amount", "type": "uint256"},
        ],
        "name": "approve",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function",
    }
]

# Token Messenger ABI (depositForBurn)
TOKEN_MESSENGER_ABI = [
    {
        "inputs": [
            {"internalType": "uint256", "name": "amount", "type": "uint256"},
            {"internalType": "uint32", "name": "destinationDomain", "type": "uint32"},
            {"internalType": "bytes32", "name": "mintRecipient", "type": "bytes32"},
            {"internalType": "address", "name": "burnToken", "type": "address"},
            {"internalType": "bytes32", "name": "destinationCaller", "type": "bytes32"},
            {"internalType": "uint256", "name": "maxFee", "type": "uint256"},
            {"internalType": "uint32", "name": "gasLimit", "type": "uint32"},
        ],
        "name": "depositForBurn",
        "outputs": [{"internalType": "uint64", "name": "nonce", "type": "uint64"}],
        "stateMutability": "nonpayable",
        "type": "function",
    },
]

# Message Transmitter ABI (receiveMessage)
MESSAGE_TRANSMITTER_ABI = [
    {
        "inputs": [
            {"internalType": "bytes", "name": "message", "type": "bytes"},
            {"internalType": "bytes", "name": "attestation", "type": "bytes"},
        ],
        "name": "receiveMessage",
        "outputs": [{"internalType": "bool", "name": "success", "type": "bool"}],
        "stateMutability": "nonpayable",
        "type": "function",
    }
]

# --- HÀM TIỆN ÍCH WEB3 ---

def init_web3(rpc_url):
    """Khởi tạo kết nối Web3."""
    w3 = Web3(Web3.HTTPProvider(rpc_url))
    if not w3.is_connected():
        raise ConnectionError(f"❌ Không thể kết nối với RPC: {rpc_url}")
    return w3

def send_transaction_web3(w3, private_key, contract_function, from_address, max_wait=300):
    """Xây dựng, ký, gửi giao dịch và chờ biên nhận."""
    start_time = time.time()
    
    # Lấy nonce
    nonce = w3.eth.get_transaction_count(from_address)
    
    # Chuẩn bị giao dịch cơ bản
    transaction = contract_function.build_transaction({
        'from': from_address,
        'nonce': nonce,
    })
    
    # === SỬA LỖI GAS EIP-1559/LEGACY TẠI ĐÂY ===
    try:
        # Cố gắng sử dụng EIP-1559 (Ưu tiên cho các mạng hiện đại)
        priority_fee = w3.eth.max_priority_fee
        base_fee = w3.eth.get_block('latest')['baseFeePerGas']
        
        transaction['maxFeePerGas'] = base_fee + priority_fee
        transaction['maxPriorityFeePerGas'] = priority_fee
        
        # Loại bỏ gasPrice nếu EIP-1559 được sử dụng thành công
        if 'gasPrice' in transaction:
            del transaction['gasPrice']

    except Exception as e:
        # Nếu EIP-1559 thất bại (ví dụ: mạng Legacy), quay lại sử dụng gasPrice
        print(f"⚠️ Lỗi EIP-1559 ({e}). Quay lại dùng Legacy GasPrice.")
        # Đảm bảo gasPrice có giá trị
        transaction['gasPrice'] = w3.eth.gas_price

    # 1. Ước tính Gas Limit (Không thay đổi)
    try:
        gas_needed = contract_function.estimate_gas(transaction)
        gas_limit = int(gas_needed * 1.2) # Thêm 20% đệm
        print(f"⛽ Gas ước tính: {gas_needed} (Dùng: {gas_limit})")
    except (ContractLogicError, ContractCustomError) as e:
        print(f"❌ Lỗi Logic Hợp đồng khi ước tính gas. Dùng Gas Limit cao thủ công: 550,000")
        gas_limit = 550000 
    except Exception as e:
        print(f"⚠️ Lỗi chung khi ước tính gas: {e}. Dùng Gas Limit mặc định: 300,000")
        gas_limit = 300000 

    transaction['gas'] = gas_limit
    
    # Ký giao dịch
    signed_tx = w3.eth.account.sign_transaction(transaction, private_key)

    # Gửi giao dịch
    tx_hash = w3.eth.send_raw_transaction(signed_tx.rawTransaction)
    tx_hash_hex = tx_hash.hex()
    print(f"⏳ Giao dịch đã gửi: {tx_hash_hex}")

    # Chờ xác nhận
    print(f"\nPolling transaction...\n")
    while time.time() - start_time < max_wait:
        try:
            receipt = w3.eth.get_transaction_receipt(tx_hash)
            if receipt:
                if receipt.status == 1:
                    print(f"✅ Giao dịch xác nhận thành công tại block {receipt.blockNumber}")
                    return tx_hash_hex
                else:
                    print(f"❌ Giao dịch thất bại (Status: {receipt.status})")
                    return None
        except TransactionNotFound:
            print(f"⏳ Đang chờ xác nhận ({(time.time() - start_time):.0f}s)...")
        except Exception as e:
            print(f"⚠️ Lỗi khi kiểm tra biên nhận: {e}")
        
        time.sleep(5)

    print(f"⏱️ Timeout chờ giao dịch.")
    return None

# --- CÁC HÀM TƯƠNG TÁC HỢP ĐỒNG (Không thay đổi) ---

def approve_usdc(w3, private_key, usdc_address, amount):
    """Thực hiện lệnh approve trên hợp đồng USDC."""
    from_address = Account.from_key(private_key).address
    usdc_contract = w3.eth.contract(address=usdc_address, abi=USDC_ABI)
    
    print(f"Bắt đầu phê duyệt {int(amount)/1000000} USDC cho {TOKEN_MESSENGER_ADDRESS}...")
    
    contract_function = usdc_contract.functions.approve(
        Web3.to_checksum_address(TOKEN_MESSENGER_ADDRESS), 
        int(amount)
    )
    
    return send_transaction_web3(w3, private_key, contract_function, from_address)

def deposit_for_burn(w3, private_key, usdc_address, amount, destination_domain, mint_recipient, destination_caller):
    """Thực hiện lệnh depositForBurn trên hợp đồng Token Messenger."""
    from_address = Account.from_key(private_key).address
    messenger_contract = w3.eth.contract(address=TOKEN_MESSENGER_ADDRESS, abi=TOKEN_MESSENGER_ABI)
    
    max_fee = str(int(amount) - 1)
    gas_limit = 1000
    
    print(f"Bắt đầu đốt USDC (depositForBurn)...")
    
    contract_function = messenger_contract.functions.depositForBurn(
        int(amount),
        destination_domain,
        mint_recipient,
        Web3.to_checksum_address(usdc_address),
        destination_caller,
        int(max_fee),
        int(gas_limit)
    )
    
    return send_transaction_web3(w3, private_key, contract_function, from_address)


def receive_message(w3, private_key, message, attestation):
    """Thực hiện lệnh receiveMessage trên hợp đồng Message Transmitter."""
    from_address = Account.from_key(private_key).address
    transmitter_contract = w3.eth.contract(address=MESSAGE_TRANSMITTER_ADDRESS, abi=MESSAGE_TRANSMITTER_ABI)

    print(f"Bắt đầu đúc USDC (receiveMessage)...")

    contract_function = transmitter_contract.functions.receiveMessage(
        bytes.fromhex(message[2:]), 
        bytes.fromhex(attestation[2:])
    )

    return send_transaction_web3(w3, private_key, contract_function, from_address)
# --- CHẠY CHÍNH (ĐÃ SỬA CHO REVERSE BRIDGE: SEPOLIA -> ARC) ---

if __name__ == "__main__":
    
    SOURCE_RPC_URL = os.getenv("DESTINATION_RPC_URL")  # Sepolia (Nguồn)
    DESTINATION_RPC_URL = os.getenv("SOURCE_RPC_URL") # ARC (Đích)
    SOURCE_PRIVATE_KEY = os.getenv("DESTINATION_PRIVATE_KEY") # Khóa Sepolia (Đốt)
    DESTINATION_PRIVATE_KEY = os.getenv("SOURCE_PRIVATE_KEY") # Khóa ARC (Đúc)
    
    if not all([SOURCE_RPC_URL, DESTINATION_RPC_URL, SOURCE_PRIVATE_KEY, DESTINATION_PRIVATE_KEY]):
        print("❌ Vui lòng đặt SOURCE_RPC_URL, DESTINATION_RPC_URL, SOURCE_PRIVATE_KEY và DESTINATION_PRIVATE_KEY trong .env")
        print("LƯU Ý: Đã hoán đổi các biến môi trường để phù hợp với Reverse Bridge.")
        exit(1)

    # === CẬP NHẬT SOURCE VÀ DESTINATION ===
    source_blockchain = "ETH-SEPOLIA"
    source_domain = DOMAINS["ETHEREUM"]
    
    destination_blockchain = "ARC-TESTNET"
    destination_domain = DOMAINS["ARC"]
    
    # === ĐỊA CHỈ NGƯỜI NHẬN TRÊN MẠNG ĐÍCH (ARC-TESTNET) ===
    # *** THAY THẾ BẰNG ĐỊA CHỈ CỦA BẠN TRÊN ARC TESTNET ***
    destination_address = "0xe1F10B1646c38bc453Cb64087E2Bf582dA4f31bC" 
    
    usdc_address = USDC_ADDRESSES.get(source_blockchain)
    if not usdc_address:
        print(f"❌ USDC không được hỗ trợ trên {source_blockchain}")
        exit(1)
    
    amount = "100000"  # 0.1 USDC (Tính bằng đơn vị nhỏ nhất, 6 số thập phân)
    mint_recipient = address_to_bytes32(destination_address)
    destination_caller = address_to_bytes32(destination_address)
    
    print(f"\n💵 Transferring {int(amount)/1000000} USDC (Reverse Bridge)")
    print(f"From: {source_blockchain}")
    print(f"To:   {destination_blockchain} ({destination_address})")
    
    # --- BƯỚC 0: Khởi tạo Web3 ---
    try:
        # LƯU Ý: RPC URL đã được hoán đổi ở trên để phù hợp với Khóa riêng
        w3_source = init_web3(SOURCE_RPC_URL)
        w3_destination = init_web3(DESTINATION_RPC_URL)
    except ConnectionError as e:
        print(e)
        exit(1)
    
    # --- BƯỚC 1: Approve USDC ---
    print("\n1. Approve USDC trên ETH-SEPOLIA")
    approve_hash = approve_usdc(w3_source, SOURCE_PRIVATE_KEY, usdc_address, amount)
    
    if not approve_hash:
        exit(1)
    
    print(f"🔍 Explorer: {get_block_explorer_url(source_blockchain, approve_hash)}")
    
    # --- BƯỚC 2: Burn USDC ---
    print("\n2. Burn USDC trên ETH-SEPOLIA (depositForBurn)")
    burn_hash = deposit_for_burn(
        w3_source, 
        SOURCE_PRIVATE_KEY, 
        usdc_address, 
        amount, 
        destination_domain, 
        mint_recipient, 
        destination_caller
    )
    
    if not burn_hash:
        exit(1)
    
    print(f"🔍 Explorer: {get_block_explorer_url(source_blockchain, burn_hash)}")

    # --- BƯỚC 3: Get attestation ---
    print("\n3. Get attestation từ Circle IRIS API")
    message, attestation = poll_attestation(source_domain, burn_hash)
    if not message or not attestation:
        exit(1)
    
    # --- BƯỚC 4: Mint USDC ---
    print("\n4. Mint USDC trên ARC-TESTNET (receiveMessage)")
    mint_hash = receive_message(w3_destination, DESTINATION_PRIVATE_KEY, message, attestation)
    
    if mint_hash:
        print(f"🔍 Explorer: {get_block_explorer_url(destination_blockchain, mint_hash)}")
        print(f"\n✨ Transfer Complete!")
        print(f"Burn Hash: {burn_hash}")
        print(f"Mint Hash: {mint_hash}")