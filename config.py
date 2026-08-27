"""
config.py — 全局配置文件
基于树莓派的多模态感知智能骑行辅助设备
"""

# ========== YOLOv8 轻量化模型配置（树莓派适配）==========
YOLO_MODEL_FILENAME = "yolov8n.pt"
YOLO_CONF = 0.35              # 目标检测置信阈值
YOLO_IMGSZ = 640              # 推理图像尺寸

# ========== 千问多模态模型配置（AI Agent 核心）==========
QWEN_DEFAULT_MODEL = "qwen3-vl-plus"
QWEN_API_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
QWEN_POLL_SEC_DEFAULT = 5     # 每5秒调用一次多模态模型
QWEN_API_KEY = "你的DashScope_API_Key"   # TODO: 替换为真实 Key

# ========== ESP32 串口通信参数 ==========
SERIAL_DEFAULT_PORT = "/dev/ttyUSB0"   # 树莓派串口设备
SERIAL_DEFAULT_BAUD = 115200

# ========== 安全阈值 ==========
SAFETY_BASE_MAX_KMH_DEFAULT = 25.0     # 安全车速上限 km/h
ULTRASONIC_ALERT_CM = 10               # 超声波报警距离阈值
TEMP_ALERT_THRESHOLD = 50              # 高温报警阈值 ℃

# ========== 阿里云 IoT 配置 ==========
ALIYUN_PRODUCT_KEY = "你的ProductKey"
ALIYUN_DEVICE_NAME = "你的DeviceName"
ALIYUN_DEVICE_SECRET = "你的DeviceSecret"
ALIYUN_REGION = "cn-shanghai"

# ========== 天气 API 配置（和风天气）==========
QWEATHER_API_KEY = "你的和风天气API_Key"

# ========== OLED 显示配置（SSD1306, I2C）==========
OLED_I2C_PORT = 1            # /dev/i2c-1
OLED_I2C_ADDRESS = 0x3C      # 常见地址 0x3C / 0x3D
OLED_WIDTH = 128
OLED_HEIGHT = 64
