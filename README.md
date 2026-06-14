# 🧬 生物学家对话助手

基于 **FastAPI + LangChain + LangGraph + ChromaDB + 通义千问** 的 RAG 智能体项目。

用户上传动物百科文档，系统通过向量检索增强（RAG），
让 Agent 以「生物学家教授」的身份自然对话。

---

## 📁 项目结构

```
C:\Users\27399\biologist_agent\         ← 项目根目录
├── backend\
│   ├── main.py            # FastAPI 入口（/upload, /chat 端点）
│   ├── agent.py           # LangGraph ReAct Agent（林教授角色）
│   ├── rag.py             # RAG 检索链 & 文档解析
│   ├── vector_store.py    # ChromaDB 封装
│   └── requirements.txt
├── frontend\
│   └── app.py             # Streamlit 聊天界面
├── chroma_db\             # （运行时自动创建）向量数据库
└── README.md
```

---

## 🚀 快速启动（2 分钟）

> **⚠️ 以下所有命令都在项目根目录 `C:\Users\27399\biologist_agent` 下执行。**
> 打开终端后先执行 `cd C:\Users\27399\biologist_agent` 进入项目根目录。

### 1️⃣ 环境要求

- Python >= 3.10
- 已配置 **DashScope API Key**：环境变量 `DASHSCOPE_API_KEY`
  - 对话模型：`qwen3-max`
  - 嵌入模型：`text-embedding-v4`

### 2️⃣ 安装依赖

```bash
# 安装后端依赖（无需 cd，直接指定路径）
pip install -r backend\requirements.txt

# 安装前端依赖
pip install -r frontend\requirements.txt
```

### 3️⃣ 启动后端（FastAPI）

```bash
python -m backend.main
```

启动后输出：
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

✅ **验证后端是否正常运行**（新开一个终端窗口）：

```bash
python -c "import requests; print(requests.get('http://localhost:8000/health').json())"
```
返回 `{'status': 'ok', 'service': 'biologist_agent'}` 即表示启动成功。

### 4️⃣ 启动前端（Streamlit）

**新开一个终端窗口**（后端保持运行）：

```bash
cd C:\Users\27399\biologist_agent
streamlit run frontend\app.py
```

浏览器自动打开 `http://localhost:8501`。

---

## 🔄 快速测试（验证全流程）

### 方式一：进程内测试（无需启动后端，推荐）

```powershell
cd C:\Users\27399\biologist_agent\backend
python test_quick.py --inprocess
```

预期输出：
```
  [1] GET /health -> 200
  [2] POST /upload -> 1 chunks
  [3] POST /chat -> 713 chars streamed

  All 3/3 tests PASSED (in-process)
```

### 方式二：后端运行时测试（需先启动后端）

```powershell
# 确认后端已运行后，在项目根目录执行：
python backend\test_quick.py
```

输出示例：
```
Testing backend at http://localhost:8000 ...
  [1] GET /health -> 200  {'status': 'ok', 'service': 'biologist_agent'}
  [2] POST /upload -> 1 chunks
  [3] POST /chat -> 713 chars streamed

  3/3 tests PASSED
```

---

## 🔧 故障排查

| 现象 | 原因 | 解决方法 |
|------|------|----------|
| `无法连接到后端` | 后端未启动 | 运行 `python -m backend.main`，确认输出 `Uvicorn running` |
| `找不到路径` 或 `cd` 报错 | 终端不在项目根目录 | 先执行 `cd C:\Users\27399\biologist_agent` |
| `ModuleNotFoundError` | 依赖未安装 | 运行 `pip install -r backend\requirements.txt` |
| 对话返回空内容 | API Key 未配置 | 确认环境变量 `DASHSCOPE_API_KEY` 已设置 |
| 上传文档失败 | 格式不支持 | 仅支持 `.txt` / `.pdf` / `.docx` |
| 端口被占用 | 8000 端口已被占用 | 修改 `backend\main.py` 中的 `port=8000` 为其他端口 |

> **端口冲突？** 如果 8000 端口被占用，修改 `backend\main.py` 最后一行
> `port=8000` 为其他端口（如 8001），并同步修改 `frontend\app.py`
> 中的 `BACKEND_URL = "http://localhost:8001"`。

---

## 📡 API 文档

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| POST | `/upload` | 上传文档（multipart/form-data） |
| POST | `/chat` | 对话（SSE 流式响应） |

启动后端后，交互式 API 文档：
- Swagger UI：http://localhost:8000/docs
- ReDoc：http://localhost:8000/redoc

---

## 🛠 技术栈

| 组件 | 技术 |
|------|------|
| 后端框架 | FastAPI |
| Agent 框架 | LangGraph `create_react_agent` |
| 大语言模型 | 通义千问 qwen3-max（`ChatTongyi`） |
| 嵌入模型 | text-embedding-v4（`DashScopeEmbeddings`） |
| 向量数据库 | ChromaDB |
| 前端界面 | Streamlit |
| 文档解析 | pypdf（PDF）、python-docx（Word） |
