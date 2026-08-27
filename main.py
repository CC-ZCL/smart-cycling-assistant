"""
main.py — 系统入口

运行环境: 树莓派4B Python 3.10+
依赖: pip install -r requirements.txt
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from multimod_app.main_window import main as start_gui
from serial_comm import setup_serial_logging


if __name__ == "__main__":
    # 1) 初始化串口（与 ESP32 建立 JSON 通道）
    setup_serial_logging()
    # 2) 启动 PyQt5 交互终端（视频/YOLO/多模态/传感器全部解耦运行）
    start_gui()
