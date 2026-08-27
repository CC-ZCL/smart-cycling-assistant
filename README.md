# 🚴 基于树莓派的多模态感知智能骑行辅助设备

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](./LICENSE)
[![Platform: Raspberry Pi 4B](https://img.shields.io/badge/Platform-Raspberry%20Pi%204B-green.svg)](https://www.raspberrypi.org/)
[![ESP32](https://img.shields.io/badge/MCU-ESP32--S3-orange.svg)](https://www.espressif.com/)

> 本科毕业设计 · 树莓派 4B + ESP32-S3 双主控架构
> 融合 **YOLOv8 目标检测** + **千问多模态大模型 (AI Agent)** + **多传感器采集**
> 实现障碍物预警、自动灯光控制、本地显示与阿里云远程监控

---

## ✨ 功能特性

| 模块 | 说明 |
|------|------|
| 🎯 **目标检测** | YOLOv8n 识别行人 / 自行车 / 汽车 / 摩托车，>15 FPS |
| 🤖 **多模态 AI Agent** | 千问 `qwen3-vl-plus` 融合视觉 + 传感数据，输出 0~1 风险系数 |
| 🌡️ **多传感器** | 温湿度(DHT11)、光照(光敏电阻)、超声波(HC-SR04)、红外测速(FC-51) |
| 💡 **自动灯光** | 光照不足时 MOS 管自动点亮 LED 大灯 |
| 🚨 **声光预警** | 障碍物 <10cm 或超速时蜂鸣器 + 红灯报警 |
| 🖥️ **本地终端** | PyQt5 实时显示视频、传感器、天气、风险 |
| ☁️ **远程监控** | MQTT → 阿里云 IoT → 手机 APP 实时查看与控制 |

---

## 🏗️ 系统架构

```
                      ┌──────────────────────┐
                      │    手机 APP (远程)    │
                      └─────────▲────────────┘
                                │ MQTT
                      ┌─────────┴────────────┐
                      │   阿里云 IoT 平台     │
                      └─────────▲────────────┘
                                │ MQTT / WiFi
    ┌───────────────────────────┴───────────────────────────┐
    │                    树莓派 4B (主控)                    │
    │  ┌──────────┐  ┌──────────────┐  ┌────────────────┐  │
    │  │ CSI摄像头 │→│ YOLOv8 检测  │→│ PyQt5 本地终端  │  │
    │  └──────────┘  └──────┬───────┘  └────────────────┘  │
    │                        │                              │
    │  ┌──────────────┐      ▼      ┌──────────────────┐   │
    │  │ 千问多模态   │←视觉+传感→│ 串口 JSON 通道   │   │
    │  │ AI Agent     │            └────────┬─────────┘   │
    │  └──────────────┘                     │ USB UART      │
    └───────────────────────────────────────┼──────────────┘
                                            │
                              ┌─────────────┴─────────────┐
                              │    ESP32-S3 (辅控)         │
                              │  DHT11 / 光敏 / HC-SR04    │
                              │  FC-51 / 蜂鸣器 / MOS管LED │
                              └───────────────────────────┘
```

---

## 📦 硬件清单

| 模块 | 型号 | 说明 |
|------|------|------|
| 主控 | 树莓派 4B (4GB) | 边缘计算 + 算法部署 |
| 辅控 | ESP32-S3 | 传感器采集 + WiFi 上传 |
| 摄像头 | CSI 摄像头 | 道路视频采集 |
| 超声波 | HC-SR04 | 2~400cm 测距 |
| 红外测速 | FC-51 | 车轮转速 → 车速 |
| 光照 | 光敏电阻 | 0~100 归一化 |
| 温湿度 | DHT11 | 单总线 |
| 显示 | OLED 0.96" | 本地数据 |
| 执行 | 有源蜂鸣器 + MOS管 | 声光预警 + LED |

---

## 🚀 快速开始

### 1. 树莓派端（Python）

```bash
# 克隆仓库
git clone https://github.com/你的用户名/smart-cycling-assistant.git
cd smart-cycling-assistant

# 创建虚拟环境
python3 -m venv .venv && source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 下载 YOLOv8n 权重（首次运行自动下载，或手动放置 yolov8n.pt）
```

### 2. 配置 `config.py`

将以下占位符替换为你的真实凭证：

```python
QWEN_API_KEY        = "sk-xxx..."          # 阿里云百炼平台申请
QWEATHER_API_KEY    = "xxx"                # 和风天气
ALIYUN_PRODUCT_KEY  = "xxx"
ALIYUN_DEVICE_NAME  = "xxx"
ALIYUN_DEVICE_SECRET= "xxx"
```

### 3. ESP32 端（Arduino）

1. 用 Arduino IDE 打开 `esp32/esp32_main.ino`
2. 安装依赖库：`DHT sensor`、`PubSubClient`、`ArduinoJson`
3. 修改 WiFi 与阿里云三元组
4. 烧录到 ESP32-S3

### 4. 运行

```bash
python main.py
```

---

## 📁 项目结构

```
smart-cycling-assistant/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── config.py                  # 全局配置（API Key、阈值、串口）
├── main.py                    # 系统入口
├── yolov8_detector.py         # YOLOv8 目标检测
├── multimodal_agent.py        # 千问多模态 AI Agent ◀── 核心
├── serial_comm.py             # 树莓派 ↔ ESP32 串口通信
├── weather_api.py             # 天气接口（和风天气）
├── multimod_app/
│   └── main_window.py         # PyQt5 本地交互终端
└── esp32/
    └── esp32_main.ino         # ESP32 主固件
```

---

## 🤖 AI Agent 调用示例

```python
from multimodal_agent import MultimodalAgent

agent = MultimodalAgent(api_key="sk-xxx")
sensor = {"temp": 22.1, "humidity": 65, "light": 30, "distance": 15, "speed": 18}

with open("frame.jpg", "rb") as f:
    result = agent.fuse(f.read(), sensor)

print(result)
# {'risk': 0.3, 'status': '正常骑行', 'helmet': '已佩戴', 'warning': ''}
```

---

## 📄 License

MIT License — 仅供学习与研究使用

## 🙏 致谢

基于《基于树莓派的多模态感知智能骑行辅助设备的设计与实现》毕业设计整理
