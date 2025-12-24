# ccs811.py - MicroPython driver for CCS811 air quality sensor (CJMCU-811)
# Works with ESP32/ESP8266/RP2040
# Address: 0x5A (ADD pin -> GND)

import time

_REG_STATUS = 0x00
_REG_MEAS_MODE = 0x01
_REG_ALG_RESULT = 0x02
_REG_RAW_DATA = 0x03
_REG_ENV_DATA = 0x05
_REG_NTC = 0x06
_REG_THRESHOLDS = 0x10
_REG_BASELINE = 0x11
_REG_HW_ID = 0x20
_REG_ERROR_ID = 0xE0
_REG_SW_RESET = 0xFF

_HW_ID_CODE = 0x81


class CCS811:
    def __init__(self, i2c, addr=0x5A):
        self.i2c = i2c
        self.addr = addr

        # Check Hardware ID
        if self._read8(_REG_HW_ID) != _HW_ID_CODE:
            raise ValueError("CCS811: Wrong hardware ID")

        # Reset
        self._sw_reset()
        time.sleep(0.1)

        # Start application
        self._start_app()
        time.sleep(0.1)

        # Mode 1: Constant power, measurement every second
        self.set_mode(1)

    # ---------------- Low level I2C ----------------
    def read(self):
        """Trả về (eCO2, tVOC) hoặc (None, None) nếu chưa sẵn sàng"""
        if not self.data_ready():
            return None, None
        data = self.i2c.readfrom_mem(self.addr, _REG_ALG_RESULT, 4)
        eco2 = (data[0] << 8) | data[1]
        tvoc = (data[2] << 8) | data[3]
        return eco2, tvoc

    def _read8(self, register):
        return self.i2c.readfrom_mem(self.addr, register, 1)[0]

    def _read16(self, register):
        data = self.i2c.readfrom_mem(self.addr, register, 2)
        return (data[0] << 8) | data[1]

    def _write(self, register, data):
        if isinstance(data, int):
            data = bytes([data])
        self.i2c.writeto_mem(self.addr, register, data)

    # ---------------- Reset & Start ----------------
    def _sw_reset(self):
        seq = bytes([0x11, 0xE5, 0x72, 0x8A])
        self._write(_REG_SW_RESET, seq)

    def _start_app(self):
        self.i2c.writeto(self.addr, bytes([0xF4]))

    # ---------------- Modes ----------------
    def set_mode(self, mode):
        """
        mode:
        0 = Idle
        1 = Constant power, 1s measurement
        2 = Pulse heating, 10s measurement
        3 = Low power, 60s measurement
        """
        if mode < 0 or mode > 4:
            raise ValueError("Invalid mode")

        current = self._read8(_REG_MEAS_MODE)
        current &= 0xE3
        current |= (mode << 4)
        self._write(_REG_MEAS_MODE, current)

    # ---------------- Data Ready ----------------
    def data_ready(self):
        status = self._read8(_REG_STATUS)
        return status & 0x08 != 0

    # ---------------- Read Measurements ----------------
    @property
    def eCO2(self):
        if not self.data_ready():
            return None
        data = self.i2c.readfrom_mem(self.addr, _REG_ALG_RESULT, 4)
        return (data[0] << 8) | data[1]

    @property
    def tVOC(self):
        if not self.data_ready():
            return None
        data = self.i2c.readfrom_mem(self.addr, _REG_ALG_RESULT, 4)
        return (data[2] << 8) | data[3]

    # ---------------- Diagnostics ----------------
    @property
    def error(self):
        err = self._read8(_REG_ERROR_ID)
        return err if err != 0 else None

