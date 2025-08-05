# 混合检索器（整合FAQ和RAG）
# core/retrieval/hybrid_retriever.py
import os, sys
from typing import List, Dict, Any

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ...base import conf, logger
    from .retriever import BaseRetriever
except ImportError:
    # 当直接运行时使用绝对导入
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)
    from edurag_v1.base import conf, logger
    from edurag_v1.db import FAQ, SessionLocal
    from edurag_v1.core.retrieval.retriever import BaseRetriever


class HybridRetriever(BaseRetriever):
    """
    一个混合检索器，它按照优先级顺序调用多个检索器，并返回第一个非空的结果。
    """

    def __init__(self, retrievers: List[BaseRetriever], **kwargs):
        """
        初始化混合检索器。

        Args:
            retrievers (List[BaseRetriever]): 一个检索器实例的列表，按优先级排序。
        """
        super().__init__(**kwargs)
        if not all(isinstance(r, BaseRetriever) for r in retrievers):
            raise TypeError("所有检索器实例必须是 BaseRetriever 的子类。")

        self.retrievers = retrievers
        logger.info(f"HybridRetriever 初始化成功，检索器顺序为: {[r.__class__.__name__ for r in retrievers]}")

    def retrieve(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """
        根据优先级顺序调用检索器，返回第一个非空结果。

        Args:
            query (str): 用户的查询字符串。
            **kwargs: 传递给所有检索器的额外参数。

        Returns:
            List[Dict[str, Any]]: 检索到的文档块列表，如果所有检索器都失败，则返回空列表。
        """
        logger.info(f"开始混合检索，查询: '{query}'")
        for retriever in self.retrievers:
            retriever_name = retriever.__class__.__name__
            try:
                # 调用当前检索器的 retrieve 方法
                results = retriever.retrieve(query, **kwargs)

                # 如果找到了结果，立即返回
                if results:
                    logger.info(f"检索器 '{retriever_name}' 成功找到结果，停止检索。")
                    return results
                else:
                    logger.info(f"检索器 '{retriever_name}' 未找到结果，继续下一个。")
            except Exception as e:
                logger.error(f"检索器 '{retriever_name}' 执行失败: {e}", exc_info=True)
                # 即使一个检索器失败，我们仍然尝试下一个

        logger.info("所有检索器均未找到相关结果。")
        return []


# 用于快速测试的 main 函数
def main():
    """
    这是一个演示如何使用 HybridRetriever 的示例。
    在实际运行中，需要注入真实的 FaqRetriever 和 RagRetriever 实例。
    """

    # 模拟 FaqRetriever 和 RagRetriever 类
    class MockFaqRetriever(BaseRetriever):
        def retrieve(self, query: str, **kwargs) -> List[Dict[str, Any]]:
            if "线程" in query:
                logger.info("MockFaqRetriever 找到结果")
                return [{"content": "这是一个模拟的FAQ答案", "source": "FAQ", "score": 0.9}]
            return []

    class MockRagRetriever(BaseRetriever):
        def retrieve(self, query: str, **kwargs) -> List[Dict[str, Any]]:
            if "Java" in query:
                logger.info("MockRagRetriever 找到结果")
                return [{"content": "这是一个模拟的RAG文档块", "source": "docs", "score": 0.7}]
            return []

    # 实例化并组合检索器
    faq_retriever = MockFaqRetriever()
    rag_retriever = MockRagRetriever()
    hybrid_retriever = HybridRetriever(retrievers=[faq_retriever, rag_retriever])

    # 测试一：精确匹配（FaqRetriever 优先）
    result1 = hybrid_retriever.retrieve("如何创建线程？")
    print("\n--- 测试查询1 ---")
    print("查询: '如何创建线程？'")
    print(f"结果: {result1}")

    # 测试二：回退到 RAG 检索
    result2 = hybrid_retriever.retrieve("Java的内存管理机制是？")
    print("\n--- 测试查询2 ---")
    print("查询: 'Java的内存管理机制是？'")
    print(f"结果: {result2}")

    # 测试三：所有检索器都失败
    result3 = hybrid_retriever.retrieve("黑马程序员的创始人是谁？")
    print("\n--- 测试查询3 ---")
    print("查询: '黑马程序员的创始人是谁？'")
    print(f"结果: {result3}")


if __name__ == "__main__":
    main()