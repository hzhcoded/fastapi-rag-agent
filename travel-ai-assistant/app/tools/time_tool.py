from datetime import datetime
from zoneinfo import ZoneInfo


def handle_time_message(message: str) -> str:
    now = datetime.now(ZoneInfo("Asia/Shanghai"))

    date_text = now.strftime("%Y年%m月%d日")
    time_text = now.strftime("%H:%M:%S")
    weekday_map = {
        0: "星期一",
        1: "星期二",
        2: "星期三",
        3: "星期四",
        4: "星期五",
        5: "星期六",
        6: "星期日",
    }

    weekday = weekday_map[now.weekday()]

    return f"现在是北京时间 {date_text} {weekday} {time_text}。"