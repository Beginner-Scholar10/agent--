"""
RAG 检索与文档处理模块

功能：
1. 解析 TXT / PDF / Word 文档
2. 文本分块并存入向量数据库
3. 提供 query_documents 工具供 Agent 调用检索
"""
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain.tools import tool

from vector_store import get_vector_store


# ---------------------------------------------------------------------------
# 文档解析
# ---------------------------------------------------------------------------
def load_text(file_path: str) -> str:
    """读取 UTF-8 文本文件"""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def load_pdf(file_path: str) -> str:
    """读取 PDF 文件（使用 pypdf）"""
    from pypdf import PdfReader

    reader = PdfReader(file_path)
    pages = []
    for page in reader.pages:
        text = page.extract_text()
        if text:
            pages.append(text)
    return "\n".join(pages)


def load_docx(file_path: str) -> str:
    """读取 Word .docx 文件（使用 python-docx）"""
    from docx import Document

    doc = Document(file_path)
    return "\n".join(p.text for p in doc.paragraphs)


def parse_document(file_path: str) -> str:
    """根据文件扩展名自动选择解析器"""
    ext = Path(file_path).suffix.lower()
    parsers = {
        ".txt": load_text,
        ".pdf": load_pdf,
        ".docx": load_docx,
    }
    parser = parsers.get(ext)
    if parser is None:
        raise ValueError(f"不支持的文件格式: {ext}，仅支持 txt / pdf / docx")
    return parser(file_path)


# ---------------------------------------------------------------------------
# 文档处理：解析 → 分块 → 存入向量数据库
# ---------------------------------------------------------------------------
def process_document(file_path: str, chunk_size: int = 500, chunk_overlap: int = 50) -> int:
    """
    处理文档并存入向量数据库。

    Args:
        file_path: 文档路径
        chunk_size: 每块字符数
        chunk_overlap: 块间重叠字符数

    Returns:
        分块总数
    """
    text = parse_document(file_path)
    if not text.strip():
        return 0

    filename = Path(file_path).name

    # 分块 —— 优先按段落、句子分隔
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", "。", "！", "？", ".", "!?", " ", ""],
        length_function=len,
    )
    chunks = text_splitter.split_text(text)

    if not chunks:
        return 0

    metadatas = [{"source": filename, "chunk": i} for i in range(len(chunks))]
    get_vector_store().add_texts(texts=chunks, metadatas=metadatas)
    return len(chunks)


# ---------------------------------------------------------------------------
# Agent 工具：查询已上传文档
# ---------------------------------------------------------------------------
@tool
def query_documents(query: str, k: int = 4, score_threshold: float = 0.45) -> str:
    """
    查询已上传的生物文档，检索最相关的内容片段。
    当用户询问关于已上传文档内容（动物百科等）的问题时，务必使用此工具。

    Args:
        query: 用户的查询问题
        k: 返回的文档片段数量
        score_threshold: 相似度阈值（0~1），低于此值的片段视为不相关
    """
    # 使用带分数的搜索，过滤低相似度结果
    docs_with_scores = get_vector_store().similarity_search_with_score(query, k=k)
    if not docs_with_scores:
        return "__NO_RELEVANT_DOCS__"

    # ChromaDB 返回的 score 是 L2 距离（越小越相似），转为相似度
    relevant = []
    for doc, score in docs_with_scores:
        similarity = 1.0 - (score / 2.0)  # L2 → 0~1 相似度
        if similarity >= score_threshold:
            relevant.append(doc)

    if not relevant:
        return "__NO_RELEVANT_DOCS__"

    results = []
    for i, doc in enumerate(relevant, 1):
        source = doc.metadata.get("source", "未知来源")
        results.append(f"[片段 {i} · 来自《{source}》]\n{doc.page_content}")

    return "\n\n---\n\n".join(results)
