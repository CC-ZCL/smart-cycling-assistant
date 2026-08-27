"""
weather_api.py — 第三方天气 API 调用模块（和风天气示例）
"""
import requests
from config import QWEATHER_API_KEY


def get_weather(city: str, api_key: str = QWEATHER_API_KEY) -> dict:
    """
    获取实时天气
    返回: {"city", "temp", "humidity", "text", "wind"} 或 {"error": ...}
    """
    if not api_key or api_key.startswith("你的"):
        return {"error": "请先在 config.py 配置 QWEATHER_API_KEY"}

    # 1) 城市名称 → 城市 ID
    geo_url = f"https://geoapi.qweather.com/v2/city/lookup?location={city}&key={api_key}"
    try:
        geo_resp = requests.get(geo_url, timeout=5).json()
    except Exception as e:
        return {"error": f"城市查询请求失败: {e}"}

    if geo_resp.get("code") != "200" or not geo_resp.get("location"):
        return {"error": f"城市未找到: {city}"}

    city_id = geo_resp["location"][0]["id"]

    # 2) 获取实时天气
    weather_url = f"https://devapi.qweather.com/v7/weather/now?location={city_id}&key={api_key}"
    try:
        w_resp = requests.get(weather_url, timeout=5).json()
    except Exception as e:
        return {"error": f"天气请求失败: {e}"}

    if w_resp.get("code") != "200":
        return {"error": "天气数据获取失败"}

    now = w_resp["now"]
    return {
        "city": city,
        "temp": float(now["temp"]),
        "humidity": int(now["humidity"]),
        "text": now["text"],
        "wind": now["windDir"] + " " + now["windScale"] + "级",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(get_weather("成都"), ensure_ascii=False, indent=2))
