"""
serial_comm.py — 树莓派 ↔ ESP32 串口通信模块
协议: JSON over UART, 波特率 115200
ESP32 发送: {"temp":25.3, "hum":60, "light":45, "dist":12, "speed":18.5}
树莓派下发: {"cmd": "beep", "val": 1}
"""
import json
import serial
from config import SERIAL_DEFAULT_PORT, SERIAL_DEFAULT_BAUD


class SerialComm:
    def __init__(self, port: str = SERIAL_DEFAULT_PORT, baud: int = SERIAL_DEFAULT_BAUD):
        self.port = port
        self.baud = baud
        self.ser = None

    def connect(self) -> bool:
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=1)
            print(f"[OK] 串口已连接: {self.port}")
            return True
        except Exception as e:
            print(f"[ERR] 串口连接失败 ({self.port}): {e}")
            self.ser = None
            return False

    def read_sensor_data(self) -> dict | None:
        """从 ESP32 读取一帧传感器数据"""
        if self.ser is None or not self.ser.in_waiting:
            return None
        try:
            line = self.ser.readline().decode("utf-8").strip()
            if line:
                return json.loads(line)
        except Exception as e:
            print(f"[WARN] 串口读取/解析失败: {e}")
        return None

    def send_control_cmd(self, cmd: str, value: int):
        """向 ESP32 下发控制指令"""
        if self.ser is None:
            return
        msg = json.dumps({"cmd": cmd, "val": value}) + "\n"
        try:
            self.ser.write(msg.encode("utf-8"))
        except Exception as e:
            print(f"[ERR] 指令下发失败: {e}")

    def close(self):
        if self.ser:
            self.ser.close()


def setup_serial_logging(port: str = SERIAL_DEFAULT_PORT, baud: int = SERIAL_DEFAULT_BAUD) -> SerialComm:
    """便捷初始化函数（兼容论文中的调用方式）"""
    comm = SerialComm(port, baud)
    comm.connect()
    return comm


if __name__ == "__main__":
    # 快速测试：持续读取传感器并打印
    comm = setup_serial_logging()
    import time
    try:
        while True:
            data = comm.read_sensor_data()
            if data:
                print("Sensor:", data)
            time.sleep(0.5)
    except KeyboardInterrupt:
        comm.close()
