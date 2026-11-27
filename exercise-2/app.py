import os
import socket

from flask import Flask, request, render_template_string

app = Flask(__name__)

# ชื่อ service ของเซิร์ฟเวอร์ socket ใน docker-compose (Docker DNS จะแปลงชื่อเป็น IP ให้)
SOCKET_HOST = os.getenv('SOCKET_HOST', 'socket_server')
SOCKET_PORT = int(os.getenv('SOCKET_PORT', '12345'))
MAX_MESSAGE_BYTES = 64 * 1024   # ต้องตรงกับค่าใน socket_server.py

# หน้าเว็บ (Jinja2 จะ escape ค่า {{ }} ให้อัตโนมัติ กันการฝังโค้ด HTML/JS จากข้อความผู้ใช้)
PAGE_HTML = """
<!doctype html>
<html lang="th">
<head>
  <meta charset="utf-8">
  <title>Send Message</title>
  <style>
    body { font-family: sans-serif; max-width: 600px; margin: 40px auto; }
    textarea { width: 100%; height: 80px; }
    .box { background: #f3f3f3; padding: 10px 14px; border-radius: 6px; }
    .error { color: #b00020; }
  </style>
</head>
<body>
  <h1>Send a message to the socket server</h1>
  <form method="post">
    <textarea name="message" required>{{ message or '' }}</textarea><br>
    <input type="submit" value="Send">
  </form>

  {% if response %}
    <h2>Message sent:</h2>
    <p class="box">{{ message }}</p>
    <h2>Response from server:</h2>
    <p class="box">{{ response }}</p>
  {% endif %}

  {% if error %}
    <p class="error">{{ error }}</p>
  {% endif %}
</body>
</html>
"""


def send_to_socket_server(message):
    """ทำหน้าที่เป็น socket client: เชื่อมต่อ -> ส่ง -> รอรับคำตอบ -> ปิด"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client_socket:
        client_socket.settimeout(5)  # ไม่ให้หน้าเว็บค้างถ้าเซิร์ฟเวอร์ไม่ตอบ
        client_socket.connect((SOCKET_HOST, SOCKET_PORT))
        client_socket.sendall(message.encode('utf-8'))
        # ปิดฝั่งส่ง = บอกเซิร์ฟเวอร์ว่า "ส่งครบแล้ว" (ยังรับข้อมูลต่อได้)
        client_socket.shutdown(socket.SHUT_WR)

        # recv() ซ้ำจนเซิร์ฟเวอร์ปิดการเชื่อมต่อ แล้วค่อย decode
        # (recv(1024) ครั้งเดียวอาจได้ไม่ครบ หรือตัดกลางตัวอักษรไทยจน decode error)
        chunks = []
        while True:
            chunk = client_socket.recv(4096)
            if not chunk:
                break
            chunks.append(chunk)
        return b''.join(chunks).decode('utf-8', errors='replace')


@app.route('/', methods=['GET', 'POST'])
def index():
    message = response = error = None
    if request.method == 'POST':
        message = request.form.get('message', '').strip()
        size = len(message.encode('utf-8'))
        if not message:
            error = "Please enter a message."
        elif size > MAX_MESSAGE_BYTES:
            # ตรวจก่อนส่ง: ถ้าส่งเกินขนาดที่เซิร์ฟเวอร์รับ เซิร์ฟเวอร์จะตัดการเชื่อมต่อ (connection reset)
            error = (f"Message too long: {size:,} bytes (limit {MAX_MESSAGE_BYTES:,} bytes, "
                     f"about {MAX_MESSAGE_BYTES // 3:,} Thai characters).")
            # เก็บข้อความไว้ในช่องกรอก ให้ผู้ใช้แก้ให้สั้นลงได้โดยไม่ต้องพิมพ์ใหม่
        else:
            try:
                response = send_to_socket_server(message)
            except OSError as e:
                error = f"Cannot reach socket server at {SOCKET_HOST}:{SOCKET_PORT} ({e})"
    return render_template_string(PAGE_HTML, message=message, response=response, error=error)


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000)
