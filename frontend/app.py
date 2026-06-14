"""
Streamlit 前端界面 —— 生物学家对话助手

功能：
  1. 侧边栏上传动物百科文档（txt / pdf / docx）
  2. 主区域与「林教授」聊天对话
  3. 流式显示回复
  4. 保留对话历史

启动方式：streamlit run app.py
"""
import json

import requests
import streamlit as st

# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="生物学家对话助手",
    page_icon="🧬",
    layout="wide",
)

BACKEND_URL = "http://localhost:8000"

# ============================================================
# 会话状态初始化
# ============================================================
if "messages" not in st.session_state:
    st.session_state.messages = []        # [{"role":..., "content":...}, ...]
if "uploaded_files" not in st.session_state:
    st.session_state.uploaded_files = []  # 已上传文件名列表

# ============================================================
# 侧边栏 —— 文档上传
# ============================================================
with st.sidebar:
    st.title("🧬 生物学家助手")
    st.markdown("---")

    st.subheader("📄 上传动物百科文档")
    st.caption("支持 TXT · PDF · Word（.docx）")

    uploaded_file = st.file_uploader(
        "选择文档",
        type=["txt", "pdf", "docx"],
        label_visibility="collapsed",
    )

    if uploaded_file is not None:
        # 避免重复上传同一文件
        if uploaded_file.name not in st.session_state.uploaded_files:
            with st.spinner("正在解析并存入知识库…"):
                try:
                    files = {
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type,
                        )
                    }
                    resp = requests.post(
                        f"{BACKEND_URL}/upload",
                        files=files,
                        timeout=120,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        st.success(data["message"])
                        st.session_state.uploaded_files.append(uploaded_file.name)
                    else:
                        detail = resp.json().get("detail", "未知错误")
                        st.error(f"❌ 上传失败: {detail}")
                except requests.exceptions.ConnectionError:
                    st.error("🔌 无法连接到后端，请确认后端已启动（cd backend && python main.py）")
                except Exception as e:
                    st.error(f"❌ 发生错误: {str(e)}")
        else:
            st.info(f"📄 '{uploaded_file.name}' 已上传过，无需重复处理。")

    # ---- 已上传文档列表 ----
    if st.session_state.uploaded_files:
        st.markdown("---")
        st.subheader("📚 知识库文档")
        for fname in st.session_state.uploaded_files:
            st.markdown(f"- {fname}")

    # ---- 操作按钮 ----
    st.markdown("---")

    if st.button("🗑️ 清空对话", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown(
        "<small style='color:gray'>提示：上传动物百科文档后，"
        "林教授就能结合文档内容回答你的问题啦！</small>",
        unsafe_allow_html=True,
    )

# ============================================================
# 主区域 —— 对话界面
# ============================================================
st.title("💬 与林教授对话")
st.caption("一位亲切、热爱分享的生物学家教授，随时为你解答生物学问题 🧪🐾")

# ---- 聊天历史 ----
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ---- 输入框 ----
if prompt := st.chat_input("请问你想了解什么生物学知识？"):
    # 显示用户消息
    st.session_state.messages.append({"role": "human", "content": prompt})
    with st.chat_message("human"):
        st.markdown(prompt)

    # 构造历史（不含刚发的这条）
    history = [
        {"role": m["role"], "content": m["content"]}
        for m in st.session_state.messages[:-1]
    ]

    # 请求 AI 回复（流式）
    with st.chat_message("ai"):
        placeholder = st.empty()
        status_placeholder = st.empty()
        full = ""

        try:
            resp = requests.post(
                f"{BACKEND_URL}/chat",
                json={"message": prompt, "history": history},
                stream=True,
                timeout=60,
            )

            if resp.status_code != 200:
                st.error(f"❌ 请求失败 (HTTP {resp.status_code})")
            else:
                # 兼容不同版本 requests：iter_lines 可能返回 bytes 或 str
                for raw_line in resp.iter_lines():
                    if not raw_line:
                        continue
                    line = raw_line.decode("utf-8") if isinstance(raw_line, bytes) else raw_line
                    if not line.startswith("data: "):
                        continue

                    payload = json.loads(line[6:])  # 去掉 "data: " 前缀
                    kind = payload["type"]

                    if kind == "token":
                        full += payload["content"]
                        placeholder.markdown(full + "▌")

                    elif kind == "status":
                        status_placeholder.info(payload["content"], icon="💡")

                    elif kind == "error":
                        st.error(payload["content"])

                    elif kind == "done":
                        break

                status_placeholder.empty()
                placeholder.markdown(full)

                st.session_state.messages.append({"role": "ai", "content": full})

        except requests.exceptions.ConnectionError:
            st.error(
                "🔌 无法连接到后端服务。\n\n"
                "请在新终端中运行：\n"
                "```bash\ncd backend && python main.py\n```"
            )
        except Exception as e:
            st.error(f"❌ 发生错误: {str(e)}")
