import requests


CITY_COORDINATES = {
    "北京": (39.9042, 116.4074),
    "上海": (31.2304, 121.4737),
    "广州": (23.1291, 113.2644),
    "深圳": (22.5431, 114.0579),
    "成都": (30.5728, 104.0668),
    "重庆": (29.5630, 106.5516),
    "杭州": (30.2741, 120.1551),
    "南京": (32.0603, 118.7969),
    "苏州": (31.2989, 120.5853),
    "西安": (34.3416, 108.9398),
    "厦门": (24.4798, 118.0894),
    "青岛": (36.0671, 120.3826),
    "长沙": (28.2282, 112.9388),
    "武汉": (30.5928, 114.3055),
    "桂林": (25.2736, 110.2900),
    "三亚": (18.2528, 109.5119),
    "昆明": (25.0389, 102.7183),
    "大理": (25.6065, 100.2676),
    "丽江": (26.8550, 100.2278),
    "拉萨": (29.6520, 91.1721),
    "哈尔滨": (45.8038, 126.5349),
    "沈阳": (41.8057, 123.4315),
    "天津": (39.3434, 117.3616),
    "郑州": (34.7466, 113.6254),
    "洛阳": (34.6197, 112.4540),
    "福州": (26.0745, 119.2965),
    "泉州": (24.8741, 118.6757),
    "南昌": (28.6829, 115.8582),
    "贵阳": (26.6470, 106.6302),
    "呼和浩特": (40.8426, 111.7492),
    "乌鲁木齐": (43.8256, 87.6168),
    "敦煌": (40.1421, 94.6619),
    "张家界": (29.1171, 110.4792),
    "黄山": (29.7147, 118.3376),
}


WEATHER_CODE_MAP = {
    0: "晴朗",
    1: "大部晴朗",
    2: "局部多云",
    3: "阴天",
    45: "有雾",
    48: "雾凇",
    51: "小毛毛雨",
    53: "中等毛毛雨",
    55: "大毛毛雨",
    61: "小雨",
    63: "中雨",
    65: "大雨",
    71: "小雪",
    73: "中雪",
    75: "大雪",
    80: "小阵雨",
    81: "中等阵雨",
    82: "强阵雨",
    95: "雷暴",
}


def extract_city(message: str) -> str | None:
    for city in CITY_COORDINATES:
        if city in message:
            return city
    return None


def get_weather_by_city(city: str) -> dict | None:
    if city not in CITY_COORDINATES:
        return None

    latitude, longitude = CITY_COORDINATES[city]

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,weather_code,wind_speed_10m",
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "timezone": "Asia/Shanghai",
        "forecast_days": 3,
    }

    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()

    data = response.json()

    current = data["current"]
    current_time = current.get("time")
    daily = data["daily"]

    weather_code = current.get("weather_code")
    weather_text = WEATHER_CODE_MAP.get(weather_code, "未知天气")

    return {
        "city": city,
        "current_temperature": current.get("temperature_2m"),
        "weather": weather_text,
        "current_time": current_time,
        "wind_speed": current.get("wind_speed_10m"),
        "daily_max": daily.get("temperature_2m_max", []),
        "daily_min": daily.get("temperature_2m_min", []),
        "precipitation_probability": daily.get("precipitation_probability_max", []),
    }


def handle_weather_message(message: str) -> str:
    city = extract_city(message)

    if not city:
        return "我可以帮你查询热门旅游城市天气，请告诉我城市，比如：北京天气怎么样？"

    try:
        weather = get_weather_by_city(city)

        if not weather:
            return f"暂时不支持查询{city}天气，你可以换一个热门旅游城市试试。"

        reply_lines = [
            f"{city}当前天气：{weather['weather']}，气温 {weather['current_temperature']}℃，风速 {weather['wind_speed']} km/h。",
            f"天气数据时间：{weather['current_time']}",
            "未来三天参考："
        ]

        for index in range(len(weather["daily_max"])):
            max_temp = weather["daily_max"][index]
            min_temp = weather["daily_min"][index]
            rain = weather["precipitation_probability"][index]

            reply_lines.append(
                f"第 {index + 1} 天：{min_temp}℃ - {max_temp}℃，降水概率 {rain}%"
            )

        reply_lines.append("出行建议：请结合降水概率准备雨具，夏季注意防晒，冬季注意保暖。")

        return "\n".join(reply_lines)

    except requests.RequestException:
        return "天气服务暂时不可用，请稍后再试。"