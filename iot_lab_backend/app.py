from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import time
import json

app = Flask(__name__, static_folder="static", static_url_path="/static")
CORS(app)

DB_PATH = "database.db"

# =========================
# DB helpers
# =========================
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def now_ts():
    return int(time.time())

def coerce_int(v):
    try:
        if v is None:
            return None
        return int(v)
    except:
        return None

def coerce_float(v):
    try:
        if v is None:
            return None
        return float(v)
    except:
        return None

# =========================
# Node-RED payload unpack
# =========================
def extract_payload(obj):
    """
    Node-RED hay gửi nhiều dạng:
      A) { node_id, ts, temp... }
      B) { payload: {...} }
      C) { payload: "json-string" }
      D) { station_id, node_id, ts, data: {...} }
      E) { topic: "lab/room1/node01/sensor", payload: {...} }
    Hàm này lột ra dict dữ liệu đo đạc cuối cùng.
    """
    if not isinstance(obj, dict):
        return obj

    # 1) payload nested
    if "payload" in obj:
        p = obj["payload"]
        if isinstance(p, dict):
            # nếu có topic ở ngoài thì giữ lại để suy node_id
            if "topic" in obj and "topic" not in p:
                p = dict(p)
                p["topic"] = obj["topic"]
            return p
        if isinstance(p, str):
            try:
                parsed = json.loads(p)
                if isinstance(parsed, dict) and "topic" in obj and "topic" not in parsed:
                    parsed["topic"] = obj["topic"]
                return parsed
            except:
                return obj

    # 2) data nested
    if "data" in obj and isinstance(obj["data"], dict):
        merged = dict(obj["data"])
        for k in ("node_id", "device_id", "station_id", "ts", "status", "topic"):
            if k in obj and k not in merged:
                merged[k] = obj[k]
        return merged

    return obj

def is_fuzzy_payload(obj: dict) -> bool:
    if not isinstance(obj, dict):
        return False
    # fuzzy summary thường có risk + merged
    return isinstance(obj.get("risk"), dict) and isinstance(obj.get("merged"), dict)

def normalize_fuzzy(original: dict) -> dict:
    payload = extract_payload(original)
    if not isinstance(payload, dict):
        raise ValueError("Payload is not an object")

    merged = payload.get("merged") or {}
    risk = payload.get("risk") or {}
    sources = payload.get("sources") or {}

    station_id = payload.get("station_id") or "lab/room1"
    ts = coerce_int(payload.get("ts")) or now_ts()

    # nguồn node timestamps (optional)
    node01_ts = None
    node02_ts = None
    if isinstance(sources, dict):
        n1 = sources.get("node01")
        n2 = sources.get("node02")
        if isinstance(n1, dict): node01_ts = coerce_int(n1.get("ts"))
        if isinstance(n2, dict): node02_ts = coerce_int(n2.get("ts"))

    row = {
        "station_id": str(station_id),
        "ts": ts,

        "temp_avg": coerce_float(merged.get("temp_avg")),
        "hum": coerce_float(merged.get("hum_from_node02") or merged.get("hum")),
        "pressure": coerce_float(merged.get("pressure_from_node01") or merged.get("pressure")),
        "lux": coerce_float(merged.get("lux_from_node01") or merged.get("lux")),
        "eco2": coerce_int(merged.get("eco2_from_node01") or merged.get("eco2")),
        "tvoc": coerce_int(merged.get("tvoc_from_node01") or merged.get("tvoc")),

        "risk_level": risk.get("level") or "LOW",
        "risk_score": coerce_int(risk.get("score")) or 0,
        "fire_score": coerce_int(risk.get("fire_score")),
        "gas_score": coerce_int(risk.get("gas_score")),
        "env_score": coerce_int(risk.get("env_score")),
        "sensor_fail": 1 if risk.get("sensor_fail") else 0,

        "node01_ts": node01_ts,
        "node02_ts": node02_ts,
    }
    return row

