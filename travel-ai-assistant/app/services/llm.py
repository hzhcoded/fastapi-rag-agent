import os
from dotenv import load_dotenv
from openai import OpenAI
import json
#from ui.streamlit_app import response

load_dotenv()#读取.env

#OpenAI():创建大模型客户端
# client=OpenAI(
#     api_key=os.getenv("DEEPSEEK_API_KEY"),
#     base_url=os.getenv("DEEPSEEK_BASE_URL","https://api.deepseek.com"),
# )


def get_client(provider:str)->tuple[OpenAI,str]:
    if provider=="deepseek":
        client=OpenAI(
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        )
        model=os.getenv("DEEPSEEK_MODEL","deepseek-v4-pro")
        return client,model

    if provider=="openai":
        client=OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL", "https://www.codexapis.com/v1")
        )
        model=os.getenv("OPENAI_MODEL","gpt-5.5")
        return client,model

    if provider=="qwen":
        client=OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url=os.getenv("DASHSCOPE_BASE_URL",
            "https://dashscope.aliyuncs.com/compatible-mode/v1"),
        )
        model=os.getenv("DASHSCOPE_MODEL","qwen-plus-2025-07-28")
        return client,model

    client = OpenAI(
        api_key=os.getenv("DEEPSEEK_API_KEY"),
        base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
    )
    model = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-pro")
    return client, model

def call_llm(message:str,provider:str="deepseek")->str:#调用大模型并返回文本

    try:#调用失败时返回错误提示，不让后端崩掉
        client,model=get_client(provider)
        response=client.chat.completions.create(
        model=model,
        messages=[
            {
            "role":"system",
            "content":"你是一个智能旅游助手，擅长回答旅游规划、航班、酒店和行程建议相关问题。"
        },
            {
                "role":"user",
                "content":message
            }
        ],
            temperature=0.5
        )
        return response.choices[0].message.content

    except Exception as error:
        return f"调用大模型失败：{error}"

def classify_intent_with_llm(message:str,provider:str="deepseek")->str:
    try:
        client,model=get_client(provider)

        #作用:真正调用大模型。
        response=client.chat.completions.create(
            model=model,
            messages=[{
                "role":"system",#告诉大模型它现在的任务意图
                "content":(
                    "你是一个意图识别器。"
                    "请判断用户输入属于以下哪一类："
                    "flight 表示查询具体航班、机票班次、出发城市、到达城市、日期；"
                    "hotel 表示查询具体酒店、住宿推荐、城市酒店列表；"
                    "rag 表示旅游攻略、目的地玩法、政策规则、航班退改签、行李规定、酒店入住证件、住宿登记等知识问答；"
                    "amap 表示地图地点查询、景点搜索、附近酒店餐饮、从某地到某地怎么走、路线规划；"
                    "general 表示普通聊天。"
                    "你必须只返回 JSON，不要返回其他文字。"
                    "格式：{\"intent\":\"flight\"}"
                )
            },
                {
                "role":"user",#用户真实输入的问题
                "content":message}
            ],
            temperature=0.7,#表示尽量稳定，可以一定程度上自由发挥
            max_tokens=50#表示只需要返回很短的结果
        )
        #读取大模型返回的内容，并吧JSON字符串转换成python字典
        content=response.choices[0].message.content
        data=json.loads(content)
        intent=data.get("intent","general")

        if intent in ["flight", "hotel", "rag", "weather", "time", "amap", "general"]:
            return intent

        return "general"
    except Exception :
        return "general"

#作用
#
#