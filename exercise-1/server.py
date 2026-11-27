import socket
import threading

# กำหนดค่าการเชื่อมต่อ
HOST = '0.0.0.0'   # รับการเชื่อมต่อจากทุก network interface (จำเป็นใน Docker)
PORT = 65432

clients = []                      # รายการ socket ของ client ที่เชื่อมต่ออยู่
clients_lock = threading.Lock()   # ป้องกันหลาย thread แก้ไข list พร้อมกัน


def broadcast(message, sender_conn):
    """ส่งข้อความไปยังทุก client ยกเว้นผู้ส่ง
    ปิดท้ายทุกข้อความด้วย '\\n' เพื่อให้ฝั่งรับรู้ว่าข้อความจบตรงไหน
    (TCP เป็น stream ไม่มีขอบเขตข้อความ: recv() 1 ครั้งอาจได้ข้อความไม่ครบหรือได้หลายข้อความติดกัน)"""
    data = (message + '\n').encode('utf-8')
    with clients_lock:
        targets = [c for c in clients if c != sender_conn]
    for client in targets:
        try:
            client.sendall(data)
        except OSError:
            pass  # client นี้หลุดไปแล้ว thread ของมันจะลบออกเอง


def handle_client(conn, addr):
    """ทำงานใน thread แยก 1 thread ต่อ 1 client"""
    print(f"Client {addr} connected.")
    # makefile() ห่อ socket ให้อ่านทีละบรรทัดได้: มันจะ recv() ซ้ำจนเจอ '\n'
    # และถอดรหัส UTF-8 ให้ถูกต้องแม้ตัวอักษรไทย (3 ไบต์) ถูกตัดคร่อมระหว่าง recv
    reader = conn.makefile('r', encoding='utf-8', errors='replace', newline='\n')
    while True:
        try:
            line = reader.readline()
        except OSError:
            break
        if not line:             # ได้ค่าว่าง = client ปิดการเชื่อมต่อ
            break
        msg = line.rstrip('\n')
        if msg:
            print(f"Message from {addr}: {msg}")
            broadcast(msg, conn)
    print(f"Client {addr} disconnected.")
    with clients_lock:
        if conn in clients:
            clients.remove(conn)
    conn.close()


def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # ให้รันใหม่ได้ทันทีโดยไม่ติด "Address already in use"
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"Server started on {HOST}:{PORT}")
    while True:
        conn, addr = server.accept()
        with clients_lock:
            clients.append(conn)
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    start_server()
