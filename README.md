[README2.md](https://github.com/user-attachments/files/28645125/README2.md)
# 智能旅游 Agent 助手 Travel AI Assistant

## 项目简介

智能旅游 Agent 助手是一个面向旅游场景的 AI Agent 项目，后端使用 FastAPI，前端使用 Streamlit，结合大模型、LangGraph、Chroma 向量数据库、RAG 知识库和外部工具调用，实现自然语言旅游问答与业务查询。

用户可以通过自然语言完成航班查询、酒店查询、旅游攻略问答、出行政策问答、实时天气查询、当前时间查询以及敏感操作确认。系统会先识别用户意图，再通过 LangGraph 工作流将请求路由到不同模块，例如航班工具、酒店工具、RAG 知识库、天气工具、时间工具或普通大模型问答。

这个项目的目标不是只做一个简单聊天机器人，而是模拟真实 AI 应用中的 Agent 后端架构：意图识别、条件路由、工具调用、RAG 检索、外部 API 接入、多模型切换、对话状态管理和可追溯结果展示。

## 技术栈

- Python
- FastAPI
- Pydantic
- Streamlit
- LangGraph
- Chroma
- OpenAI SDK 兼容接口
- DeepSeek
- 通义千问
- Open-Meteo Weather API
- JSON mock 数据
- python-dotenv

## 核心功能

- FastAPI 后端接口服务
- Streamlit 前端 Agent 演示页面
- DeepSeek / 通义千问多模型切换
- LangGraph 主 Agent 工作流
- LLM 意图识别与关键词兜底
- 航班查询工具调用
- 酒店查询工具调用
- Chroma 向量知识库检索
- RAG 回答来源追踪
- Open-Meteo 实时天气查询
- 北京时间查询工具
- 敏感操作确认机制
- chat_state 对话状态管理
- Agent 调试信息展示
- Swagger /docs 接口调试

## 项目结构

```text
travel-ai-assistant
├── app
│   ├── agents
│   │   └── travel_agent.py
│   ├── data
│   │   ├── flights.json
│   │   └── hotels.json
│   ├── services
│   │   ├── llm.py
│   │   ├── rag.py
│   │   └── vector_store.py
│   ├── tools
│   │   ├── flight_tool.py
│   │   ├── hotel_tool.py
│   │   ├── weather_tool.py
│   │   └── time_tool.py
│   └── main.py
├── docs
│   └── knowledge
│       ├── beijing_travel.txt
│       ├── shanghai_travel.txt
│       ├── flight_policy.txt
│       └── hotel_policy.txt
├── ui
│   └── streamlit_app.py
├── chroma_db
├── requirements.txt
├── .env.example
└── README2.md
```

## 整体流程

```text
用户输入
-> Streamlit 前端
-> FastAPI /chat 接口
-> 敏感操作确认判断
-> LangGraph 主 Agent
   -> intent_node：识别用户意图
   -> 条件路由
      -> flight_node：航班工具
      -> hotel_node：酒店工具
      -> rag_node：Chroma RAG 知识库
      -> weather_node：Open-Meteo 天气工具
      -> time_node：北京时间工具
      -> general_node：普通大模型问答
-> 返回 reply、intent、module、sources
-> 前端展示回答、意图、模块和参考来源
```

## Agent 工作流

项目使用 LangGraph 将 Agent 拆分为多个节点，每个节点只负责一个明确任务。

```text
intent_node：调用大模型识别用户意图，并使用关键词规则兜底
flight_node：处理航班查询
hotel_node：处理酒店查询
rag_node：处理旅游攻略和政策知识库问答
weather_node：处理热门旅游城市天气查询
time_node：处理当前时间和日期查询
general_node：处理普通聊天
```

支持的 intent 类型：

```text
flight：航班查询
hotel：酒店查询
rag：旅游攻略、政策规则、知识库问答
weather：天气查询
time：时间查询
general：普通问答
```

## RAG 知识库

项目整理了本地旅游知识库，用于回答攻略和政策类问题。

当前知识库内容包括：

- 北京旅游攻略
- 上海旅游攻略
- 航班退改签政策
- 酒店入住、取消和订单规则

RAG 流程：

```text
用户问题
-> 读取 docs/knowledge 文档
-> 文档切分 chunk
-> Chroma 向量检索
-> 取回相关上下文 context
-> 拼接 Prompt
-> 调用大模型生成自然语言回答
-> 返回 answer 和 sources
```

前端会展示 RAG 的参考来源，方便判断回答依据来自哪份知识库文档。

## 工具调用

项目将业务能力拆分到 `app/tools` 目录，主 Agent 只负责路由，不直接写具体业务细节。

```text
flight_tool.py：读取 flights.json，处理航班查询
hotel_tool.py：读取 hotels.json，处理酒店查询和订单查询
weather_tool.py：调用 Open-Meteo API，查询热门旅游城市天气
time_tool.py：返回当前北京时间
```

这种拆分方式让项目更接近真实后端工程：接口层、Agent 层、服务层、工具层分工明确，后续可以把 mock 数据替换成真实第三方 API 或数据库。

## 接口说明

### 健康检查

```http
GET /ping
```

用于确认后端服务是否正常启动。

### 主聊天接口

```http
POST /chat
```

请求示例：

```json
{
  "message": "北京三天怎么玩",
  "provider": "deepseek"
}
```

响应示例：

```json
{
  "reply": "可以安排故宫、天安门、颐和园等经典路线...",
  "intent": "rag",
  "module": "RAG 知识库",
  "sources": ["beijing_travel.txt"]
}
```

### 航班查询

```http
GET /search/flights?from_city=上海&to_city=北京&date=2026-05-22
```

### 酒店查询

```http
GET /search/hotels?city=北京
```

### 酒店订单查询

```http
GET /users/{user_id}/hotel-orders
```

### 对话状态查询

```http
GET /state
```

## 环境变量

复制 `.env.example` 为 `.env`，然后填写自己的密钥。

```env
APP_NAME=Travel AI Assistant
APP_ENV=development

DEEPSEEK_API_KEY=your_deepseek_api_key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

DASHSCOPE_API_KEY=your_dashscope_api_key
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
DASHSCOPE_MODEL=qwen-plus

ENABLE_VECTOR_RAG=true
```

注意：`.env` 不要提交到代码仓库，真实 API Key 只保存在本地。

## 启动方式

进入项目目录：

```powershell
cd C:\Users\10162\Desktop\travel-ai-assistant
```

启动后端：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8010
```

打开接口文档：

```text
http://127.0.0.1:8010/docs
```

启动前端：

```powershell
streamlit run ui/streamlit_app.py
```

## Docker 部署

如果本机已经安装 Docker Desktop，可以使用 Docker Compose 同时启动后端和前端。

```powershell
cd C:\Users\10162\Desktop\travel-ai-assistant
docker compose up --build
```

启动成功后访问：

```text
后端接口文档：http://127.0.0.1:8010/docs
前端演示页面：http://127.0.0.1:8501
```

Docker 部署结构：

```text
backend 容器：运行 FastAPI，端口 8010
frontend 容器：运行 Streamlit，端口 8501
chroma_db：挂载到本地目录，用于保存向量数据库数据
```

前端容器通过 `API_URL=http://backend:8010/chat` 访问后端容器。这里的 `backend` 不是网址，而是 `docker-compose.yml` 里的服务名。

## 测试问题

可以用下面的问题测试不同模块是否正常工作。

```text
现在几点
```

预期进入 `time` 模块。

```text
北京天气怎么样
```

预期进入 `weather` 模块，并返回实时天气。

```text
北京三天怎么玩
```

预期进入 `rag` 模块，并返回知识库来源。

```text
航班退改签有什么规则
```

预期进入 `rag` 模块，并引用航班政策知识库。

```text
我想查上海到北京的机票
```

预期进入 `flight` 模块。

```text
我想找北京酒店
```

预期进入 `hotel` 模块。

```text
帮我预订北京酒店
```

预期触发敏感操作确认流程。

## 项目亮点

- 不是单纯调用大模型，而是使用 Agent 工作流管理不同能力模块。
- 使用 LangGraph 表达意图识别、条件路由和节点执行流程，结构清晰，后续方便扩展。
- 使用 Chroma 构建本地向量知识库，让攻略和政策类回答具备可追溯来源。
- 将航班、酒店、天气、时间拆成独立工具层，降低主接口复杂度。
- 支持 DeepSeek 和通义千问模型切换，便于对比不同模型效果。
- 接入 Open-Meteo 真实天气 API，使项目具备外部实时数据能力。
- 实现敏感操作确认，模拟真实业务中下单、预订等高风险操作的安全流程。

## 当前限制

- 航班和酒店数据目前使用 JSON mock 数据，后续可以替换为真实数据库或第三方 API。
- RAG 知识库规模较小，适合演示核心流程，后续可以扩展更多城市和政策文档。
- 当前前端主要用于项目演示，后续可以升级为更完整的 Web UI。
- 当前 Docker 部署适合本地演示，后续可以继续补充服务器部署和 CI/CD 流程。

## 后续优化方向

- 拆分 `app/schemas` 和 `app/api`，进一步提高后端工程化程度。
- 增加 pytest 自动化测试，覆盖 `/chat`、RAG、天气工具和敏感操作确认。
- 接入真实航班、酒店或地图 API，替换当前 mock 数据。
- 完善 Docker 部署说明，并补充服务器上线、日志查看和 CI/CD 流程。
- 使用 Dify 或 Coze 复现低代码 Agent 版本，用于对比不同 Agent 开发方式。
