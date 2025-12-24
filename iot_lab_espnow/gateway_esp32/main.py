import network
import time
import machine
import espnow
import ujson
import uasyncio as asyncio
from umqtt.simple import MQTTClient

import config
from sh1106 import SH1106_I2C

# =========================
# WIFI
# =========================
def wifi_connect():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Connecting WiFi...")
        wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
        for _ in range(20):
            if wlan.isconnected():
                print("WiFi OK:", wlan.ifconfig())
                print("WiFi channel:", wlan.config("channel"))
                return True
            time.sleep(1)
            print("  waiting WiFi...")
        print("WiFi FAILED")
        return False
    print("WiFi already connected:", wlan.ifconfig())
    return True

# =========================
# MQTT
# =========================
mqtt_client = None

def mqtt_connect():
    global mqtt_client
    print("Connecting MQTT...")
    mqtt_client = MQTTClient(
        client_id=config.MQTT_CLIENT_ID,
        server=config.MQTT_BROKER,
        port=config.MQTT_PORT,
        keepalive=30,
    )
    mqtt_client.connect()
    print("MQTT connected")

def mqtt_safe_publish(topic, payload):
    global mqtt_client
    if mqtt_client is None:
        return False
    try:
        mqtt_client.publish(topic, payload)
        return True
    except Exception as e:
        print("MQTT publish error:", e)
        return False

# =========================
# ESPNOW
# =========================
def init_espnow():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    e = espnow.ESPNow()
    e.active(True)
    return e

# =========================
# OLED SH1106
# =========================
def init_oled():
    time.sleep_ms(200)

    i2c = machine.I2C(
        0,
        scl=machine.Pin(config.I2C_SCL),
        sda=machine.Pin(config.I2C_SDA),
        freq=400000
    )

    addrs = i2c.scan()
    print("I2C scan:", addrs)
    if not addrs:
        raise RuntimeError("No I2C device found (OLED). Check wiring!")

    # Ưu tiên addr trong config nếu có, nếu không thì tự chọn 0x3C/0x3D
    addr = getattr(config, "OLED_ADDR", None)
    if addr is None:
        if 0x3C in addrs:
            addr = 0x3C
        elif 0x3D in addrs:
            addr = 0x3D
        else:
            addr = addrs[0]

    oled = SH1106_I2C(128, 64, i2c, addr=addr)

    oled.fill(0)
    oled.text("Gateway booting", 0, 0)
    oled.text("WiFi + MQTT...", 0, 12)
    oled.text("OLED addr {}".format(hex(addr)), 0, 24)
    oled.show()
    return oled

def fmt_float(v, nd=1, blank="--"):
    try:
        if v is None:
            return blank
        return ("{0:." + str(nd) + "f}").format(float(v))
    except:
        return blank

def fmt_int(v, blank="--"):
    try:
        if v is None:
            return blank
        return str(int(v))
    except:
        return blank

# cache dữ liệu node
latest = {}     # node_id -> dict
last_seen = {}  # node_id -> ticks_ms

# =========================
# TASK: Receive ESPNOW (non-blocking)
# =========================
async def espnow_rx_task(e):
    global latest, last_seen

    while True:
        try:
            host, msg = e.recv(0)   # non-blocking
        except:
            host, msg = None, None

        if msg:
            try:
                data = ujson.loads(msg)
            except Exception as ex:
                print("JSON parse error:", ex, "raw:", msg)
                await asyncio.sleep_ms(5)
                continue

            node_id = data.get("node_id", "unknown")
            latest[node_id] = data
            last_seen[node_id] = time.ticks_ms()

            topic = config.MQTT_BASE_TOPIC + b"/" + node_id.encode() + b"/sensor"
            payload = ujson.dumps(data)

            if not mqtt_safe_publish(topic, payload):
                try:
                    mqtt_connect()
                    mqtt_safe_publish(topic, payload)
                except Exception as ex:
                    print("MQTT reconnect failed:", ex)

            print("RX", node_id, "=>", payload)

        await asyncio.sleep_ms(5)

# =========================
# TASK: OLED render
# =========================
async def oled_task(oled):
    idx = 0
    page = 0  # 0 = overview, 1 = details

    node_ids = getattr(config, "NODE_IDS", ["node01", "node02"])
    offline_ms = getattr(config, "OFFLINE_MS", 15000)
    page_ms = getattr(config, "OLED_PAGE_MS", 1500)  # thời gian mỗi trang

    while True:
        if not node_ids:
            await asyncio.sleep_ms(500)
            continue

        node_id = node_ids[idx % len(node_ids)]
        d = latest.get(node_id)

        age_ms = None
        if node_id in last_seen:
            age_ms = time.ticks_diff(time.ticks_ms(), last_seen[node_id])

        oled.fill(0)

        # ===== HEADER =====
        if page == 0:
            oled.text("Gateway RX", 0, 0)
        else:
            oled.text("Env Details", 0, 0)
        oled.hline(0, 10, 128, 1)

        # ===== OFFLINE =====
        if (not d) or (age_ms is not None and age_ms > offline_ms):
            sec = 0 if age_ms is None else int(age_ms // 1000)
            oled.text("Node: {}".format(node_id), 0, 14)
            oled.text("Status: OFFLINE", 0, 28)
            oled.text("Last: {}s".format(sec), 0, 40)

            oled.show()
            await asyncio.sleep_ms(page_ms)

            # chuyển node luôn nếu offline
            page = 0
            idx += 1
            continue

        # ===== ONLINE =====
        if page == 0:
            # ---------- PAGE 1: OVERVIEW ----------
            oled.text("Node: {}".format(node_id), 0, 14)

            st = d.get("status", "OK")
            oled.text("Status: {}".format(st), 0, 28)

            t = d.get("temp")
            oled.text("T:{}C".format(fmt_float(t, 1)), 0, 40)

            eco2 = d.get("eco2")
            h = d.get("hum")

            if eco2 is not None:
                oled.text("CO2:{}ppm".format(fmt_int(eco2)), 0, 52)
            else:
                oled.text("H:{}%".format(fmt_int(h)), 0, 52)

        else:
            # ---------- PAGE 2: DETAILS ----------
            lux = d.get("lux")
            pres = d.get("pressure")
            tvoc = d.get("tvoc")

            oled.text("Node: {}".format(node_id), 0, 14)

            if lux is None and pres is None and tvoc is None:
                oled.text("No extra data", 0, 32)
            else:
                oled.text("Lux:{} lx".format(fmt_int(lux)), 0, 28)
                oled.text("Pres:{} hPa".format(fmt_int(pres)), 0, 40)
                oled.text("TVOC:{} ppb".format(fmt_int(tvoc)), 0, 52)

        oled.show()
        await asyncio.sleep_ms(page_ms)

        # ===== CHUYỂN TRANG / NODE =====
        if page == 0:
            page = 1
        else:
            page = 0
            idx += 1

# =========================
# MAIN
# =========================
async def main():
    oled = init_oled()

    if not wifi_connect():
        oled.fill(0)
        oled.text("WiFi FAILED", 0, 0)
        oled.text("Check SSID", 0, 12)
        oled.show()
        return

    try:
        mqtt_connect()
    except Exception as e:
        print("MQTT initial connect failed:", e)

    oled.fill(0)
    oled.text("Gateway READY", 0, 0)
    oled.text("ESP-NOW RX...", 0, 12)
    oled.show()

    e = init_espnow()

    asyncio.create_task(espnow_rx_task(e))
    asyncio.create_task(oled_task(oled))

    while True:
        await asyncio.sleep(1)

try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()
