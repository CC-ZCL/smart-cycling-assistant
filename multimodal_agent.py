"""
multimodal_agent.py — 千问多模态大模型调用（AI Agent 核心）

将摄像头视觉数据 + 传感器数据融合，输出骑行风险分析。
模型: qwen3-vl-plus (阿里云 DashScope)
"""
import base64
import json
import requests
from config import QWEN_DEFAULT_MODEL, QWEN_API_URL, QWEN_API_KEY


def analyze_rider_jpeg(jpeg_bytes: bytes, sensor_json: dict,
                       api_key: str = QWEN_API_KEY) -> dict:
    """
    调用 qwen3-vl-plus 多模态大模型分析骑行画面

    入参:
        jpeg_bytes   - 摄像头帧 JPEG 二进制
        sensor_json  - ESP32 传感器数据字典
                       {"temp":22.1, "humidity":65, "light":30,
                        "distance":15, "speed":18}
        api_key      - DashScope API Key

    返回:
        {"risk": 0~1, "status": str, "helmet": str, "warning": str}
    """
    # 图像转 base64
    b64 = base64.standard_b64encode(jpeg_bytes).decode("ascii")
    data_url = f"data:image/jpeg;base64,{b64}"

    # 构造骑行安全专属提示词
    sensor_text = json.dumps(sensor_json, ensure_ascii=False)
    prompt = f"""
你是一个智能骑行安全分析 AI Agent。
当前传感器数据: {sensor_text}
请分析骑行画面，输出仅一行 JSON，包含以下字段:
- risk: 0~1 之间的风险系数
- status: 骑行状态描述
- helmet: 头盔佩戴状态（已佩戴/未佩戴/不确定）
- warning: 预警提示文本
不要输出任何其他内容，只输出 JSON。
"""

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": QWEN_DEFAULT_MODEL,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "url": data_url},
                {"type": "text", "text": prompt},
            ],
        }],
    }

    try:
        resp = requests.post(QWEN_API_URL, headers=headers, json=body, timeout=45)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        # 容错清理（去除可能的 markdown 标记）
        content = content.strip().replace("```json", "").replace("```", "").strip()
        return json.loads(content)
    except Exception as e:
        return {
            "risk": 0.0,
            "status": "分析失败",
            "helmet": "未知",
            "warning": str(e),
        }


class MultimodalAgent:
    """多模态融合决策器：周期性调用千问模型，结合传感器阈值输出控制建议"""

    def __init__(self, api_key: str = QWEN_API_KEY, poll_sec: int = QWEN_POLL_SEC_DEFAULT):
        self.api_key = api_key
        self.poll_sec = poll_sec

    def fuse(self, jpeg_bytes: bytes, sensor: dict) -> dict:
        """融合视觉+传感数据，返回标准化风险判定"""
        result = analyze_rider_jpeg(jpeg_bytes, sensor, self.api_key)
        # 结合超声波距离做二次兜底判断
        if sensor.get("distance", 999) < 10:
            result["risk"] = max(result.get("risk", 0), 0.9)
            result["warning"] = "前方障碍物过近！" + result.get("warning", "")
        if sensor.get("speed", 0) > 25:
            result["risk"] = max(result.get("risk", 0), 0.7)
            result["warning"] = "车速过快！" + result.get("warning", "")
        return result


if __name__ == "__main__":
    # 快速测试（需要真实 API Key 和一张图片）
    with open("test_frame.jpg", "rb") as f:
        jpg = f.read()
    sample_sensor = {"temp": 22.1, "humidity": 65, "light": 30, "distance": 15, "speed": 18}
    agent = MultimodalAgent()
    print(json.dumps(agent.fuse(jpg, sample_sensor), ensure_ascii=False, indent=2))
