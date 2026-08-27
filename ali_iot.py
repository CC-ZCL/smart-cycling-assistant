"""
阿里云 IoT 物联网平台三元组认证 + MQTT 双向通信模块
设备端 (ESP32/树莓派) 通过三元组连接阿里云，实现数据上报 + 指令下发

三元组:
    PRODUCT_KEY   - 产品标识
    DEVICE_NAME   - 设备名
    DEVICE_SECRET - 设备密钥 (用于计算签名，切勿硬编码进公开仓库)

认证方式: MQTT + HMAC-SHA1 签名 (一型一密)
依赖: pip install aliyun-iot-device-sdk paho-mqtt
"""

import hmac
import hashlib
import time
import json
from config import (
    ALIYUN_PRODUCT_KEY,
    ALIYUN_DEVICE_NAME,
    ALIYUN_DEVICE_SECRET,
    ALIYUN_REGION,
)


def _build_mqtt_params(product_key: str, device_name: str, device_secret: str) -> dict:
    """
    根据三元组构造 MQTT 连接参数 (ClientID / Username / Password)
    签名规则参考阿里云 IoT 文档:
    https://help.aliyun.com/zh/iot/user-guide/unique-certificate-per-device-verification
    """
    timestamp = str(int(time.time() * 1000))
    client_id = f"{device_name}.{product_key}"
    # Username 格式: <deviceName>&<productKey>
    username = f"{device_name}&{product_key}"

    # 签名原文 (按字典序拼接)
    sign_content = (
        f"clientId{client_id}deviceNamedeviceNameproductKeyproductKey"
        f"timestamp{timestamp}"
    )
    # Password = HMAC-SHA1(sign_content, deviceSecret) -> hex
    password = hmac.new(
        device_secret.encode("utf-8"),
        sign_content.encode("utf-8"),
        hashlib.sha1,
    ).hexdigest()

    return {
        "client_id": client_id,
        "username": username,
        "password": password,
        "timestamp": timestamp,
    }


class AliyunIoTClient:
    """阿里云 IoT MQTT 客户端封装"""

    def __init__(self, on_command=None):
        """
        on_command: 回调函数，处理云端下发的控制指令
                    签名: def callback(method: str, params: dict)
        """
        self._params = _build_mqtt_params(
            ALIYUN_PRODUCT_KEY, ALIYUN_DEVICE_NAME, ALIYUN_DEVICE_SECRET
        )
        self._broker = f"{ALIYUN_PRODUCT_KEY}.iot-as-mqtt.{ALIYUN_REGION}.aliyuncs.com"
        self._port = 1883
        self._client = None
        self._on_command = on_command

        # Topic 定义 (物模型属性上报 / 下行指令)
        self._topic_post = (
            f"/sys/{ALIYUN_PRODUCT_KEY}/{ALIYUN_DEVICE_NAME}/thing/event/property/post"
        )
        self._topic_set = (
            f"/sys/{ALIYUN_PRODUCT_KEY}/{ALIYUN_DEVICE_NAME}/thing/service/property/set"
        )

    def connect(self):
        """建立 MQTT 连接 (依赖 paho-mqtt)"""
        try:
            import paho.mqtt.client as mqtt
        except ImportError:
            print("[AliyunIoT] 缺少依赖: pip install paho-mqtt")
            return False

        self._client = mqtt.Client(client_id=self._params["client_id"])
        self._client.username_pw_set(self._params["username"], self._params["password"])
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

        try:
            self._client.connect(self._broker, self._port, keepalive=60)
            self._client.loop_start()
            print(f"[AliyunIoT] 已连接 {self._broker}")
            return True
        except Exception as e:
            print(f"[AliyunIoT] 连接失败: {e}")
            return False

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            # 订阅云端下行指令 Topic
            client.subscribe(self._topic_set, qos=1)
            print(f"[AliyunIoT] 已订阅下行 Topic: {self._topic_set}")
        else:
            print(f"[AliyunIoT] 连接返回码: {rc}")

    def _on_message(self, client, userdata, msg):
        """处理云端下发的控制指令 (如 APP 远程控制灯光/蜂鸣器)"""
        try:
            payload = json.loads(msg.payload.decode("utf-8"))
            method = payload.get("method", "")
            params = payload.get("params", {})
            if self._on_command:
                self._on_command(method, params)
        except Exception as e:
            print(f"[AliyunIoT] 指令解析失败: {e}")

    def publish_sensor_data(self, sensor_dict: dict):
        """
        上报传感器数据 (物模型属性上报格式)
        sensor_dict 例: {"temp":22.1, "humidity":65, "light":30, "Distances":15, "speed":18, "Warningc":0}
        """
        if self._client is None:
            return
        payload = {
            "id": str(int(time.time() * 1000)),
            "version": "1.0",
            "sys": {"ack": 0},
            "params": {key: {"value": val} for key, val in sensor_dict.items()},
        }
        self._client.publish(self._topic_post, json.dumps(payload), qos=1)

    def publish_risk(self, risk: float, warning: str):
        """上报多模态风险分析结果"""
        self.publish_sensor_data({"risk": risk, "warning": warning})

    def close(self):
        if self._client:
            self._client.loop_stop()
            self._client.disconnect()


# ==================== 命令行测试示例 ====================
if __name__ == "__main__":
    def handle_cmd(method, params):
        print(f"[云端指令] method={method}, params={params}")
        # 此处可对接 serial_comm.send_control_cmd() 控制 ESP32 外设

    client = AliyunIoTClient(on_command=handle_cmd)
    if client.connect():
        # 模拟上报
        client.publish_sensor_data({
            "temp": 22.1, "humidity": 65, "light": 30,
            "Distances": 15, "speed": 18, "Warningc": 0
        })
        time.sleep(3)
        client.close()
