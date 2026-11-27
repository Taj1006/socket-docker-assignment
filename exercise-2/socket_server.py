import socket
import threading

HOST = '0.0.0.0'
PORT = 12345
MAX_MESSAGE_BYTES = 64 * 1024   # กันไม่ให้ใครส่งข้อมูลไม่จบจนหน่วยความจำเต็ม


def recv_all(conn):
    """recv() ซ้ำจนกว่าอีกฝั่งจะปิดฝั่งส่ง (recv คืนค่าว่าง)
    TCP เป็น stream: recv(1024) ครั้งเดียวอาจได้ข้อความไม่ครบ
    และถ้าตัดกลางตัวอักษรไทย (3 ไบต์) จะ decode ไม่ได้ จึงต้องรวมไบต์ให้ครบก่อน decode"""
    chunks, total = [], 0
    while True:
        chunk = conn.recv(4096)
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
        if total > MAX_MESSAGE_BYTES:
            break
    return b''.join(chunks)[:MAX_MESSAGE_BYTES]


def handle_client(conn, addr):
    """รับข้อความ 1 ข้อความ แล้วตอบกลับแบบ Echo"""
    with conn:
        try:
            print(f"Connection from {addr}")
            data = recv_all(conn).decode('utf-8', errors='replace')
            print(f"Received message: {data}")
            response = f"Echo: {data}"
            conn.sendall(response.encode('utf-8'))
        except OSError as e:
            print(f"Error with {addr}: {e}")


def start_server():
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen(5)
    print("Socket server is running and waiting for connections...")

    while True:
        conn, addr = server_socket.accept()
        # แยก thread ต่อ 1 การเชื่อมต่อ ให้หลายคนส่งพร้อมกันได้
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()


if __name__ == "__main__":
    start_server()
