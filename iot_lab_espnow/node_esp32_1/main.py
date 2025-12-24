import time
import machine
import ujson
import uasyncio as asyncio
import network
import espnow
import dht
import urandom

import config

# =========================
# WiFi (để đồng bộ channel)
# =========================
def connect_wifi():
    sta = network.WLAN(network.STA_IF)
    sta.active(True)

    if not sta.isconnected():
        print("Node(DHT): connecting WiFi...")
        sta.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
        timeout = 20
        while timeout > 0 and not sta.isconnected():
            print("  waiting...", timeout)
            time.sleep(1)
            timeout -= 1

    if sta.isconnected():
        print("Node(DHT) WiFi connected:", sta.ifconfig())
        print("Node(DHT) WiFi channel:", sta.config("channel"))
        return sta
    print("Node(DHT) WiFi connect FAILED")
    return None

# =========================
# LED
# =========================
led_green = machine.Pin(config.LED_GREEN_PIN, machine.Pin.OUT)
led_red   = machine.Pin(config.LED_RED_PIN,   machine.Pin.OUT)

def led_ok():
    led_green.value(1)
    led_red.value(0)

def led_error():
    led_green.value(0)
    led_red.value(1)

# =========================
# ESPNOW
# =========================
def init_espnow():
    sta = connect_wifi()
    if not sta or not sta.isconnected():
        print("Cannot init ESP-NOW because WiFi failed.")
        return None

    e = espnow.ESPNow()
    e.active(True)
    try:
        e.add_peer(config.GATEWAY_MAC)
        print("ESP-NOW init done, peer gateway:", config.GATEWAY_MAC)
    except OSError as ex:
        print("ESP-NOW add_peer error (maybe exists):", ex)
    return e

esp = init_espnow()

# =========================
# DHT11
# =========================
dht11 = dht.DHT11(machine.Pin(config.DHT11_PIN))

def read_dht11():
    try:
        dht11.measure()
        t = dht11.temperature()
        h = dht11.humidity()
        return float(t), float(h), "OK"
    except Exception as e:
        print("Error read DHT11:", e)
        return None, None, "ERROR_DHT11"

# =========================
# TDMA: chờ đúng slot
# =========================
def wait_until_slot():
    now = time.ticks_ms()
    period = config.SEND_PERIOD_MS
    slot = config.NODE_SLOT_MS

    base = now - (now % period)
    target = time.ticks_add(base, slot)

    # nếu đã qua slot -> nhảy chu kỳ tiếp theo
    if time.ticks_diff(target, now) <= 0:
        target = time.ticks_add(base, period + slot)

    jitter = urandom.getrandbits(7) % (config.SLOT_JITTER_MS + 1)
    target = time.ticks_add(target, jitter)

    while time.ticks_diff(target, time.ticks_ms()) > 0:
        time.sleep_ms(10)

# =========================
# Task gửi
# =========================
async def send_task():
    if esp is None:
        print("ESP-NOW not initialized.")
        led_error()
        return

    while True:
        # 1) canh slot riêng của node02
        wait_until_slot()

        # 2) đọc cảm biến
        ts = time.time()
        temp, hum, st = read_dht11()

        data = {
            "node_id": config.NODE_ID,
            "ts": ts,
            "temp": temp,
            "hum": hum,
            "status": st,
        }

        # 3) gửi
        try:
            payload = ujson.dumps(data)
            print("Sending via ESP-NOW:", payload)
            esp.send(config.GATEWAY_MAC, payload)
            led_ok()
        except Exception as e:
            print("ESP-NOW send error:", e)
            led_error()

        await asyncio.sleep(0)  

async def main():
    asyncio.create_task(send_task())
    while True:
        await asyncio.sleep(1)

try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()
    print("Program ended.")