def normalize_payload(original: dict) -> dict:
    """
    Chuẩn hóa thành format lưu DB:
    {
      node_id, ts, temp, hum, pressure, lux, eco2, tvoc, status
    }
    """
    payload = extract_payload(original)
    if not isinstance(payload, dict):
        raise ValueError("Payload is not an object")

    # node_id ưu tiên
    node_id = payload.get("node_id") or payload.get("device_id") or payload.get("id")

    # nếu thiếu node_id: thử parse từ topic dạng lab/room1/<node_id>/sensor
    if not node_id:
        topic = payload.get("topic")
        if isinstance(topic, str):
            parts = topic.strip().split("/")
            if len(parts) >= 2:
                node_id = parts[-2]

    if not node_id:
        raise ValueError("Missing node_id")

    # ts
    ts = coerce_int(payload.get("ts"))
    if not ts or ts < 1_000_000_000:
        ts = now_ts()

    # map field name linh hoạt (Node-RED đôi khi đổi key)
    temp = payload.get("temp", payload.get("temperature"))
    hum = payload.get("hum", payload.get("humidity"))
    pres = payload.get("pressure", payload.get("press"))
    lux = payload.get("lux", payload.get("light"))
    eco2 = payload.get("eco2", payload.get("eCO2"))
    tvoc = payload.get("tvoc", payload.get("tVOC"))

    row = {
        "node_id": str(node_id),
        "ts": ts,
        "temp": coerce_float(temp),
        "hum": coerce_float(hum),
        "pressure": coerce_float(pres),
        "lux": coerce_float(lux),
        "eco2": coerce_int(eco2),
        "tvoc": coerce_int(tvoc),
        "status": payload.get("status") or "OK",
    }
    return row

def upsert_latest(conn, row, raw_json: str, received_at: int):
    conn.execute(
        """
        INSERT INTO latest(node_id, ts, temp, hum, pressure, lux, eco2, tvoc, status, raw_json, received_at)
        VALUES(?,?,?,?,?,?,?,?,?,?,?)
        ON CONFLICT(node_id) DO UPDATE SET
            ts=excluded.ts,
            temp=excluded.temp,
            hum=excluded.hum,
            pressure=excluded.pressure,
            lux=excluded.lux,
            eco2=excluded.eco2,
            tvoc=excluded.tvoc,
            status=excluded.status,
            raw_json=excluded.raw_json,
            received_at=excluded.received_at
        """,
        (
            row["node_id"], row["ts"], row["temp"], row["hum"], row["pressure"], row["lux"],
            row["eco2"], row["tvoc"], row["status"], raw_json, received_at
        ),
    )

# =========================
# APIs
# =========================
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"ok": True, "ts": now_ts()})

@app.route("/api/ingest", methods=["POST"])
def ingest():
    original = request.get_json(silent=True)
    if original is None:
        return jsonify({"ok": False, "error": "Invalid JSON"}), 400

    received_at = now_ts()
    raw_json = json.dumps(original, ensure_ascii=False)

    # ---- Case B: FUZZY SUMMARY ----
    if is_fuzzy_payload(original):
        try:
            row = normalize_fuzzy(original)
        except Exception as e:
            return jsonify({"ok": False, "error": str(e)}), 400

        conn = get_db()
        try:
            conn.execute(
                """
                INSERT INTO risk_events(
                    station_id, ts, node01_ts, node02_ts,
                    temp_avg, hum, pressure, lux, eco2, tvoc,
                    risk_level, risk_score, fire_score, gas_score, env_score, sensor_fail,
                    raw_json, received_at
                )
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    row["station_id"], row["ts"], row["node01_ts"], row["node02_ts"],
                    row["temp_avg"], row["hum"], row["pressure"], row["lux"], row["eco2"], row["tvoc"],
                    row["risk_level"], row["risk_score"], row["fire_score"], row["gas_score"], row["env_score"], row["sensor_fail"],
                    raw_json, received_at
                )
            )
            conn.commit()
        finally:
            conn.close()

        return jsonify({
            "ok": True,
            "kind": "fuzzy",
            "station_id": row["station_id"],
            "ts": row["ts"],
            "risk_level": row["risk_level"],
            "risk_score": row["risk_score"]
        })

    # ---- Case A: SENSOR MESSAGE ----
    try:
        row = normalize_payload(original)
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 400

    conn = get_db()
    try:
        try:
            conn.execute(
                """
                INSERT INTO measurements(node_id, ts, temp, hum, pressure, lux, eco2, tvoc, status, raw_json, received_at)
                VALUES(?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    row["node_id"], row["ts"], row["temp"], row["hum"], row["pressure"], row["lux"],
                    row["eco2"], row["tvoc"], row["status"], raw_json, received_at
                ),
            )
            inserted = True
        except sqlite3.IntegrityError:
            inserted = False

        upsert_latest(conn, row, raw_json, received_at)
        conn.commit()
    finally:
        conn.close()

    return jsonify({"ok": True, "kind": "sensor", "inserted": inserted, "node_id": row["node_id"], "ts": row["ts"]})

