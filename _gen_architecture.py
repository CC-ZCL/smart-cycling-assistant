"""
生成系统架构图 architecture.png
分层: 感知层 → 边缘计算层(树莓派) → 应用交互层
运行: python _gen_architecture.py  (仅在重新生成图片时需要)
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["WenQuanYi Micro Hei"]
plt.rcParams["axes.unicode_minus"] = False

fig, ax = plt.subplots(figsize=(13, 9))
ax.set_xlim(0, 13)
ax.set_ylim(0, 9)
ax.axis("off")

def box(x, y, w, h, text, color, fs=10):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05,rounding_size=0.12",
                       linewidth=1.5, edgecolor="#333", facecolor=color)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, wrap=True)

def arrow(x1, y1, x2, y2, text="", color="#c0392b"):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=18,
                        linewidth=1.6, color=color)
    ax.add_patch(a)
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.15, text,
                ha="center", va="bottom", fontsize=8, color=color)

# ---- 应用交互层 (顶层) ----
ax.text(0.3, 8.5, "应用交互层", fontsize=13, fontweight="bold", color="#1a5276")
box(0.6, 6.8, 3.0, 1.3, "PyQt5\n本地交互终端", "#aed6f1", 10)
box(4.6, 6.8, 3.0, 1.3, "OLED 显示屏\n(传感器数据显示)", "#aed6f1", 9)
box(8.6, 6.8, 3.6, 1.3, "手机 APP\n(阿里云 IoT 远程监控)", "#aed6f1", 9)

# ---- 边缘计算层 (树莓派4B) ----
box(2.0, 4.2, 9.0, 2.0, "", "#fdebd0", 10)
ax.text(2.3, 5.85, "边缘计算层 · 树莓派 4B (主控)", fontsize=12,
        fontweight="bold", color="#b9770e")
box(2.3, 4.5, 2.1, 0.85, "YOLOv8\n目标检测", "#f5b041", 8.5)
box(4.9, 4.5, 2.4, 0.85, "千问多模态\nAI Agent", "#f5b041", 8.5)
box(7.8, 4.5, 1.9, 0.85, "天气 API\n接口", "#f5b041", 8.5)
box(10.0, 4.5, 0.85, 0.85, "MQTT\n上传", "#f5b041", 7.5)

# ---- 辅助控制层 (ESP32-S3) ----
box(2.0, 2.4, 9.0, 1.35, "", "#d5f5e3", 10)
ax.text(2.3, 3.5, "辅助控制层 · ESP32-S3 (辅控)", fontsize=12,
        fontweight="bold", color="#1e8449")
box(2.3, 2.6, 2.0, 0.55, "传感器采集 + 滤波", "#58d68d", 8)
box(4.7, 2.6, 2.0, 0.55, "MOS管 / 蜂鸣器\n外设驱动", "#58d68d", 8)
box(7.1, 2.6, 2.0, 0.55, "WiFi 数据上传", "#58d68d", 8)
box(9.5, 2.6, 1.3, 0.55, "串口 UART", "#58d68d", 8)

# ---- 感知层 (底层) ----
ax.text(0.3, 1.95, "感知层", fontsize=13, fontweight="bold", color="#7d3c98")
sensors = ["摄像头\n(CSI)", "超声波\nHC-SR04", "红外\nFC-51", "光照\n光敏电阻", "温湿度\nDHT11"]
xs = [0.6, 2.9, 5.2, 7.5, 9.8]
for s, x in zip(sensors, xs):
    box(x, 0.5, 2.0, 1.15, s, "#d7bde2", 8.5)

# ---- 关键数据流箭头 ----
arrow(3.6, 6.8, 4.0, 6.2, "视频流 / 检测结果")      # 本地终端 -> 树莓派
arrow(10.4, 6.8, 10.4, 5.15, "MQTT 双向")          # APP <-> 云
arrow(10.4, 5.15, 10.4, 3.75, "WiFi")              # 云 <-> ESP32
arrow(4.0, 4.2, 4.0, 3.75, "USB 串口")             # 树莓派 <-> ESP32
arrow(4.0, 2.4, 4.0, 1.65, "I/O 采集")             # ESP32 -> 传感器

# ---- 云端标注 ----
box(11.4, 6.8, 1.3, 1.3, "阿里云\nIoT 平台", "#f1948a", 8)
arrow(10.4, 7.45, 11.4, 7.45, "", color="#7f8c8d")

plt.tight_layout()
plt.savefig("/data/workspace/smart-cycling-assistant/architecture.png", dpi=150, bbox_inches="tight")
print("架构图已生成: architecture.png")
