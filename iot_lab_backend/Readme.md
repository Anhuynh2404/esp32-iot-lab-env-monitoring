
## 1. Tạo venv & cài Flask

```bash
cd ~/iot_lab_backend

python3 -m venv venv
source venv/bin/activate

pip install flask


python db_init.py
```

Sau lệnh này sẽ có file `database.db` trong thư mục.

---

## 3. Tạo Flask API `app.py`

Chạy thử:

```bash
source venv/bin/activate
python app.py
```

Bạn sẽ thấy:

```text
 * Running on http://0.0.0.0:5001
```

---

## 5. Test xem dữ liệu có vào SQLite chưa

### 5.2. Xem trực tiếp bằng sqlite3

Trong terminal:

```bash
cd ~/iot_lab_backend
sqlite3 database.db
```

Trong CLI `sqlite>`:

```sql
.headers on
.mode column
SELECT id, node_id, timestamp_iso, temp, eco2, tvoc, overall_risk_level
FROM measurement
ORDER BY id DESC
LIMIT 5;
```

Bạn sẽ thấy các bản ghi mới nhất.

Gõ `.quit` để thoát.

---

## 6. (Tuỳ chọn) Gọi thử API `latest` bằng browser / curl

Ví dụ node01:

```bash
curl http://<IP_Ubuntu>:5001/api/measurement/latest/node01
```

Sẽ trả JSON:

```json
{
  "id": 10,
  "node_id": "node01",
  "temp": 29.8,
  "eco2": 440,
  "tvoc": 0,
  "overall_risk_level": "SAFE",
  ...
}
```

---

## 7. Tóm tắt những gì bạn vừa hoàn thành

Pipeline mới:

```text
[Node ESP32] --ESP-NOW-->
[Gateway ESP32] --MQTT-->
[MQTT Broker] --> [Node-RED calc_env_fn]
                   ├→ Dashboard
                   └→ HTTP POST --> [Flask API] --> [SQLite database.db]
```

Đây là **kiến trúc IoT hoàn chỉnh**: sensing → edge protocol → gateway → message bus → processing → storage → visualization.

---

## Bước tiếp theo gợi ý

Bạn có thể chọn:

1. **Thêm API xem lịch sử cho 1 node** (GET `/api/measurement/history?node_id=node01&limit=100`) rồi dùng Node-RED / front-end khác để vẽ chart từ SQLite.
2. **Log thêm bảng `alert`** chỉ lưu những bản ghi `overall_risk_level = 'DANGER'`.
3. Hoặc chuyển sang **Giai đoạn 3: gửi cảnh báo Telegram** khi `overall_risk_level = "DANGER"` (dùng chính dữ liệu sau `calc_env_fn`).

Bạn thích làm tiếp phần nào, nói mình dẫn luôn từng bước 😄
