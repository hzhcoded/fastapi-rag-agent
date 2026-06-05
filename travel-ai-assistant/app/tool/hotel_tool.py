import json
from pathlib import Path


def load_hotel_data() -> dict:
    data_path = Path(__file__).parent.parent / "data" / "hotels.json"

    try:
        with data_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return {"hotels": [], "orders": []}
    except json.JSONDecodeError:
        return {"hotels": [], "orders": []}


def search_hotels_by_city(city: str) -> list[dict]:
    data = load_hotel_data()
    hotels = data["hotels"]

    matched_hotels = []
    for hotel in hotels:
        if hotel["city"] == city:
            matched_hotels.append(hotel)

    return matched_hotels


def search_hotel_orders_by_user(user_id: int) -> list[dict]:
    data = load_hotel_data()
    orders = data["orders"]

    matched_orders = []
    for order in orders:
        if order["user_id"] == user_id:
            matched_orders.append(order)

    return matched_orders


def handle_hotel_message(message: str) -> str:
    if "北京" in message:
        city = "北京"
    elif "上海" in message:
        city = "上海"
    else:
        return "我可以帮你查询酒店，请告诉我想入住的城市"

    matched_hotels = search_hotels_by_city(city)

    if not matched_hotels:
        return "没有找到符合条件的酒店"

    reply_lines = [f"为你找到以下{city}酒店："]
    for hotel in matched_hotels:
        reply_lines.append(
            f'{hotel["name"]}：价格 {hotel["price"]} 元，评分 {hotel["rating"]}'
        )

    return "\n".join(reply_lines)