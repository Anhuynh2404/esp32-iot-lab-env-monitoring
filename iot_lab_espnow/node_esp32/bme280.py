# Simple BME280 / BMP280 driver (temp + humidity)
# Dùng cho ESP32 + MicroPython, I2C addr mặc định 0x76

import time
from machine import I2C

class BME280:
    def __init__(self, i2c, address=0x76):
        self.i2c = i2c
        self.address = address

        # Đọc chip ID (chỉ để in ra xem, KHÔNG raise lỗi)
        try:
            chip_id = self._read_byte(0xD0)
            print("BME/BMP chip id:", hex(chip_id))
        except OSError:
            print("Không đọc được chip id")
            chip_id = 0

        self._load_calibration()

        # Cấu hình oversampling & mode
        # humidity oversampling x1
        self._write_byte(0xF2, 0x01)
        # temp & pressure oversampling x1, normal mode
        self._write_byte(0xF4, 0x27)

    # ---------- Low level helpers ----------
    def _read_byte(self, register):
        return self.i2c.readfrom_mem(self.address, register, 1)[0]

    def _write_byte(self, register, value):
        self.i2c.writeto_mem(self.address, register, bytes([value]))

    def _read_word(self, register):
        data = self.i2c.readfrom_mem(self.address, register, 2)
        return data[1] << 8 | data[0]

    def _read_signed(self, register):
        v = self._read_word(register)
        if v > 32767:
            v -= 65536
        return v

    # ---------- Calibration ----------
    def _load_calibration(self):
        # Temperature
        self.dig_T1 = self._read_word(0x88)
        self.dig_T2 = self._read_signed(0x8A)
        self.dig_T3 = self._read_signed(0x8C)

        # Humidity (chỉ có trên BME280, BMP280 sẽ cho giá trị vô nghĩa)
        self.dig_H1 = self._read_byte(0xA1)
        self.dig_H2 = self._read_signed(0xE1)
        self.dig_H3 = self._read_byte(0xE3)
        e4 = self._read_byte(0xE4)
        e5 = self._read_byte(0xE5)
        e6 = self._read_byte(0xE6)
        self.dig_H4 = (e4 << 4) | (e5 & 0x0F)
        self.dig_H5 = (e6 << 4) | (e5 >> 4)
        self.dig_H6 = self._read_signed(0xE7)

    # ---------- Raw data ----------
    def read_raw_data(self):
        data = self.i2c.readfrom_mem(self.address, 0xF7, 8)
        press_raw = (data[0] << 12) | (data[1] << 4) | (data[2] >> 4)
        temp_raw  = (data[3] << 12) | (data[4] << 4) | (data[5] >> 4)
        hum_raw   = (data[6] << 8) | data[7]
        return temp_raw, press_raw, hum_raw

    # ---------- Compensation ----------
    def read_compensated(self):
        temp_raw, _, hum_raw = self.read_raw_data()

        # Temperature compensation
        var1 = (temp_raw / 16384.0 - self.dig_T1 / 1024.0) * self.dig_T2
        var2 = ((temp_raw / 131072.0 - self.dig_T1 / 8192.0) ** 2) * self.dig_T3
        t_fine = var1 + var2
        temperature = t_fine / 5120.0

        # Humidity compensation (nếu là BMP280 thì sẽ không đúng, nhưng ta vẫn xử lý)
        try:
            h = hum_raw - (self.dig_H4 * 64.0 + self.dig_H5 / 16.0 * temperature)
            h = h * (self.dig_H2 / 65536.0 * (1.0 + self.dig_H3 / 67108864.0 * temperature *
                 (1.0 + self.dig_H6 / 67108864.0 * temperature)))
            humidity = max(0, min(100, h))
        except Exception:
            humidity = 0.0

        return temperature, humidity

    @property
    def values(self):
        t, h = self.read_compensated()
        return "{:.2f}C".format(t), "{:.2f}%".format(h)

