# 抽象检索器
# core/retrieval/retriever.py

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

class BaseRetriever(ABC):
    """
    检索器的抽象基类。
    所有具体的检索器（如 FAQ、RAG）都必须继承此基类并实现其抽象方法。
    """
    def __init__(self, **kwargs):
        """
        初始化检索器。子类可以在这里加载模型、数据库连接等资源。
        """
        pass

    @abstractmethod
    def retrieve(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """
        根据查询检索相关信息。

        Args:
            query (str): 用户的查询字符串。
            **kwargs: 额外的可选参数，如 source_filter, top_k, threshold 等。

        Returns:
            List[Dict[str, Any]]: 检索到的文档块列表，每个字典包含以下键：
                - 'content' (str): 文档内容。
                - 'source' (Optional[str]): 文档来源。
                - 'score' (Optional[float]): 检索得分。
                - ... 其他元数据。
        """
        pass