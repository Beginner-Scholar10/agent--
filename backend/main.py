"""
FastAPI 入口 —— 生物学家对话助手 API

提供两个核心端点：
  POST /upload   上传动物百科文档（txt / pdf / docx）
  POST /chat     发送消息，流式获取 Agent 回复（SSE）

启动方式（项目根目录或 backend 目录均可）：
  python -m backend.main
  或
  cd backend && python main.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import List

# ---- 路径修复：确保 backend/ 在 Python 路径中 ----
# 无论从项目根目录 (python -m backend.main) 还是从 backend/ 目录
# (python main.py) 启动，都能正确导入同目录下的模块
_BACKEND_DIR = Path(__file__).resolve().parent
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))
os.chdir(_BACKEND_DIR)  # 工作目录锁定到 backend/，chroma_db 等相对路径正确

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage, AIMessage
from pydantic import BaseModel

from agent import agent

# ============================================================
# 应用初始化
# ============================================================
app = FastAPI(title="生物学家对话助手 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# 数据模型
# ============================================================
class ChatMessage(BaseModel):
    role: str    # "human" | "ai"
    content: str

class ChatRequest(BaseModel):
    message: str
    history: List[ChatMessage] = []

class UploadResponse(BaseModel):
    filename: str
    chunks: int
    message: str

# ============================================================
# 支持的文档格式
# ============================================================
SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".docx"}


# ============================================================
# POST /upload —— 上传并处理文档
# ============================================================
@app.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """上传文档 -> 解析 -> 分块 -> 存入 ChromaDB"""

    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式: {ext}，仅支持 txt / pdf / docx",
        )

    tmp_dir = tempfile.mkdtemp()
    tmp_path = os.path.join(tmp_dir, file.filename)
    try:
        content = await file.read()
        with open(tmp_path, "wb") as f:
            f.write(content)

        from rag import process_document
        chunks = process_document(tmp_path)

        if chunks == 0:
            return UploadResponse(
                filename=file.filename,
                chunks=0,
                message=f"'{file.filename}' 内容为空，未能提取到有效文本。",
            )

        return UploadResponse(
            filename=file.filename,
            chunks=chunks,
            message=f"'{file.filename}' 处理成功，拆分为 {chunks} 个片段并存入知识库。",
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文档处理失败: {str(e)}")
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        if os.path.exists(tmp_dir):
            os.rmdir(tmp_dir)


# ============================================================
# POST /chat —— 对话（SSE 流式输出）
#
# LangGraph Agent 输入格式：
#   {"messages": [BaseMessage, ...]}
#   其中 messages 包含历史对话 + 当前用户消息
# ============================================================
@app.post("/chat")
async def chat(request: ChatRequest):
    """与生物学家 Agent 对话，返回 SSE 流式响应"""

    # 构造 messages 列表（历史 + 当前提问）
    messages = []
    for msg in request.history:
        if msg.role == "human":
            messages.append(HumanMessage(content=msg.content))
        elif msg.role == "ai":
            messages.append(AIMessage(content=msg.content))
    messages.append(HumanMessage(content=request.message))

    input_data = {"messages": messages}

    async def event_generator():
        """SSE 事件生成器"""
        try:
            # 方式一：astream_events —— token 级别流式（v2 版本）
            tool_invoked = False
            async for event in agent.astream_events(
                input_data,
                version="v2",
            ):
                kind = event["event"]

                # LLM token 流式输出
                if kind == "on_chat_model_stream":
                    chunk = event["data"].get("chunk")
                    if chunk is not None:
                        content = getattr(chunk, "content", "")
                        if content:
                            yield _sse("token", content)

                # 工具调用
                elif kind == "on_tool_start":
                    if not tool_invoked:
                        tool_invoked = True
                        yield _sse("status", " 正在查阅知识库资料…")

        except (AttributeError, NotImplementedError, KeyError, TypeError):
            # 方式二：降级为 astream（按步骤输出完整文本）
            yield _sse("status", " 正在思考…")
            try:
                async for step in agent.astream(input_data):
                    if isinstance(step, dict) and "messages" in step:
                        msgs = step["messages"]
                        if msgs and hasattr(msgs[-1], "content"):
                            content = msgs[-1].content
                            if content and isinstance(content, str):
                                yield _sse("token", content)
                    elif isinstance(step, dict) and "output" in step:
                        yield _sse("token", step["output"])
            except Exception:
                yield _sse("error", "流式生成失败，请检查 LangGraph 版本。")

        except Exception as e:
            yield _sse("error", f"抱歉，回答时出现了技术问题：{str(e)}")

        finally:
            yield _sse("done", "")

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ============================================================
# 辅助函数
# ============================================================
def _sse(event_type: str, content: str) -> str:
    """构造 SSE 数据行"""
    return f"data: {json.dumps({'type': event_type, 'content': content}, ensure_ascii=False)}\n\n"


# ============================================================
# 健康检查
# ============================================================
@app.get("/health")
async def health():
    return {"status": "ok", "service": "biologist_agent"}


# ============================================================
# 直接启动
# ============================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
