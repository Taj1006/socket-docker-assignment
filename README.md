# รายงานแบบฝึกหัด Socket API & Docker (Assignment 1 & 2)

**ข้อมูลผู้จัดทำ**
* ชื่อ-นามสกุล: นายธัชพล ขจรชีพ
* รหัสนักศึกษา: 6714951006
* กลุ่ม/เซคชัน: เซค 1

**สิ่งที่ต้องมี:** Docker และ Docker Compose (Docker Desktop หรือ Docker Engine + compose plugin)

```text
my-socket-assignment/
├── .gitignore
├── README.md
├── screenshots/         รูปผลการทดสอบจริง
├── exercise-1/          แบบฝึกหัดที่ 1: ระบบ Chat (1 Server + 2 Clients)
│   ├── server.py
│   ├── client.py
│   ├── Dockerfile.server
│   ├── Dockerfile.client
│   └── docker-compose.yml
└── exercise-2/          แบบฝึกหัดที่ 2: Flask + Socket Server
    ├── app.py
    ├── socket_server.py
    ├── Dockerfile.app
    ├── Dockerfile.socket
    └── docker-compose.yml
```

---

## 🛠️ แบบฝึกหัดที่ 1: ระบบ Chat ด้วย Docker (2 Clients & 1 Server)

### คำอธิบายการทำงาน
ระบบแชทนี้ใช้ Socket API แบบ TCP (`AF_INET`, `SOCK_STREAM`) ส่งข้อความระหว่าง Client 2 ตัวผ่าน Server กลาง
รันเป็น Docker หลายคอนเทนเนอร์ และจัดการด้วย Docker Compose

* **Server (`server.py`)** เปิดพอร์ต `65432` รอรับการเชื่อมต่อ (`bind` → `listen` → `accept`)
  แยก 1 thread ต่อ 1 client และเมื่อได้รับข้อความจะ **broadcast** ไปยัง client อื่นทุกตัว (ยกเว้นผู้ส่ง)
* **Client (`client.py`)** เชื่อมต่อไปที่ service ชื่อ `server` (Docker DNS แปลงชื่อเป็น IP ให้)
  ใช้ thread หนึ่งรอรับข้อความ (`recv`) และ main thread รับข้อความจากคีย์บอร์ดแล้วส่ง (`sendall`)
  ข้อความจะขึ้นต้นด้วยชื่อผู้ส่ง เช่น `[Client1] สวัสดี`

### ขั้นตอนการเริ่มทำงาน (How to run)
1. เปิด Terminal และเข้าไปที่โฟลเดอร์แบบฝึกหัดที่ 1:
   ```bash
   cd exercise-1
   ```
2. สั่งรันคอนเทนเนอร์ทั้งหมดผ่าน Docker Compose (แบบเบื้องหลัง):
   ```bash
   docker compose up -d --build
   docker ps        # ควรเห็น chat_server, chat_client1, chat_client2
   ```
3. ดู log ของ Server (Terminal 1):
   ```bash
   docker logs -f chat_server
   ```
4. เข้าใช้งาน Client 1 (Terminal 2) และ Client 2 (Terminal 3):
   ```bash
   docker exec -it chat_client1 python client.py
   ```
   ```bash
   docker exec -it chat_client2 python client.py
   ```
5. พิมพ์ข้อความในหน้าต่างของ Client หนึ่ง แล้วข้อความจะไปแสดงที่อีก Client หนึ่ง พิมพ์ `exit` เพื่อออก

> **หมายเหตุ:** ตอนคอนเทนเนอร์ client เริ่มทำงาน `client.py` จะเชื่อมต่อเองอยู่แล้ว 1 ตัว (ไม่มีใครพิมพ์)
> หรือจะใช้ `docker attach chat_client1` เพื่อเข้าไปใช้ตัวนั้นโดยตรงก็ได้ (ออกโดยไม่ปิดคอนเทนเนอร์: `Ctrl+P` แล้ว `Ctrl+Q`)

### ส่วนที่ปรับปรุงจากโค้ดตัวอย่าง
| ปัญหาในโค้ดตัวอย่าง | วิธีแก้ |
|---|---|
| `print()` ไม่แสดงใน `docker logs` เพราะ Python buffer output | ตั้ง `ENV PYTHONUNBUFFERED=1` ใน Dockerfile |
| `depends_on` รอแค่ให้ container เริ่ม ไม่ได้รอให้ server พร้อม client อาจได้ `Connection refused` | client ลองเชื่อมต่อซ้ำ (retry) สูงสุด 10 ครั้ง |
| หลาย thread แก้ list `clients` พร้อมกัน | ใช้ `threading.Lock` |
| รัน server ใหม่ทันทีแล้วติด `Address already in use` | ตั้ง `SO_REUSEADDR` |
| ไม่รู้ว่าข้อความมาจากใคร / ออกจากโปรแกรมไม่ได้ | เพิ่มชื่อผู้ส่ง (`CLIENT_NAME`) และคำสั่ง `exit` |
| `recv(1024)` ครั้งเดียว: ข้อความยาวถูกตัด, ข้อความสั้นหลายข้อความอาจติดกัน, ตัดกลางตัวอักษรไทย (3 ไบต์) แล้ว `UnicodeDecodeError` ทำให้ server ตัดการเชื่อมต่อ | กำหนดให้ 1 บรรทัด = 1 ข้อความ (ปิดท้ายด้วย `\n`) และอ่านด้วย `socket.makefile().readline()` ซึ่ง `recv` ซ้ำจนครบบรรทัดและถอดรหัส UTF-8 ถูกต้อง |

---

## 🌐 แบบฝึกหัดที่ 2: เว็บแอปพลิเคชัน Flask และ Socket Server

