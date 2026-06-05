from fastapi import FastAPI
from pydantic import BaseModel
import logging

from app.agents.travel_agent import run_agent
from app.tools.flight_tool import search_flights_by_condition
from app.tools.hotel_tool import search_hotels_by_city, search_hotel_orders_by_user

chat_state={
    "messages":[],#保存用户和助手的对话历史
    "dialog_state":"primary",#当前处于哪个助手状态,可以有：primary主助手、flight航班助手、hotel酒店助手
    "pending_action":None,#等待确认的敏感操作
    "requires_confirmation":False,#是否正在等待用户确认
}

app=FastAPI(title="Travel AI Assistant")#标题，所以/docs页面上会显示我的项目名字

logging.basicConfig(level=logging.INFO)
logger=logging.getLogger(__name__)
#也可以写
#logger.info("用户消息：%s",message)

@app.get("/ping")#知道我有一个GET/ping
def ping():
    return {"message": "pong"}

class ChatRequest(BaseModel):
    message: str    #这一段表示/chat接口要一个JSON请求体
                #{“message”:"string"}
    provider:str="deepseek"#前端可以传provider，如果不传，默认deepseek

class ChatResponse(BaseModel):
    reply:str #助手回复
    intent:str="general" #识别意图
    module:str="普通大模型" #调用了哪个模块
    sources:list[str]=[]


class UserResponse(BaseModel):
    user_id:int
    name:str#表示/users/{user_id}会返回{"user_id":1,"name":"测试用户"}

#加酒店搜索响应模型
# class HotelSearchResponse(BaseModel):
#     city:str
#     hotels:list[str]#这个类表示酒店搜索接口返回{"city":北京,"hotels":["示例酒店A"，“实例酒店B”]}


#简单的状态模型
class ChatState(BaseModel):
    message:list[str]#对话历史
    dialog_state:str#当前对话
    #聊天状态长这样:{"message":["你好","我想查酒店"]，dialog_state:"hotel"}

#定义航班返回模型
class Flight(BaseModel):
    flight_id:int
    flight_number:str
    from_city:str
    to_city:str
    date:str
    departure_time:str
    arrival_time:str
    price:int

class FlightsSearchResponse(BaseModel):
    flights:list[Flight]

#添加酒店模型
class Hotel(BaseModel):
    hotel_id:int
    name:str
    city:str
    price:int
    rating:float

class HotelSearchResponse(BaseModel):
    hotels:list[Hotel]

class HotelOrder(BaseModel):
    order_id:int
    user_id:int
    hotel_name:str
    city:str
    check_in:str
    check_out:str

class HotelOrderResponse(BaseModel):
    orders:list[HotelOrder]

@app.post("/chat",response_model=ChatResponse)#知道有一个POST/chat
#主Agent的最小版本
def chat(request: ChatRequest):

    message=request.message
    provider=request.provider

    logger.info("收到用户消息:%s",message)
    add_message("user",message)

    # 1. 如果上一轮正在等待用户确认，就优先处理确认逻辑
    confirmation_reply=handle_confirmation(message)
    if confirmation_reply:
        add_message("assistant",confirmation_reply)
        return ChatResponse(reply=confirmation_reply,
                            intent="confirmation",
                            module="敏感操作确认",
                            sources=[])

    # 2. 检测是否触发敏感操作，比如预订酒店
    action=detect_sensitive_action(message)
    #先将消息保存在pending_action里面->进入等待确认状态->用户下一句话如果是“确认”->在执行
    if action:
        chat_state["pending_action"]=action
        chat_state["requires_confirmation"]=True

        if action["type"]=="book_hotel":
            reply=f"这是一个敏感操作:{action['hotel_name']}。请回复“确认”后执行。"
            add_message("assistant",reply)
            return ChatResponse(reply=reply,
                                intent="confirmation",
                                module="敏感操作确认")

    #作用：优先让大模型判断意图,如果大模型没判断出来，才用以前的关键词兜底:大模型优先，关键词兜底。
    #第三步：进入主 Agent 工作流
    reply,intent,sources=run_agent(message,provider)

    update_dialog_state(intent)
    module=get_module_name(intent)

    add_message("assistant",reply)
    return ChatResponse(
        reply=reply,
        intent=intent,
        module=module,
        sources=sources
    )




#加路径参数接口
@app.get("/user/{user_id}",response_model=UserResponse)
def get_user(user_id:int):
    return UserResponse(
        user_id=user_id,
        name="测试用户"
    )#理解重点：“/users/{user_id}”,表示user_id是从URL路径里拿的

#查询参数接口
@app.get("/search/hotels",response_model=HotelSearchResponse)
def search_hotels(city:str):#访问city=北京，那么后端拿到的也是city=北京
    matched_hotels=search_hotels_by_city(city)
    return HotelSearchResponse(hotels=matched_hotels)


#航班搜索接口
@app.get("/search/flights",response_model=FlightsSearchResponse)
def search_flights(from_city:str,to_city:str,date:str):
    matched_flights=search_flights_by_condition(from_city,to_city,date)
    return FlightsSearchResponse(flights=matched_flights)

#新增用户酒店订单接口
@app.get("/users/{user_id}/hotel-orders",response_model=HotelOrderResponse)
def fetch_user_hotel_orders(user_id:int):
    matched_orders=search_hotel_orders_by_user(user_id)
    return HotelOrderResponse(orders=matched_orders)

#添加/state接口，方便测试
@app.get("/state")
def get_state():
    return chat_state

#写读取hotel数据函数

def handle_confirmation(message:str)->str|None:
    if not chat_state["requires_confirmation"] or not chat_state["pending_action"]:
        return None

    if message=="确认":
        action=chat_state["pending_action"]
        chat_state["pending_action"]=None
        chat_state["requires_confirmation"]=False

        if action["type"]=="book_hotel":
            return f"已为你完成预定：{action['hotel_name']}"

    chat_state["pending_action"]=None
    chat_state["requires_confirmation"]=False
    return "已取消本次操作"
#新增敏感操作判断函数
def detect_sensitive_action(message:str):
    if ("预定" in message or "订" in message)and "酒店" in message:
        return {
            "type":"book_hotel",
            "hotel_name":"北京中心酒店"
        }
    return None




#新增保存消息
def add_message(role:str,content:str):
    chat_state["messages"].append({     #作用：
                            #每次用户发消息，保存一条user消息 add_message("user","我想查航班")
                            #每次助手回复，保存意图assistant消息("assistant"，“为你找到以下航班”)
        "role":role,
        "content":content
    })
#新增设置状态函数:根据用户意图，记录当前进入哪个助手
def update_dialog_state(intent:str):
    if intent=="flight":#用户询问航班：dialog_state=flight
        chat_state["dialog_state"]="flight"
    elif intent=="hotel":#用户询问酒店:dialog_state=hotel
        chat_state["dialog_state"]="hotel"
    elif intent=="rag":
        chat_state["dialog_state"]="rag"
    elif intent=="weather":
        chat_state["dialog_state"]="weather"
    elif intent=="amap":
        chat_state["dialog_state"] = "amap"
    elif intent=="time":
        chat_state["dialog_state"]="time"
    else:
        chat_state["dialog_state"]="primary"

#新增一个模块映射函数
def get_module_name(intent:str)->str:
    if intent=="flight":
        return "航班工具"
    if intent == "time":
        return "时间工具"
    if intent=="hotel":
        return "酒店工具"
    if intent=="rag":
        return "RAG知识库"
    if intent=="weather":
        return "天气工具"
    if intent == "amap":
        return "高德地图工具"
    return "普通大模型"
