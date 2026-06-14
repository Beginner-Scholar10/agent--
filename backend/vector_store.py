"""
ChromaDB 向量数据库封装

提供嵌入模型初始化与向量存储操作接口。
嵌入模型 text-embedding-v4 通过环境变量 DASHSCOPE_API_KEY 认证。

支持自动重建集合（当集合被误删时）。
"""
import os
from pathlib import Path

from langchain_chroma import Chroma
from langchain_community.embeddings import DashScopeEmbeddings

# 持久化目录：项目根目录下的 chroma_db
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHROMA_DIR = os.path.join(PROJECT_ROOT, "chroma_db")
os.makedirs(CHROMA_DIR, exist_ok=True)

# 嵌入模型（text-embedding-v4，环境变量 DASHSCOPE_API_KEY 已配置）
embeddings = DashScopeEmbeddings(model="text-embedding-v4")

# 集合名称
COLLECTION_NAME = "biology_docs"


def _create_vector_store() -> Chroma:
    """创建新的 Chroma 实例（自动创建集合或重连已有集合）"""
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=CHROMA_DIR,
    )


# 全局向量存储实例
vector_store = _create_vector_store()


def get_vector_store() -> Chroma:
    """
    获取全局向量存储实例。
    如果集合已被删除，自动重建。
    """
    global vector_store
    try:
        # 试探集合是否可用
        vector_store._collection.count()
    except Exception:
        # 集合不存在或已损坏，重建
        vector_store = _create_vector_store()
    return vector_store


def reset_collection():
    """清空当前集合（用于测试或重置）"""
    global vector_store
    try:
        vector_store.delete_collection()
    except Exception:
        pass
    # 重建
    vector_store = _create_vector_store()
    return True