@app.route("/api/nodes", methods=["GET"])
def nodes():
    conn = get_db()
    try:
        rows = conn.execute("SELECT node_id, ts, received_at, status FROM latest ORDER BY node_id").fetchall()
        data = [dict(r) for r in rows]
    finally:
        conn.close()
    return jsonify({"ok": True, "nodes": data})

@app.route("/api/latest", methods=["GET"])
def latest_all():
    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT node_id, ts, temp, hum, pressure, lux, eco2, tvoc, status, received_at
            FROM latest
            ORDER BY node_id
            """
        ).fetchall()
        data = [dict(r) for r in rows]
    finally:
        conn.close()
    return jsonify({"ok": True, "items": data})

@app.route("/api/latest/<node_id>", methods=["GET"])
def latest_one(node_id):
    conn = get_db()
    try:
        row = conn.execute(
            """
            SELECT node_id, ts, temp, hum, pressure, lux, eco2, tvoc, status, received_at
            FROM latest
            WHERE node_id=?
            """,
            (node_id,),
        ).fetchone()
        if not row:
            return jsonify({"ok": False, "error": "Not found"}), 404
        data = dict(row)
    finally:
        conn.close()
    return jsonify({"ok": True, "item": data})

@app.route("/api/history", methods=["GET"])
def history():
    node_id = request.args.get("node_id")
    limit = request.args.get("limit", "200")
    try:
        limit = max(1, min(2000, int(limit)))
    except:
        limit = 200

    conn = get_db()
    try:
        if node_id:
            rows = conn.execute(
                """
                SELECT node_id, ts, temp, hum, pressure, lux, eco2, tvoc, status, received_at
                FROM measurements
                WHERE node_id=?
                ORDER BY ts DESC
                LIMIT ?
                """,
                (node_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT node_id, ts, temp, hum, pressure, lux, eco2, tvoc, status, received_at
                FROM measurements
                ORDER BY ts DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        data = [dict(r) for r in rows]
    finally:
        conn.close()

    return jsonify({"ok": True, "items": data})

# =========================
# Static pages
# =========================
@app.route("/")
def root():
    return send_from_directory("static", "history.html")

@app.route("/history")
def history_page():
    return send_from_directory("static", "history.html")
@app.route("/api/risk_history", methods=["GET"])
def risk_history():
    station_id = request.args.get("station_id", "lab/room1")
    limit = request.args.get("limit", "200")
    try:
        limit = max(1, min(2000, int(limit)))
    except:
        limit = 200

    conn = get_db()
    try:
        rows = conn.execute(
            """
            SELECT station_id, ts, temp_avg, hum, pressure, lux, eco2, tvoc,
                   risk_level, risk_score, fire_score, gas_score, env_score, sensor_fail
            FROM risk_events
            WHERE station_id=?
            ORDER BY ts DESC
            LIMIT ?
            """,
            (station_id, limit),
        ).fetchall()
        data = [dict(r) for r in rows]
    finally:
        conn.close()

    return jsonify({"ok": True, "items": data})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
