import os
import socket
import threading
import time

# กำหนดค่าการเชื่อมต่อ
SERVER_HOST = os.getenv('SERVER_HOST', 'server')   # ใช้ชื่อ service ของ server ใน Docker Compose
SERVER_PORT = int(os.getenv('SERVER_PORT', '65432'))
CLIENT_NAME = os.getenv('CLIENT_NAME', socket.gethostname())  # ชื่อที่แสดงในแชท


def connect_with_retry(retries=10, delay=1):
    """depends_on รอแค่ให้ container ของ server เริ่ม ไม่ได้รอให้ server.py พร้อม
    จึงต้องลองเชื่อมต่อซ้ำจนกว่า server จะ listen อยู่"""
    for attempt in range(1, retries + 1):
        try:
            client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            client.connect((SERVER_HOST, SERVER_PORT))
            return client
        except OSError:
            client.close()
            print(f"Server not ready, retrying ({attempt}/{retries})...")
            time.sleep(delay)
    raise SystemExit("Could not connect to server.")


def receive_messages(client):
    # อ่านทีละบรรทัด (1 บรรทัด = 1 ข้อความ) ดูเหตุผลใน server.py
    reader = client.makefile('r', encoding='utf-8', errors='replace', newline='\n')
    while True:
        try:
            line = reader.readline()
        except OSError:
            break
        if not line:
            print("\nServer closed the connection.")
            break
        print(f"\nReceived: {line.rstrip()}\nEnter message: ", end='', flush=True)
    os._exit(0)  # ปิดทั้งโปรแกรม (input() ใน main thread จะได้ไม่ค้าง)


def start_client():
    client = connect_with_retry()
    print(f"Connected to server as {CLIENT_NAME}. Type 'exit' to quit.")
    threading.Thread(target=receive_messages, args=(client,), daemon=True).start()
    while True:
        try:
            msg = input("Enter message: ")
        except (EOFError, KeyboardInterrupt):
            break
        if msg.strip().lower() == 'exit':
            break
        if not msg.strip():
            continue
        try:
            # '\n' ปิดท้าย = จบ 1 ข้อความ, sendall() ส่งจนครบทุกไบต์
            client.sendall(f"[{CLIENT_NAME}] {msg}\n".encode('utf-8'))
        except OSError:
            print("Error sending message.")
            break
    client.close()


if __name__ == "__main__":
    start_client()
