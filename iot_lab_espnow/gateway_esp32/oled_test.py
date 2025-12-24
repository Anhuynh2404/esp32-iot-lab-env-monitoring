from machine import Pin, I2C
import time
from sh1106 import SH1106_I2C

# ESP32 default: SDA=21, SCL=22
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)

addrs = i2c.scan()
print("I2C scan:", addrs)

if not addrs:
    raise RuntimeError("No I2C device found. Check wiring!")

# thử 0x3C trước, nếu không được đổi 0x3D
OLED_ADDR = 0x3C
if OLED_ADDR not in addrs and 0x3D in addrs:
    OLED_ADDR = 0x3D

# SH1106 1.3inch thường là 128x64
oled = SH1106_I2C(128, 64, i2c, addr=OLED_ADDR)

oled.fill(0)
oled.text("SH1106 OLED", 0, 0)
oled.text("I2C OK addr:", 0, 12)
oled.text(hex(OLED_ADDR), 0, 24)
oled.text("Hello Hoang!", 0, 40)

# vẽ khung
oled.hline(0, 54, 128, 1)
oled.vline(0, 0, 64, 1)
oled.vline(127, 0, 64, 1)
oled.show()

# nhấp nháy dấu chấm để test refresh
x = 0
while True:
    oled.fill_rect(0, 56, 128, 8, 0)
    oled.text("tick {}".format(x), 0, 56)
    oled.show()
    x += 1
    time.sleep(1)
