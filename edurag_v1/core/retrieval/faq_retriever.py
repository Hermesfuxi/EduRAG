# FAQ检索实现
# core/retrieval/faq_retriever.py

import time, sys, os
import warnings
from typing import List, Dict, Any

from sqlalchemy.orm import Session
from rank_bm25 import BM25Okapi
import jieba

# 忽略 jieba 的 pkg_resources 警告
warnings.filterwarnings("ignore", module="jieba", category=UserWarning)
warnings.filterwarnings("ignore", message=".*pkg_resources is deprecated as an API.*")
warnings.filterwarnings("ignore", category=UserWarning, module="jieba._compat")


# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ...base import conf, logger
    from ...db import FAQ, SessionLocal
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


class FaqRetriever(BaseRetriever):
    """
    基于BM25算法的FAQ检索器。
    在初始化时加载并索引所有FAQ数据，根据查询匹配高置信度的问题。
    """

    def __init__(self, db: Session, **kwargs):
        """
        初始化 FaqRetriever，从数据库加载 FAQ 数据并构建 BM25 索引。

        Args:
            db (Session): SQLAlchemy 数据库会话。
        """
        super().__init__(**kwargs)
        self.db = db
        self.bm25 = None
        self.faqs = []
        self._load_and_index_faqs()
        self.threshold = kwargs.get("threshold", conf.FAQ_THRESHOLD)
        logger.info("FaqRetriever 初始化成功。")

    def _load_and_index_faqs(self):
        """
        从数据库加载所有FAQ数据，并构建BM25索引。
        """
        start_time = time.time()
        try:
            # 从数据库中查询所有 FAQ 记录
            self.faqs = self.db.query(FAQ).all()

            # 对每个 FAQ 问题进行分词
            tokenized_corpus = [list(jieba.cut(faq.question)) for faq in self.faqs]

            # 使用分词后的语料库构建 BM25 索引
            self.bm25 = BM25Okapi(tokenized_corpus)

            end_time = time.time()
            logger.info(f"成功加载并索引了 {len(self.faqs)} 条 FAQ 数据，耗时: {end_time - start_time:.2f} 秒。")
        except Exception as e:
            logger.error(f"加载或索引FAQ数据失败: {e}")
            raise RuntimeError("FAQ检索器初始化失败，无法加载数据。")

    def retrieve(self, query: str, **kwargs) -> List[Dict[str, Any]]:
        """
        根据用户查询，使用BM25算法检索最匹配的FAQ。

        Args:
            query (str): 用户的查询字符串。
            **kwargs: 可选参数，包括 'threshold' (相似度阈值)。

        Returns:
            List[Dict[str, Any]]: 如果找到高置信度的匹配，返回包含一个字典的列表；否则返回空列表。
        """
        if not self.bm25 or not self.faqs:
            logger.warning("BM25 索引或 FAQ 数据未加载，无法执行检索。")
            return []

        # 对查询进行分词
        tokenized_query = list(jieba.cut(query))

        # 计算查询与语料库中所有文档的得分
        doc_scores = self.bm25.get_scores(tokenized_query)

        # 找到得分最高的 FAQ
        best_match_index = doc_scores.argmax()
        best_score = doc_scores[best_match_index]
        best_match_faq = self.faqs[best_match_index]

        logger.debug(f"BM25 最高得分: {best_score:.4f}, 阈值: {self.threshold}")

        # 如果最高得分超过预设阈值，则认为找到了高置信度匹配
        if best_score >= self.threshold:
            logger.info(f"FAQ检索成功，问题匹配度高，BM25 最高得分为：{best_score:.4f}。所匹配原始问题: '{best_match_faq.question}'")
            return [{
                "content": best_match_faq.answer,
                "source": "FAQ",
                "score": float(best_score),
                "original_question": best_match_faq.question
            }]
        else:
            logger.info(f"未找到高置信度的FAQ匹配。")
            return []


# 用于快速测试的 main 函数
def main():
    """
    测试 FaqRetriever 的功能。
    """
    # 获取数据库会话
    db: Session = SessionLocal()
    try:
        # 初始化 FAQ 检索器
        faq_retriever = FaqRetriever(db, threshold=0.8)

        # 测试查询
        query1 = "如何创建线程"
        result1 = faq_retriever.retrieve(query1)
        print(f"查询: '{query1}'")
        print(f"结果: {result1}")

        print("-" * 20)

        query2 = "Go语言如何实现并发编程"
        result2 = faq_retriever.retrieve(query2)
        print(f"查询: '{query2}'")
        print(f"结果: {result2}")

        print("-" * 20)

        query3 = "Java的线程安全问题怎么解决？"
        result3 = faq_retriever.retrieve(query3)
        print(f"查询: '{query3}'")
        print(f"结果: {result3}")

    finally:
        db.close()


if __name__ == "__main__":
    main()
