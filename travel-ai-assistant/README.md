# Travel AI Assistant

旅游 AI 助手 MVP：用 FastAPI 提供接口，用 LangGraph 编排主 Agent 与子 Agent，先完成航班和酒店两条业务线。

## Day 1 Goal

- 创建项目目录
- 初始化虚拟环境
- 安装基础依赖
- 配置 `.env`

## Run

```powershell
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload
```
DAY 1:
    当前进度：完成项目初始化、虚拟环境、依赖安装、FastAPI/ping接口

Day 2 完成：
实现了 /chat 接口。
学习了 POST 请求、Pydantic 的 BaseModel、请求体 ChatRequest、响应体 ChatResponse。
通过 /docs 成功发送 JSON 请求，并收到 reply 返回。

Day 3 完成：
    

Day 4 完成。
项目已经具备航班 mock 数据读取和航班查询能力。
今天掌握了 JSON 数据文件、Path 文件路径、数据读取、for 循环筛选和航班查询接口。

Day 5完成：
项目已经具备酒店mock数据读取、酒店搜索和用户酒店订单查询能力。

今天新增hotels.json,作为酒店业务假数据源。
实现了/search/hotels 接口，可以根据city查询酒店。
实现了/users/{user_id}/hotel_orders接口，可以根据user_id查询用户酒店订单

Day 6 完成。
项目已经具备 /chat 主入口的简单意图识别能力，可以根据用户输入路由到航班、酒店或通用回复。
也就是项目开始从“一个个独立接口”变成“用户只从 /chat 入口进来，然后后端判断他想干什么”。

Day 7 完成
了航班子 Agent 的最小闭环，让 /chat 可以把航班问题交给 handle_flight_message()，并返回真实航班查询结果。

Day 8 
实现了酒店子 Agent 的最小闭环，让 /chat 可以把酒店问题交给 handle_hotel_message()，并从 hotels.json 查询真实酒店数据返回给用户。

Day 9 
学会了敏感操作确认机制：用户提出预订等敏感操作时，后端先保存操作并请求确认，只有用户回复“确认”后才真正执行。

Day 10
不是测试新业务，而是测试后端有没有记住对话历史、当前助手状态和敏感操作状态。

Day 11 
完成错误处理与稳定性优化。项目现在不仅能处理正常查询，也能处理输入不完整、查询不到结果、敏感操作确认等情况。

Day 12 
的代码就是用 Streamlit 做前端聊天页面，并通过 requests 调用 FastAPI 后端接口，实现项目的可视化演示。

ay 13 
是把项目从“功能已完成”整理成“可以演示、可以讲解、可以交付”的版本

Day 14 是把第一版项目从“自己能跑”整理成“别人能看懂、你能演示、简历能描述”的作品版本
## 当前功能

- FastAPI 后端服务
- /chat 聊天接口
- /ping 健康检查接口
- 航班 mock 数据查询
- 酒店 mock 数据查询
- 用户酒店订单查询
- 主助手简单意图识别
- 航班子助手最小版
- 酒店子助手最小版
- 敏感操作确认机制
- chat_state 状态管理
- /state 状态调试接口
- Streamlit 聊天演示页面


#第二版本
 day 15 昨天完成了多模型切换功能：
前端选择 DeepSeek 或通义千问，后端根据 provider 动态调用对应大模型，同时保留原有航班、酒店和敏感操作确认功能。

Day16 完成：大模型意图识别接入
今天实现了让 LLM 判断用户意图： flight：航班问题，走航班 mock 数据 hotel：酒店问题，走酒店 mock 数据 rag：旅游攻略/知识问答，走大模型回答 general：普通聊天，走大模型回答



Day17 完成了 RAG 知识库最小版：系统可以根据用户问题检索本地旅游知识库，并让大模型基于检索内容生成回答，使旅游攻略和政策问答不再完全依赖大模型自由发挥。

Day18 把 /chat 整理成主 Agent 工作流：先处理确认状态，再检测敏感操作，然后用大模型识别意图，根据意图分发到航班工具、酒店工具、RAG 知识库或普通大模型回答。

## 运行方式

启动后端：

```powershell
uvicorn app.main:app --reload --port 8010

启动前端
streamlit run ui/streamlit_app.py

后端接口文档：
http://127.0.0.1:8010/docs

前端演示页面
http://localhost:8501


**第 4 步：写演示脚本**

README 里也可以加：

```md
## 演示流程

1. 打开 Streamlit 页面
2. 输入“我想查上海到北京的航班”
3. 展示航班查询结果
4. 输入“我想找北京酒店”
5. 展示酒店查询结果
6. 输入“我想预订北京中心酒店”
7. 系统提示这是敏感操作，需要确认
8. 输入“确认”
9. 系统返回预订完成
10. 打开 /state，展示后端保存的对话状态