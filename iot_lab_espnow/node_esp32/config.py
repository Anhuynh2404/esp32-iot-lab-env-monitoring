import binascii
WIFI_SSID = "Annn"
WIFI_PASSWORD = "12345678" 


# Node info
NODE_ID = "node01"


PUBLISH_INTERVAL = 5
SEND_INTERVAL = 5

GATEWAY_MAC_HEX = "a4cf1287ca40"   

# Convert sang dạng bytes để dùng với espnow
GATEWAY_MAC = binascii.unhexlify(GATEWAY_MAC_HEX)

I2C_SDA = 21   # GPIO21
I2C_SCL = 22   # GPIO22

# LED
LED_GREEN_PIN = 2   # D2: LED xanh
LED_RED_PIN   = 4   # D4: LED đỏ

SEND_PERIOD_MS = 5000
NODE_SLOT_MS   = 0         # node01 slot
SLOT_JITTER_MS = 80
