"""
OLED 本地数据显示驱动模块 (树莓派端)
型号: 0.96" SSD1306, 128x64, I2C 接口
依赖: pip install adafruit-circuitpython-ssd1306 pillow

接线:
    VCC  -> 3.3V
    GND  -> GND
    SCL  -> GPIO3 (SCL)
    SDA  -> GPIO2 (SDA)

显示内容: 温湿度 / 光照 / 障碍物距离 / 车速 / 系统状态
"""

import time
from config import OLED_I2C_PORT, OLED_I2C_ADDRESS

try:
    import board
    import busio
    import adafruit_ssd1306
    from PIL import Image, ImageDraw, ImageFont
    _HW_AVAILABLE = True
except ImportError:
    _HW_AVAILABLE = False


class OLEDDisplay:
    """SSD1306 OLED 封装: 实时刷新骑行传感器数据"""

    def __init__(self, width: int = 128, height: int = 64):
        self._width = width
        self._height = height
        self._oled = None
        self._image = None
        self._draw = None
        self._font = None
        self._font_small = None

        if _HW_AVAILABLE:
            try:
                i2c = busio.I2C(board.SCL, board.SDA)
                self._oled = adafruit_ssd1306.SSD1306_I2C(
                    width, height, i2c, addr=OLED_I2C_ADDRESS
                )
                self._oled.fill(0)
                self._oled.show()
            except Exception as e:
                print(f"[OLED] 硬件初始化失败 (模拟模式): {e}")
                self._oled = None

        # 软件画布 (无论是否有硬件都维护，方便截图/调试)
        self._image = Image.new("1", (width, height))
        self._draw = ImageDraw.Draw(self._image)
        try:
            self._font = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12
            )
            self._font_small = ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 9
            )
        except Exception:
            self._font = ImageFont.load_default()
            self._font_small = self._font

    # ---------- 内部工具 ----------
    def _clear(self):
        self._draw.rectangle((0, 0, self._width, self._height), outline=0, fill=0)

    def _flush(self):
        """把软件画布推送到真实硬件"""
        if self._oled is not None:
            self._oled.image(self._image)
            self._oled.show()

    # ---------- 公共 API ----------
    def show_sensors(self, sensor: dict):
        """
        显示传感器数据
        sensor: {"temp", "humidity", "light", "distance", "speed"}
        """
        self._clear()
        lines = [
            f"Temp:  {sensor.get('temp', 0):.1f} C",
            f"Hum:   {sensor.get('humidity', 0):.0f} %",
            f"Light: {sensor.get('light', 0)}",
            f"Dist:  {sensor.get('distance', 0)} cm",
            f"Speed: {sensor.get('speed', 0)} km/h",
        ]
        y = 0
        for line in lines:
            self._draw.text((0, y), line, font=self._font_small, fill=255)
            y += 12
        self._flush()

    def show_status(self, text: str, sub: str = ""):
        """显示系统状态 (启动画面 / 错误信息)"""
        self._clear()
        self._draw.text((0, 0), text, font=self._font, fill=255)
        if sub:
            self._draw.text((0, 20), sub, font=self._font_small, fill=255)
        self._flush()

    def show_alert(self, msg: str):
        """预警信息 (居中放大)"""
        self._clear()
        self._draw.text((10, 20), "!! WARNING !!", font=self._font, fill=255)
        self._draw.text((10, 40), msg, font=self._font_small, fill=255)
        self._flush()

    def clear(self):
        self._clear()
        self._flush()

    def shutdown(self):
        if self._oled is not None:
            self._oled.fill(0)
            self._oled.show()


# ==================== 独立测试 ====================
if __name__ == "__main__":
    disp = OLEDDisplay()
    disp.show_status("Smart Cycling", "Booting...")
    time.sleep(2)
    sample = {"temp": 22.1, "humidity": 65, "light": 30, "distance": 15, "speed": 18}
    disp.show_sensors(sample)
    time.sleep(3)
    disp.show_alert("Too Close!")
    time.sleep(2)
    disp.shutdown()