### คำอธิบายการทำงาน
```text
Browser --(HTTP POST)--> Flask web_app:5000 --(TCP socket)--> socket_server:12345
Browser <--(HTML)------- Flask web_app      <--("Echo: ...")-- socket_server
```
* **`app.py` (Flask)** แสดงฟอร์มให้กรอกข้อความ เมื่อกดส่ง (POST) Flask จะทำหน้าที่เป็น **socket client**
  เชื่อมต่อไปที่ `socket_server:12345` ส่งข้อความ รอรับคำตอบ แล้วแสดงผลบนหน้าเว็บ
* **`socket_server.py`** รับข้อความผ่าน socket แล้วตอบกลับเป็น `Echo: <ข้อความ>` (1 thread ต่อ 1 การเชื่อมต่อ)
* ใช้ 2 คอนเทนเนอร์: `web_app` และ `socket_server` อยู่ใน network เดียวกันที่ Docker Compose สร้างให้

### ขั้นตอนการเริ่มทำงาน (How to run)
1. เปิด Terminal และเข้าไปที่โฟลเดอร์แบบฝึกหัดที่ 2:
   ```bash
   cd exercise-2
   ```
2. สั่งรัน Docker Compose:
   ```bash
   docker compose up --build
   ```
   จะเห็นข้อความ `Socket server is running and waiting for connections...`
3. เปิดเว็บเบราว์เซอร์ไปที่ `http://localhost:5000` กรอกข้อความแล้วกด **Send**
   หน้าเว็บจะแสดงข้อความที่ส่ง และคำตอบ `Echo: ...` จากเซิร์ฟเวอร์ socket
4. ดู log แยกแต่ละคอนเทนเนอร์:
   ```bash
   docker compose logs web_app
   docker compose logs socket_server
   ```

### ส่วนที่ปรับปรุงจากโค้ดตัวอย่าง
| ปัญหาในโค้ดตัวอย่าง | วิธีแก้ |
|---|---|
| นำข้อความผู้ใช้ใส่ใน HTML ตรง ๆ (f-string) ทำให้ฝังโค้ด `<script>` ได้ (XSS) | ใช้ `render_template_string` ซึ่ง Jinja2 escape ให้อัตโนมัติ |
| ถ้า socket server ยังไม่พร้อมหรือล่ม หน้าเว็บจะ error 500 | ดักจับ error และแสดงข้อความแจ้งบนหน้าเว็บ + ตั้ง timeout 5 วินาที |
| `Socket server is running...` ไม่ขึ้นใน log | ตั้ง `ENV PYTHONUNBUFFERED=1` |
| ไม่มีลำดับการเริ่มคอนเทนเนอร์ | เพิ่ม `depends_on: socket_server` |
| ภาษาไทยอาจแสดงผิด | encode/decode เป็น `utf-8` ทั้งสองฝั่ง และหน้าเว็บมี `<meta charset="utf-8">` |
| `recv(1024)` ครั้งเดียว: ข้อความยาวเกิน ~340 ตัวอักษรไทยถูกตัด หรือ decode error จนหน้าเว็บ error | Flask ส่งเสร็จแล้วเรียก `shutdown(SHUT_WR)` บอกว่าส่งครบ ทั้งสองฝั่ง `recv` วนจนอีกฝั่งปิด แล้วค่อย decode (จำกัดขนาด 64 KB) |

---

## 📸 ผลการทดสอบ

### แบบฝึกหัดที่ 1: ระบบ Chat

**1. คอนเทนเนอร์ทั้ง 3 ตัวทำงานอยู่ (`docker ps`)**

![docker ps แสดง chat_server, chat_client1, chat_client2](screenshots/ex1-docker-ps.png)

**2. Client 1 (ซ้าย) และ Client 2 (ขวา) ส่งข้อความหากันผ่าน Server**

![แชทระหว่าง Client 1 และ Client 2](screenshots/ex1-chat.png)

**3. Log ของ Server (`docker logs chat_server`)** แสดงการเชื่อมต่อ ข้อความที่รับ และการตัดการเชื่อมต่อของแต่ละ client

![log ของ chat_server](screenshots/ex1-server-log.png)

> การเชื่อมต่อ 2 รายการแรกที่ไม่ได้ส่งข้อความ คือ `client.py` ที่คอนเทนเนอร์ client แต่ละตัวรันเองตอนเริ่ม (`CMD` ใน Dockerfile)
> ส่วนที่เหลือมาจากการรัน `docker exec` และ IP `172.19.0.x` คือ IP ของคอนเทนเนอร์ใน network ที่ Docker Compose สร้างให้

### แบบฝึกหัดที่ 2: Flask และ Socket Server

**1. หน้าเว็บ `http://localhost:5000` ส่งข้อความ `hello` และได้คำตอบ `Echo: hello` จากเซิร์ฟเวอร์ socket**

![หน้าเว็บ Flask](screenshots/ex2-web.png)

**2. Log ของเซิร์ฟเวอร์ socket (`docker compose logs socket_server`)**

![log ของ socket_server](screenshots/ex2-socket-log.png)

> `172.20.0.3` คือคอนเทนเนอร์ `web_app` (Flask) ที่ทำหน้าที่เป็น socket client เชื่อมต่อเข้ามา

---

## 🧹 วิธีการหยุดการทำงานและเคลียร์ Resources (สำหรับทั้งสองแบบฝึกหัด)
ใช้คำสั่งนี้ในโฟลเดอร์ที่มีไฟล์ `docker-compose.yml`:
```bash
docker compose down
```
> ถ้าใช้ Docker Compose เวอร์ชันเก่า (v1) ให้ใช้ `docker-compose` (มีขีด) แทน `docker compose`
