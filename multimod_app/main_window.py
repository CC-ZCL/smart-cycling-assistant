"""
multimod_app/main_window.py — PyQt5 本地交互终端

功能分区:
    - 视频识别显示（YOLOv8 目标框）
    - 传感器数据实时展示
    - 天气信息展示
    - 多模态风险分析结果
"""
import sys
import json
from pathlib import Path

import cv2
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QLabel, QVBoxLayout, QHBoxLayout,
    QWidget, QGroupBox, QTextEdit, QPushButton, QLineEdit,
)
from PyQt5.QtCore import QTimer, QThread, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from yolov8_detector import YOLOv8Detector
from serial_comm import SerialComm
from weather_api import get_weather


class VideoThread(QThread):
    """独立视频采集 + 检测线程，避免阻塞 UI"""
    frame_signal = pyqtSignal(object)   # 原始帧
    result_signal = pyqtSignal(object)  # 检测结果列表

    def __init__(self, detector: YOLOv8Detector, source=0):
        super().__init__()
        self.detector = detector
        self.source = source
        self.running = True

    def run(self):
        cap = cv2.VideoCapture(self.source)
        while self.running:
            ret, frame = cap.read()
            if not ret:
                continue
            out, dets = self.detector.detect(frame)
            self.frame_signal.emit(out)
            self.result_signal.emit(dets)
        cap.release()

    def stop(self):
        self.running = False
        self.wait()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("智能骑行辅助终端 v1.0")
        self.resize(1200, 720)

        # 核心组件
        self.detector = YOLOv8Detector()
        self.serial = SerialComm()
        self.serial.connect()

        # UI 构建
        self._build_ui()

        # 定时器：刷新传感器/天气
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_sensor)
        self.timer.start(500)

        # 视频线程
        self.video_thread = VideoThread(self.detector)
        self.video_thread.frame_signal.connect(self._update_video)
        self.video_thread.result_signal.connect(self._update_detections)
        self.video_thread.start()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        # ---- 左侧：视频 ----
        left = QVBoxLayout()
        self.video_label = QLabel("视频流加载中...")
        self.video_label.setFixedSize(640, 480)
        self.video_label.setStyleSheet("background-color: black; color: white;")
        left.addWidget(self.video_label)

        # 多模态风险显示
        self.risk_label = QLabel("风险系数: --")
        self.risk_label.setStyleSheet("font-size: 18px; color: red;")
        left.addWidget(self.risk_label)
        layout.addLayout(left)

        # ---- 右侧：数据面板 ----
        right = QVBoxLayout()

        # 传感器分组
        sensor_box = QGroupBox("传感器数据")
        sb = QVBoxLayout(sensor_box)
        self.sensor_text = QTextEdit()
        self.sensor_text.setReadOnly(True)
        self.sensor_text.setFixedHeight(160)
        sb.addWidget(self.sensor_text)
        right.addWidget(sensor_box)

        # 天气分组
        weather_box = QGroupBox("天气信息")
        wb = QVBoxLayout(weather_box)
        h = QHBoxLayout()
        self.city_input = QLineEdit("成都")
        self.weather_btn = QPushButton("查询")
        self.weather_btn.clicked.connect(self._query_weather)
        h.addWidget(self.city_input)
        h.addWidget(self.weather_btn)
        self.weather_text = QTextEdit()
        self.weather_text.setReadOnly(True)
        self.weather_text.setFixedHeight(100)
        wb.addLayout(h)
        wb.addWidget(self.weather_text)
        right.addWidget(weather_box)

        # 目标检测分组
        detect_box = QGroupBox("目标检测")
        db = QVBoxLayout(detect_box)
        self.detect_text = QTextEdit()
        self.detect_text.setReadOnly(True)
        db.addWidget(self.detect_text)
        right.addWidget(detect_box)

        layout.addLayout(right)

    def _update_video(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        img = QImage(rgb.data, w, h, ch * w, QImage.Format_RGB888)
        self.video_label.setPixmap(QPixmap.fromImage(img).scaled(
            self.video_label.size()))

    def _update_detections(self, detections):
        self.detect_text.setText(json.dumps(detections, ensure_ascii=False, indent=2))

    def _refresh_sensor(self):
        data = self.serial.read_sensor_data()
        if data:
            self.sensor_text.setText(json.dumps(data, ensure_ascii=False, indent=2))
            # 简易风险判断（实际项目中由多模态 Agent 完成）
            if data.get("dist", 999) < 10:
                self.risk_label.setText("风险系数: 0.9 (障碍物过近!)")
            else:
                self.risk_label.setText(f"风险系数: 0.1  车速:{data.get('speed')}km/h")

    def _query_weather(self):
        city = self.city_input.text().strip() or "成都"
        w = get_weather(city)
        self.weather_text.setText(json.dumps(w, ensure_ascii=False, indent=2))

    def closeEvent(self, event):
        self.video_thread.stop()
        self.serial.close()
        event.accept()


def main():
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
