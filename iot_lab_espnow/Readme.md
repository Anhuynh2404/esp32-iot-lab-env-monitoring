Dưới đây là **README.md** được viết lại theo chuẩn dự án IoT – rõ ràng, mạch lạc, từng bước, dễ copy-paste.

---

# 🟦 **README – Hệ thống IoT ESP-NOW → Gateway → MQTT → Node-RED**

Dự án triển khai hệ thống giám sát IoT sử dụng:

* **Node ESP32 (MicroPython + ESP-NOW)**
* **Gateway ESP32 (MicroPython + MQTT client)**
* **MQTT Broker trên Laptop / Raspberry Pi**
* **Node-RED Dashboard để hiển thị dữ liệu**

---

# 🚀 **1. Kiểm Tra IP Máy Chạy MQTT + Node-RED**

Mở terminal trên máy chạy MQTT + Node-RED:

```sh
hostname -I
```

**Ví dụ kết quả:**

```
10.209.206.61
```

Đây là IP LAN của máy → dùng để cấu hình trong ESP32.

---

# 🚀 **2. Chạy Node-RED**

Khởi động Node-RED:

```sh
node-red
```

Truy cập bằng trình duyệt:

```
http://172.20.10.12:1880
```

Dashboard UI:

```
http://10.209.206.61:1880/ui
```

---

# 🚀 **3. Chạy MQTT Broker (Laptop / Raspberry Pi)**

Lắng nghe tất cả dữ liệu từ gateway:

```sh
mosquitto_sub -h 10.209.206.61 -t "lab/room1/#" -v
```

---

# 🟩 **4. Chạy Gateway ESP32**

**Cắm Gateway vào cổng `/dev/ttyUSB1`**

Upload code:

```sh
python3 -m mpremote connect /dev/ttyUSB1 fs cp gateway_esp32/main.py :main.py
python3 -m mpremote connect /dev/ttyUSB1 fs cp gateway_esp32/config.py :config.py
python3 -m mpremote connect /dev/ttyUSB1 reset
```

Mở REPL để xem log gateway:

```sh
python3 -m mpremote connect /dev/ttyUSB1 repl
```

---

# 🟦 **5. Chạy Node ESP32 (Sensor Node)**

**Cắm Node ESP32 vào `/dev/ttyUSB0`**

Upload code:

```sh
python3 -m mpremote connect /dev/ttyUSB0 fs cp node_esp32/main.py :main.py
python3 -m mpremote connect /dev/ttyUSB0 fs cp node_esp32/config.py :config.py
python3 -m mpremote connect /dev/ttyUSB0 reset
```

Mở REPL xem log node:

```sh
python3 -m mpremote connect /dev/ttyUSB0 repl
```

---

# 🟨 **6. Luồng Hoạt Động Hệ Thống**

```
[Node ESP32] --ESP-NOW--> [Gateway ESP32] --MQTT--> [MQTT Broker] --> [Node-RED Dashboard]
```

* Node gửi dữ liệu cảm biến qua **ESP-NOW**
* Gateway nhận → convert → publish lên MQTT topic `lab/room1/...`
* Node-RED subscribe và hiển thị trên dashboard

---

# 🟢 **7. Danh sách Topic MQTT**

| Thiết bị | Topic                   | Mô tả              |
| -------- | ----------------------- | ------------------ |
| Node     | `lab/room1/temp`        | Temperature        |
| Node     | `lab/room1/hum`         | Humidity           |
| Gateway  | `lab/room1/status`      | Trạng thái gateway |
| Node     | `lab/room1/node_status` | Trạng thái sensor  |

(hoặc theo cấu hình trong `config.py` của bạn)

---

# 🧰 **8. Gợi ý kiểm tra lỗi**

### Nếu Node-RED không truy cập được:

* Kiểm tra IP đúng
* Kiểm tra firewall
* Kiểm tra đã chạy `node-red` chưa

### Nếu MQTT không nhận được dữ liệu:

* Kiểm tra topic đúng
* Kiểm tra `mosquitto_sub` có nhận gì không
* Kiểm tra gateway có kết nối được WiFi không

### Nếu ESP-NOW không truyền:

* Kiểm tra đúng MAC
* Kiểm tra gateway và node có cùng channel WiFi

---

# ✨ Hoàn thành!

Nếu bạn muốn tôi thêm **hình minh họa sơ đồ hệ thống**, hoặc thêm **folder structure** cho dự án, chỉ cần nói **“thêm sơ đồ”** hoặc **“thêm cấu trúc project”**.

# Cách xử lý triệt để: XÓA SẠCH FLASH rồi nạp lại MicroPython
1) Đóng hết tool đang giữ cổng
lsof /dev/ttyUSB0
#nếu có PID -> kill -9 PID

2) Erase toàn bộ flash (xóa sạch firmware Arduino cũ)
esptool.py --chip esp32 --port /dev/ttyUSB0 --baud 460800 erase_flash

Nếu erase bị “busy”, rút/cắm lại USB rồi chạy lại.