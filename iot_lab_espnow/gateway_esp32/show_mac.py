# gateway_esp32/show_mac.py

import network
import binascii

sta = network.WLAN(network.STA_IF)
sta.active(True)

mac = sta.config('mac')
print("STA MAC:", binascii.hexlify(mac))
