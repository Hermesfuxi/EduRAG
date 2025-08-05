# RAG检索实现
# core/retrieval/rag_retriever.py
import time, sys, os
from typing import List, Dict, Any, Optional
from pymilvus import connections, Collection
import dashscope
from dashscope import TextEmbedding

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ...base import conf, logger
    from .retriever import BaseRetriever
    from ...db.clients import connect_to_milvus
except ImportError:
    # 当直接运行时使用绝对导入
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)

    from edurag_v1.base import conf, logger
    from edurag_v1.core.retrieval.retriever import BaseRetriever
    from edurag_v1.db.clients import connect_to_milvus

dashscope.api_key = conf.DASHSCOPE_API_KEY  # 设置 API key


class RagRetriever(BaseRetriever):
    """
    基于向量数据库（Milvus）的RAG检索器。
    它将用户查询向量化，并在 Milvus 中检索最相似的文档块。
    """

    def __init__(self, **kwargs):
        """
        初始化 RagRetriever，建立 Milvus 连接，并初始化 DashScope 嵌入模型。
        """
        super().__init__(**kwargs)

        self.milvus_collection = None
        self.embed_model_name = "text-embedding-v2"
        self._init_milvus_collection()
        self.max_k = kwargs.get("max_k", 10)  # 默认返回 10 个结果

        logger.info("RagRetriever 初始化成功。")

    def _init_milvus_collection(self):
        """
        验证 Milvus 连接并加载集合。
        """
        try:
            # 确保 Milvus 连接已存在
            if not connections.has_connection("default"):
                raise ConnectionError("Milvus 连接未建立。请检查 db/clients.py")

            # 获取 Milvus 集合
            self.milvus_collection = Collection(conf.MILVUS_COLLECTION_NAME)
            # 直接加载集合（重复调用是安全的）
            self.milvus_collection.load()

            logger.info(f"Milvus 集合 '{conf.MILVUS_COLLECTION_NAME}' 加载成功。")
        except Exception as e:
            logger.error(f"Milvus 集合初始化失败: {e}")
            raise RuntimeError("RAG检索器初始化失败，无法连接Milvus。")

    def _get_query_embedding(self, query: str) -> List[float]:
        """
        调用 DashScope API 生成查询的向量嵌入。
        """
        try:
            resp = TextEmbedding.call(
                model=self.embed_model_name,
                input=query
            )
            if resp.status_code == 200 and 'embeddings' in resp.output:
                return resp.output['embeddings'][0]['embedding']
            else:
                raise ValueError(f"嵌入生成失败: {resp}")
        except Exception as e:
            logger.error(f"生成嵌入失败: {e}")
            raise

    def retrieve(self, query: str, source_filter: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        """
        根据用户查询，使用向量搜索检索最相关的文档块。

        Args:
            query (str): 用户的查询字符串。
            source_filter (Optional[str]): 用于过滤的学科类别，例如 'python'。
            **kwargs: 额外的搜索参数，如 'max_k'。

        Returns:
            List[Dict[str, Any]]: 检索到的文档块列表，每个字典包含内容、来源和得分。
        """
        start_time = time.time()
        try:
            # 1. 生成查询向量
            query_vector = self._get_query_embedding(query)

            # 2. 构建搜索参数
            search_params = {
                "metric_type": "L2",  # 欧氏距离
                "params": {"nprobe": 10}  # nprobe 参数用于索引查找的精度与速度权衡
            }

            # 3. 添加过滤表达式（可选）
            expr = f"source == '{source_filter}'" if source_filter else None

            # 4. 执行向量搜索
            results = self.milvus_collection.search(
                data=[query_vector],
                anns_field="embedding",  # 向量字段名
                param=search_params,
                limit=kwargs.get("max_k", self.max_k),
                output_fields=["content", "source"],
                expr=expr
            )

            # 5. 处理搜索结果
            docs = []
            for hit in results[0]:
                doc_content = hit.entity.get("content")
                doc_source = hit.entity.get("source")
                doc_score = hit.distance

                docs.append({
                    "content": doc_content,
                    "source": doc_source,
                    "score": float(doc_score)
                })

            end_time = time.time()
            logger.info(f"RAG检索成功，返回 {len(docs)} 个文档块，耗时: {end_time - start_time:.2f} 秒。")
            return docs

        except Exception as e:
            logger.error(f"RAG检索失败: {e}")
            return []


# 用于快速测试的 main 函数
async def main():
    """
    测试 RagRetriever 的功能。
    """
    # 确保项目根目录在 sys.path 中以便正确导入
    import sys
    import os
    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))


    connect_to_milvus()

    try:
        rag_retriever = RagRetriever()

        query1 = "Python的GIL是什么"
        result1 = rag_retriever.retrieve(query1)
        print(f"查询: '{query1}'")
        for doc in result1:
            print(f"  来源: {doc['source']}, 得分: {doc['score']:.4f}, 内容: {doc['content'][:50]}...")

        print("-" * 50)

        query2 = "如何用Java创建线程？"
        result2 = rag_retriever.retrieve(query2, source_filter="java")
        print(f"查询: '{query2}' (仅搜索 Java 知识库)")
        for doc in result2:
            print(f"  来源: {doc['source']}, 得分: {doc['score']:.4f}, 内容: {doc['content'][:50]}...")
    finally:
        if connections.has_connection("default"):
            connections.disconnect("default")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
