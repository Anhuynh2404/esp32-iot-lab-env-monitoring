# bh1750.py - MicroPython driver for BH1750 light sensor

import time

class BH1750:
    # Power commands
    PWR_DOWN = 0x00
    PWR_ON   = 0x01
    RESET    = 0x07

    # Measurement modes
    CONT_HIRES_1 = 0x10  # 1 lx resolution, 120ms
    CONT_HIRES_2 = 0x11  # 0.5 lx resolution, 120ms
    CONT_LORES   = 0x13  # 4 lx resolution, 16ms

    ONCE_HIRES_1 = 0x20
    ONCE_HIRES_2 = 0x21
    ONCE_LORES   = 0x23

    def __init__(self, i2c, addr=0x23):
        self.i2c = i2c
        self.addr = addr
        self.off()
        self.reset()

    def _write(self, cmd):
        self.i2c.writeto(self.addr, bytes([cmd]))

    def on(self):
        self._write(self.PWR_ON)

    def off(self):
        self._write(self.PWR_DOWN)

    def reset(self):
        self.on()
        self._write(self.RESET)

    def luminance(self, mode=CONT_HIRES_1):
        """
        Trả về giá trị lux (float)
        """
        self._write(mode)

        # Thời gian chờ tuỳ mode
        if mode in (self.CONT_HIRES_1, self.CONT_HIRES_2,
                    self.ONCE_HIRES_1, self.ONCE_HIRES_2):
            time.sleep_ms(180)
        else:
            time.sleep_ms(24)

        data = self.i2c.readfrom(self.addr, 2)
        # Data 16-bit big-endian, hệ số 1.2 theo datasheet
        raw = (data[0] << 8) | data[1]
        lux = raw / 1.2
        return lux
