import os
import requests
import streamlit as st

# 本地运行时默认访问 127.0.0.1；Docker 运行时通过环境变量改成 http://backend:8010/chat。
API_URL = os.getenv("API_URL", "http://127.0.0.1:8010/chat")

st.set_page_config(page_title="Travel AI Assistant")

st.title("智能旅游 Agent 助手")
st.caption("基于 FastAPI + LangGraph + Chroma RAG + LLM 的旅游智能助手演示")
st.info(
    "输入旅游需求后，系统会通过 LangGraph 判断意图，并自动路由到航班工具、酒店工具、RAG 知识库或普通大模型。"
)

st.sidebar.title("智能旅游 Agent")

st.sidebar.markdown("### 系统能力")
st.sidebar.write("航班查询工具")
st.sidebar.write("酒店查询工具")
st.sidebar.write("RAG 知识库问答")
st.sidebar.write("敏感操作确认")
st.sidebar.write("LangGraph 工作流")

st.sidebar.markdown("### 测试示例")
st.sidebar.write("北京有哪些景点")
st.sidebar.write("故宫附近有什么酒店")
st.sidebar.write("西湖附近有什么美食")
st.sidebar.write("从北京南站到故宫怎么走")
st.sidebar.write("现在几点")
st.sidebar.write("今天几号")
st.sidebar.write("北京天气怎么样")
st.sidebar.write("北京天气怎么样")
st.sidebar.write("三亚这几天会下雨吗")
st.sidebar.write("哈尔滨冷不冷")
st.sidebar.write("我想查上海到北京的机票")
st.sidebar.write("我想找北京酒店")
st.sidebar.write("北京三天怎么玩")
st.sidebar.write("航班退改签有什么规则")
st.sidebar.write("酒店入住需要什么证件")
st.sidebar.write("我想预订北京中心酒店")
st.sidebar.write("确认")
provider=st.sidebar.selectbox(
    "选择大模型",
    ["deepseek","qwen"]
)

if "messages" not in st.session_state:#在前端页面保存聊天历史。
    st.session_state.messages = []
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

#创建聊天输入框
user_input=st.chat_input("请输入你的旅游需求，比如：我想查上海到北京的航班")

if user_input:
    st.session_state.messages.append({
        "role":"user",
        "content":user_input
    })

    with st.chat_message("user"):
        st.write(user_input)

    try:
        #把用户输入发送给 FastAPI 后端的 /chat 接口。
        response = requests.post(
            API_URL,
            json={"message":user_input,
                  "provider":provider,},
            timeout=180
        )
        response.raise_for_status()
        #从后端返回的 JSON 里取出 reply。
        data=response.json()
        reply=data["reply"]
        intent=data.get("intent","general")
        module=data.get("module","普通大模型")
        sources=data.get("sources",[])

    except requests.RequestException:
        reply="请求后端或大模型超时/失败，请稍后重试。"
        intent="error"
        module="请求失败"
        sources=[]

    except KeyError:
        reply="后端返回格式不正确，确认reply字段"
        intent="error"
        module="响应解析失败"
        sources=[]

    st.session_state.messages.append({
        "role":"assistant",
        "content":reply
    })
    #把助手回复显示在聊天页面上。
    with st.chat_message("assistant"):
        st.write(reply)

        with st.expander("本次Agent调式信息"):
            st.write(f"识别意图：{intent}")
            st.write(f"调用模块：{module}")
            st.write(f"当前模型：{provider}")
            if sources:
                st.write("参考来源：")
                for source in sources:
                    st.write(f"- {source}")
            else:
                st.write("参考来源：无")
