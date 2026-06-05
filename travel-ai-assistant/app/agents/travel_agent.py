from typing import TypedDict
from app.tools.time_tool import handle_time_message
from langgraph.graph import END, StateGraph
from app.tools.weather_tool import handle_weather_message
from app.services.llm import call_llm, classify_intent_with_llm
from app.services.rag import rag_answer_with_sources
from app.tools.flight_tool import handle_flights_message
from app.tools.hotel_tool import handle_hotel_message
from app.tools.amap_tool import handle_amap_message



class TravelAgentState(TypedDict):
    message: str
    provider: str
    intent: str
    reply: str
    sources:list[str]


def route_message(message: str) -> str:
    if "几点" in message or "现在时间" in message or "当前时间" in message or "今天几号" in message or "今天日期" in message:
        return "time"
    if (
        "附近" in message
        or "怎么走" in message
        or "路线" in message
        or "景点" in message
        or "餐厅" in message
        or "美食" in message
        or "高德" in message
    ):
        return "amap"
    if "天气" in message or "气温" in message or "下雨" in message or "降雨" in message or "冷不冷" in message or "热不热" in message:
        return "weather"
    if (
        "退改签" in message
        or "规则" in message
        or "政策" in message
        or "行李" in message
        or "证件" in message
        or "入住" in message
        or "怎么玩" in message
        or "攻略" in message
        or "路线" in message
        or "景点" in message
        or "行程" in message
        or "几天" in message
    ):
        return "rag"

    if "航班" in message or "机票" in message:
        return "flight"

    if "酒店" in message or "住宿" in message:
        return "hotel"

    return "general"


def intent_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    provider = state["provider"]

    rule_intent = route_message(message)
    if rule_intent in ["amap", "time", "weather"]:
        state["intent"] = rule_intent
        return state

    intent = classify_intent_with_llm(message, provider)

    if intent == "general":
        intent = rule_intent

    state["intent"] = intent
    return state


def flight_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    state["reply"] = handle_flights_message(message)
    return state


def hotel_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    state["reply"] = handle_hotel_message(message)
    return state

def weather_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    state["reply"] = handle_weather_message(message)
    state["intent"]="weather"
    state["sources"]=[]
    return state

def time_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    state["reply"]=handle_time_message(message)
    state["intent"]="time"
    state["sources"]=[]

    return state

def amap_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    state["reply"] = handle_amap_message(message)
    state["intent"] = "amap"
    state["sources"] = ["高德地图 Web服务 API"]
    return state

def rag_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    provider = state["provider"]
    result= rag_answer_with_sources(message, provider)
    state["reply"]=result["answer"]
    state["sources"]=result["sources"]

    return state


def general_node(state: TravelAgentState) -> TravelAgentState:
    message = state["message"]
    provider = state["provider"]

    state["reply"] = call_llm(message, provider)
    state["intent"] = "general"
    return state


def route_by_intent(state: TravelAgentState) -> str:
    intent = state["intent"]

    if intent == "amap":
        return "amap"

    if intent == "flight":
        return "flight"

    if intent == "hotel":
        return "hotel"

    if intent == "time":
        return "time"

    if intent == "rag":
        return "rag"

    if intent == "weather":
        return "weather"

    return "general"


def build_travel_graph():
    graph = StateGraph(TravelAgentState)
    graph.add_node("amap", amap_node)
    graph.add_node("intent_node", intent_node)
    graph.add_node("flight", flight_node)
    graph.add_node("hotel", hotel_node)
    graph.add_node("time", time_node)
    graph.add_node("rag", rag_node)
    graph.add_node("general", general_node)
    graph.add_node("weather", weather_node)
    graph.set_entry_point("intent_node")

    graph.add_conditional_edges(
        "intent_node",
        route_by_intent,
        {
            "flight": "flight",
            "hotel": "hotel",
            "time": "time",
            "amap": "amap",
            "rag": "rag",
            "weather": "weather",
            "general": "general",
        }
    )
    graph.add_edge("amap", END)
    graph.add_edge("time", END)
    graph.add_edge("flight", END)
    graph.add_edge("hotel", END)
    graph.add_edge("rag", END)
    graph.add_edge("general", END)
    graph.add_edge("weather", END)
    return graph.compile()


travel_graph = build_travel_graph()


def run_agent(message: str, provider: str) -> tuple[str, str, list[str]]:
    initial_state: TravelAgentState = {
        "message": message,
        "provider": provider,
        "intent": "general",
        "reply": "",
        "sources":[]
    }

    final_state = travel_graph.invoke(initial_state)
    sources = final_state["sources"]
    reply = final_state["reply"]
    intent = final_state["intent"]

    return reply, intent,sources
