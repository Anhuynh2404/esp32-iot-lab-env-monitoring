# i2c_lcd.py
import time
from lcd_api import LcdApi

# PCF8574 pins mapping to LCD:
# P0->RS, P1->RW, P2->E, P3->Backlight, P4..P7->D4..D7
MASK_RS = 0x01
MASK_RW = 0x02
MASK_E  = 0x04
MASK_BL = 0x08

class I2cLcd(LcdApi):
    def __init__(self, i2c, i2c_addr, num_lines, num_columns):
        self.i2c = i2c
        self.i2c_addr = i2c_addr
        self.backlight = MASK_BL

        super().__init__(num_lines, num_columns)

        # init sequence
        time.sleep_ms(20)
        self.hal_write_init_nibble(0x03)
        time.sleep_ms(5)
        self.hal_write_init_nibble(0x03)
        time.sleep_ms(1)
        self.hal_write_init_nibble(0x03)
        time.sleep_ms(1)
        self.hal_write_init_nibble(0x02)  # 4-bit mode

        self.hal_write_command(self.LCD_FUNCTION | self.LCD_FUNCTION_2LINES)
        self.hal_write_command(self.LCD_ON_CTRL | self.LCD_ON_DISPLAY)
        self.hal_write_command(self.LCD_CLR)
        time.sleep_ms(2)
        self.hal_write_command(self.LCD_ENTRY_MODE | self.LCD_ENTRY_INC)

    def hal_backlight_on(self):
        self.backlight = MASK_BL
        self.i2c.writeto(self.i2c_addr, bytes([self.backlight]))

    def hal_backlight_off(self):
        self.backlight = 0
        self.i2c.writeto(self.i2c_addr, bytes([self.backlight]))

    def hal_write_init_nibble(self, nibble):
        self.hal_write_4bits(nibble, 0)

    def hal_write_command(self, cmd):
        self.hal_write_8bits(cmd, 0)

    def hal_write_data(self, data):
        self.hal_write_8bits(data, MASK_RS)

    def hal_write_8bits(self, value, mode):
        self.hal_write_4bits(value >> 4, mode)
        self.hal_write_4bits(value & 0x0F, mode)

    def hal_write_4bits(self, nibble, mode):
        data = (nibble << 4) | mode | self.backlight
        self.pulse_enable(data)

    def pulse_enable(self, data):
        self.i2c.writeto(self.i2c_addr, bytes([data | MASK_E]))
        time.sleep_us(10)
        self.i2c.writeto(self.i2c_addr, bytes([data & ~MASK_E]))
        time.sleep_us(50)
