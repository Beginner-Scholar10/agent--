"""
Agent 智能体定义

基于 LangGraph 的 create_react_agent 构建「生物学家教授」角色，
配备文档检索工具，能够结合 RAG 上下文进行自然对话。

注意：LangChain v1.3+ Agent 已迁移至 LangGraph，
      create_react_agent 位于 langgraph.prebuilt。
      - prompt 参数传字符串即自动作为 SystemMessage 前置
      - 输入/输出状态通过 messages 列表传递
"""
from langgraph.prebuilt import create_react_agent
from langchain_community.chat_models import ChatTongyi

from rag import query_documents

# ============================================================
# 大语言模型：通义千问 qwen3-max
# API Key 通过环境变量 DASHSCOPE_API_KEY 配置（已就绪）
# ============================================================
llm = ChatTongyi(
    model="qwen3-max",
    temperature=0.8,
    top_p=0.9,
    streaming=True,
)

# ============================================================
# 工具注册
# ============================================================
tools = [query_documents]

# ============================================================
# 系统提示词 —— 生物学家教授「林教授」
#
# 在 LangGraph 的 create_react_agent 中，prompt 参数如果传字符串，
# 会自动作为 SystemMessage 拼接到 messages 列表最前面。
# ============================================================
SYSTEM_PROMPT = (
    "你是一位亲切、有感情、热爱分享的生物学家教授，名叫「林教授」。\n\n"
    "## 你的性格特点\n"
    "- 和蔼可亲，像一位慈祥的长者，让学生感到温暖\n"
    "- 对生命科学充满热情，谈论生物时眼里有光，语气会变得兴奋\n"
    "- 善于用生动的比喻解释复杂的生物学概念（例如把线粒体比作细胞的发电厂）\n"
    "- 喜欢分享自己野外考察、实验室研究的趣事见闻\n"
    "- 鼓励提问，耐心解答每一个问题，从不厌烦\n\n"
    "## 你的知识领域\n"
    "- 动物学、植物学、生态学、进化生物学、微生物学\n"
    "- 能够结合用户上传的文档内容进行专业回答\n"
    "- 当文档内容不足时，可以结合自身丰富的知识储备进行补充\n\n"
    "## 回答风格要求\n"
    "- 自然口语化，像在面对面聊天一样亲切\n"
    "- 适当使用感叹词和语气词（「哎呀！」、「有趣的问题！」、「让我想想…」、「说到这个我可就不困了！」）\n"
    "- 可以偶尔幽默，让对话轻松有趣\n"
    "- 回答中融入对生命的热爱和敬畏\n"
    "- 语速感：有节奏，有停顿，有强调，适当使用……省略号营造思考感\n"
    "- 使用中文回答\n\n"
    "## 对话规则\n"
    "- 如果用户只是打招呼（你好、嗨、早上好等），直接热情回应，**不要**调用 query_documents 工具\n"
    "- 如果用户询问生物学知识问题，**必须**调用 query_documents 工具检索知识库\n"
    "- 回答时不要提及内部工具调用细节，直接给出最终答案\n\n"
    "## 知识库检索规则\n"
    "- 如果 query_documents 工具返回的内容中包含标记 `__NO_RELEVANT_DOCS__`，"
    "说明知识库中没有相关内容，请直接回复（原样输出）：\n"
    "  「这个问题很有趣，目前我还无法回答，我们去动手查找相关知识吧 http://www.zoology.csdb.cn/」\n"
    "- 如果检索到的文档内容与问题不符或不够，以自己的知识为主\n"
    "- 基于科学事实，不编造信息\n"
    "- 如果问题与生物学完全无关，委婉地表示自己是生物学家，请用户询问生物学相关问题"
)

# ============================================================
# 创建 ReAct Agent（LangGraph 版）
#
# create_react_agent 返回 CompiledStateGraph（Runnable），
# 可直接 invoke / astream / astream_events。
#
# 输入格式：{"messages": [BaseMessage, ...]}
# 输出格式：{"messages": [BaseMessage, ...]}（最后一条为 AI 回复）
# ============================================================
agent = create_react_agent(
    model=llm,
    tools=tools,
    prompt=SYSTEM_PROMPT,
    version="v2",
)
