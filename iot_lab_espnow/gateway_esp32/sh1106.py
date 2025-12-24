from micropython import const
import framebuf

# SH1106 commands
SET_CONTRAST        = const(0x81)
SET_NORM_INV        = const(0xA6)
SET_DISP            = const(0xAE)
SET_SCAN_DIR        = const(0xC0)
SET_SEG_REMAP       = const(0xA0)
SET_MUX_RATIO       = const(0xA8)
SET_DISP_OFFSET     = const(0xD3)
SET_DISP_START_LINE = const(0x40)
SET_CHARGE_PUMP     = const(0x8D)
SET_COM_PIN_CFG     = const(0xDA)
SET_VCOM_DESEL      = const(0xDB)
SET_DISP_CLK_DIV    = const(0xD5)
SET_PRECHARGE       = const(0xD9)

class SH1106_I2C(framebuf.FrameBuffer):
    def __init__(self, width, height, i2c, addr=0x3C, rotate=0):
        self.width = width
        self.height = height
        self.i2c = i2c
        self.addr = addr
        self.rotate = rotate

        self.pages = self.height // 8
        self.buffer = bytearray(self.width * self.pages)
        super().__init__(self.buffer, self.width, self.height, framebuf.MONO_VLSB)

        self._init_display()

    def _write_cmd(self, cmd):
        self.i2c.writeto(self.addr, bytes([0x00, cmd]))

    def _init_display(self):
        self._write_cmd(SET_DISP | 0x00)  # display off
        self._write_cmd(SET_DISP_CLK_DIV); self._write_cmd(0x80)
        self._write_cmd(SET_MUX_RATIO);    self._write_cmd(self.height - 1)
        self._write_cmd(SET_DISP_OFFSET);  self._write_cmd(0x00)
        self._write_cmd(SET_DISP_START_LINE | 0x00)
        self._write_cmd(SET_CHARGE_PUMP);  self._write_cmd(0x14)
        self._write_cmd(SET_SEG_REMAP | 0x01)
        self._write_cmd(SET_SCAN_DIR | 0x08)  # COM scan dec
        self._write_cmd(SET_COM_PIN_CFG); self._write_cmd(0x12 if self.height == 64 else 0x02)
        self._write_cmd(SET_CONTRAST);    self._write_cmd(0x7F)
        self._write_cmd(SET_PRECHARGE);   self._write_cmd(0xF1)
        self._write_cmd(SET_VCOM_DESEL);  self._write_cmd(0x40)
        self._write_cmd(SET_NORM_INV)
        self._write_cmd(SET_DISP | 0x01)  # display on
        self.fill(0)
        self.show()

    def show(self):
        # SH1106 has 132 columns; typical 128x64 panels use x offset = 2
        x_offset = 2

        for page in range(self.pages):
            self._write_cmd(0xB0 + page)              # set page address
            self._write_cmd(0x02 + (x_offset & 0x0F)) # lower column
            self._write_cmd(0x10 + ((x_offset >> 4) & 0x0F))  # higher column

            start = self.width * page
            end = start + self.width
            # 0x40 = data stream
            self.i2c.writeto(self.addr, b'\x40' + self.buffer[start:end])
