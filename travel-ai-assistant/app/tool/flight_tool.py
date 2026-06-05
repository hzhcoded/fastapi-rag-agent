import json
from pathlib import Path


def load_flights() -> list[dict]:
    data_path = Path(__file__).parent.parent / "data" / "flights.json"

    try:
        with data_path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        return []


def search_flights_by_condition(from_city: str, to_city: str, date: str) -> list[dict]:
    flights = load_flights()

    matched_flights = []
    for flight in flights:
        if (
            flight["from_city"] == from_city
            and flight["to_city"] == to_city
            and flight["date"] == date
        ):
            matched_flights.append(flight)

    return matched_flights


def handle_flights_message(message: str) -> str:
    if "上海到北京" in message or "从上海到北京" in message:
        from_city = "上海"
        to_city = "北京"
        date = "2026-05-22"
    elif "北京到上海" in message or "从北京到上海" in message:
        from_city = "北京"
        to_city = "上海"
        date = "2026-05-22"
    elif "广州" in message and "成都" in message:
        from_city = "广州"
        to_city = "成都"
        date = "2026-05-23"
    else:
        return "我可以帮你查询航班，请告诉我出发城市、到达城市和日期"

    matched_flights = search_flights_by_condition(from_city, to_city, date)

    if not matched_flights:
        return "没有找到符合条件的航班"

    reply_lines = ["为你找到以下航班："]
    for flight in matched_flights:
        reply_lines.append(
            f'{flight["flight_number"]}：{flight["from_city"]}到{flight["to_city"]}，'
            f'{flight["departure_time"]} 出发，{flight["arrival_time"]} 到达，'
            f'价格 {flight["price"]} 元'
        )

    return "\n".join(reply_lines)