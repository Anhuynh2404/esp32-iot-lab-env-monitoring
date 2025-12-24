import time
import machine
import ujson
import uasyncio as asyncio
import network
import espnow

import bme280
import bh1750
import ccs811

import config
import urandom

# ---------- WiFi ----------
def connect_wifi():
    sta = network.WLAN(network.STA_IF)
    if not sta.active():
        sta.active(True)

    if not sta.isconnected():
        print("Node: connecting WiFi...")
        sta.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
        timeout = 20
        while timeout > 0 and not sta.isconnected():
            print("  waiting...", timeout)
            time.sleep(1)
            timeout -= 1

    if sta.isconnected():
        print("Node WiFi connected:", sta.ifconfig())
        print("Node WiFi channel:", sta.config('channel'))
        return sta
    else:
        print("Node WiFi connect FAILED")
        return None


# ---------- LED ----------
led_green = machine.Pin(config.LED_GREEN_PIN, machine.Pin.OUT)
led_red   = machine.Pin(config.LED_RED_PIN,   machine.Pin.OUT)

def led_ok():
    led_green.value(1)
    led_red.value(0)

def led_error():
    led_green.value(0)
    led_red.value(1)


# ---------- I2C & CẢM BIẾN ----------
# I2C: SDA=21, SCL=22 
i2c = machine.I2C(
    0,
    scl=machine.Pin(config.I2C_SCL),
    sda=machine.Pin(config.I2C_SDA),
    freq=100000
)

print("I2C scan:", i2c.scan()) 

# BME280 (0x76) 
bme = bme280.BME280(i2c=i2c, address=0x76)

# BH1750 (0x23)
light = bh1750.BH1750(i2c)

# CCS811 / CJMCU-811 (0x5A)
gas = ccs811.CCS811(i2c=i2c, addr=0x5A)


# ---------- ESP-NOW ----------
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
        print("ESP-NOW add_peer error (có thể đã tồn tại):", ex)

    return e


esp = init_espnow()


# ---------- HÀM ĐỌC CẢM BIẾN ----------
def read_bme280():
    try:
        vals = bme.values
        print("BME280 raw values:", vals)  

        if len(vals) == 3:
            temp_s, pres_s, _ = vals     
        elif len(vals) == 2:
            temp_s, pres_s = vals         
        else:
            raise ValueError("Unexpected bme.values len=%d" % len(vals))

        temp_c = float(temp_s[:-1])       
        pres_hpa = float(pres_s[:-3])     

        return temp_c, pres_hpa, "OK"

    except Exception as e:
        print("Error read BME280:", e)
        return None, None, "ERROR_BME280"



def read_bh1750():
    try:
        lux = light.luminance(bh1750.BH1750.CONT_HIRES_1)
        return lux, "OK"
    except Exception as e:
        print("Error read BH1750:", e)
        return None, "ERROR_BH1750"


def read_ccs811():
    try:
        if gas.data_ready():
            eco2 = gas.eCO2    # ppm
            tvoc = gas.tVOC    # ppb

            if tvoc is None:
                tvoc = 0   

            return eco2, tvoc, "OK"
        else:
            print("CCS811 not ready yet.")
            return None, None, "NOT_READY"
    except Exception as e:
        print("Error read CCS811:", e)
        return None, None, "ERROR_CCS811"

#------------- Chờ đến đúng slot gửi -------------
def wait_until_slot():
    now = time.ticks_ms()
    period = config.SEND_PERIOD_MS
    slot = config.NODE_SLOT_MS

    base = now - (now % period)
    target = time.ticks_add(base, slot)

    if time.ticks_diff(target, now) <= 0:
        target = time.ticks_add(base, period + slot)

    jitter = urandom.getrandbits(7) % (config.SLOT_JITTER_MS + 1)
    target = time.ticks_add(target, jitter)

    while time.ticks_diff(target, time.ticks_ms()) > 0:
        time.sleep_ms(10)

# ---------- Task gửi dữ liệu ----------
async def send_task():
    if esp is None:
        print("ESP-NOW not initialized, exit send_task.")
        led_error()
        return

    while True:
        wait_until_slot()
        ts = time.time()
        node_status = "OK"

        temp, pres, st_bme = read_bme280()
        if st_bme != "OK":
            node_status = st_bme

        lux, st_bh = read_bh1750()
        if st_bh != "OK" and node_status == "OK":
            node_status = st_bh

        eco2, tvoc, st_ccs = read_ccs811()
        if st_ccs not in ("OK", "NOT_READY") and node_status == "OK":
            node_status = st_ccs

        data = {
            "node_id": config.NODE_ID,
            "ts": ts,
            "temp": temp,       # °C
            "pressure": pres,   # hPa
            "lux": lux,         # lx
            "eco2": eco2,       # ppm
            "tvoc": tvoc,       # ppb
            "status": node_status,
        }
        payload = ujson.dumps(data)
        try:
            print("Sending via ESP-NOW:", payload)
            esp.send(config.GATEWAY_MAC, payload)
            led_ok()
        except OSError as e:
            print("Error sending ESP-NOW:", e)
            led_error()

        await asyncio.sleep(config.SEND_INTERVAL)


async def main():
    asyncio.create_task(send_task())
    while True:
        await asyncio.sleep(1)


try:
    asyncio.run(main())
finally:
    asyncio.new_event_loop()
    print("Program ended.")