import os
import requests
from dotenv import load_dotenv


load_dotenv()


AMAP_BASE_URL = "https://restapi.amap.com/v3"

CITY_NAMES = [
    "北京", "上海", "广州", "深圳", "成都", "重庆", "杭州", "南京", "苏州",
    "西安", "厦门", "青岛", "长沙", "武汉", "桂林", "三亚", "昆明",
    "大理", "丽江", "拉萨", "哈尔滨", "天津", "郑州", "洛阳", "福州",
    "泉州", "南昌", "贵阳", "乌鲁木齐", "敦煌", "张家界", "黄山"
]


def get_amap_key() -> str | None:
    key = os.getenv("AMAP_KEY")
    if not key:
        return None
    return key.strip()


def get_amap_error(data: dict) -> str | None:
    if data.get("status") == "1":
        return None

    info = data.get("info", "未知错误")
    return f"高德地图接口调用失败：{info}"


def extract_city(message: str) -> str:
    for city in CITY_NAMES:
        if city in message:
            return city
    return ""


def request_amap(path: str, params: dict) -> dict:
    key = get_amap_key()

    if not key:
        return {"status": "0", "info": "缺少 AMAP_KEY，请先在 .env 中配置高德 Key"}

    params["key"] = key
    params["output"] = "JSON"

    response = requests.get(
        f"{AMAP_BASE_URL}{path}",
        params=params,
        timeout=10
    )
    response.raise_for_status()
    return response.json()


def search_poi(keyword: str, city: str = "", limit: int = 5) -> list[dict]:
    data = request_amap(
        "/place/text",
        {
            "keywords": keyword,
            "city": city,
            "citylimit": "true" if city else "false",
            "offset": limit,
            "page": 1,
            "extensions": "base",
        }
    )

    if get_amap_error(data):
        return []

    return data.get("pois", [])


def geocode(address: str, city: str = "") -> str | None:
    data = request_amap(
        "/geocode/geo",
        {
            "address": address,
            "city": city,
        }
    )

    if get_amap_error(data):
        return None

    geocodes = data.get("geocodes", [])
    if not geocodes:
        return None

    return geocodes[0].get("location")


def search_around(location: str, keyword: str, radius: int = 3000, limit: int = 5) -> list[dict]:
    data = request_amap(
        "/place/around",
        {
            "location": location,
            "keywords": keyword,
            "radius": radius,
            "offset": limit,
            "page": 1,
            "extensions": "base",
        }
    )

    if get_amap_error(data):
        return []

    return data.get("pois", [])


def format_pois(pois: list[dict], title: str) -> str:
    if not pois:
        return f"暂时没有查询到{title}相关地点。"

    lines = [f"为你找到以下{title}："]

    for index, poi in enumerate(pois, start=1):
        name = poi.get("name", "未知地点")
        address = poi.get("address", "暂无地址")
        distance = poi.get("distance")

        if isinstance(address, list):
            address = "暂无地址"

        if distance:
            lines.append(f"{index}. {name}，地址：{address}，距离约 {distance} 米")
        else:
            lines.append(f"{index}. {name}，地址：{address}")

    return "\n".join(lines)


def handle_around_message(message: str) -> str:
    city = extract_city(message)

    place_name = message.split("附近")[0]
    place_name = place_name.replace("我想找", "").replace("帮我查", "").replace("查一下", "").strip()

    if not place_name:
        return "请告诉我想查询哪个地点附近，比如：故宫附近有什么酒店？"

    if "酒店" in message or "住宿" in message:
        keyword = "酒店"
    elif "餐厅" in message or "美食" in message or "吃" in message:
        keyword = "餐饮"
    elif "景点" in message or "玩" in message:
        keyword = "景点"
    else:
        keyword = "酒店"

    location = geocode(place_name, city)

    if not location:
        pois = search_poi(place_name, city, limit=1)
        if not pois:
            return f"没有找到地点：{place_name}。你可以换一个更明确的地点名称。"
        location = pois[0].get("location")

    pois = search_around(location, keyword)
    return format_pois(pois, f"{place_name}附近的{keyword}")


def handle_route_message(message: str) -> str:
    city = extract_city(message)

    if "从" not in message or "到" not in message:
        return "请按这个格式问我：从北京南站到故宫怎么走？"

    start_part = message.split("从", 1)[1]
    origin_name = start_part.split("到", 1)[0].strip()
    destination_name = start_part.split("到", 1)[1]
    destination_name = destination_name.replace("怎么走", "").replace("路线", "").replace("？", "").replace("?", "").strip()

    origin = geocode(origin_name, city)
    destination = geocode(destination_name, city)

    if not origin or not destination:
        return "没有识别到起点或终点，请换成更明确的地点名称。"

    data = request_amap(
        "/direction/walking",
        {
            "origin": origin,
            "destination": destination,
        }
    )

    if data.get("status") != "1":
        return f"路线规划失败：{data.get('info', '未知错误')}"

    paths = data.get("route", {}).get("paths", [])
    if not paths:
        return "暂时没有查询到合适路线。"

    path = paths[0]
    distance = path.get("distance", "未知")
    duration = path.get("duration", "未知")

    minutes = round(int(duration) / 60) if str(duration).isdigit() else duration

    return (
        f"从{origin_name}到{destination_name}的步行路线参考：\n"
        f"距离约 {distance} 米，预计用时约 {minutes} 分钟。\n"
        f"路线数据来自高德地图，实际出行请结合实时交通情况。"
    )


def handle_poi_message(message: str) -> str:
    city = extract_city(message)

    if "酒店" in message or "住宿" in message:
        keyword = "酒店"
    elif "餐厅" in message or "美食" in message or "吃" in message:
        keyword = "餐饮"
    elif "景点" in message or "玩" in message:
        keyword = "景点"
    else:
        keyword = message

    pois = search_poi(keyword, city)
    city_text = city if city else "相关城市"
    return format_pois(pois, f"{city_text}{keyword}")


def handle_amap_message(message: str) -> str:
    try:
        if "附近" in message:
            return handle_around_message(message)

        if "怎么走" in message or "路线" in message or ("从" in message and "到" in message):
            return handle_route_message(message)

        return handle_poi_message(message)

    except requests.RequestException:
        return "高德地图服务暂时不可用，请稍后再试。"
