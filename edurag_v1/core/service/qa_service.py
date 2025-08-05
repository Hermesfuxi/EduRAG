# 核心问答服务
# core/service/qa_service.py
import os, sys
from typing import List, Dict, Any, AsyncGenerator
import uuid

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ...base import conf, logger
    from ..retrieval.hybrid_retriever import HybridRetriever
    from ..llm_client import LLMClient
    from ...db.clients import connect_to_milvus
    from ...db.repositories import ConversationRepository
except ImportError:
    # 当直接运行时使用绝对导入
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)

    from edurag_v1.base import conf, logger
    from edurag_v1.core.retrieval.hybrid_retriever import HybridRetriever
    from edurag_v1.core.llm_client import LLMClient
    from edurag_v1.db.clients import connect_to_milvus
    from edurag_v1.db.repositories import ConversationRepository


class QAService:
    """
    核心问答服务，负责协调检索、LLM生成和对话历史管理。
    """

    def __init__(self, hybrid_retriever: HybridRetriever, llm_client: LLMClient, conversation_repo: ConversationRepository):
        """
        初始化 QAService，通过依赖注入接收必要的组件。
        """
        self.hybrid_retriever = hybrid_retriever
        self.llm_client = llm_client
        self.conversation_repo = conversation_repo
        logger.info("QAService 初始化成功。")

    def _build_prompt(self, query: str, history: List[Dict[str, Any]], context: List[Dict[str, Any]]) -> str:
        """
        根据用户查询、历史记录和检索到的上下文构建 Prompt。
        """
        # 系统提示语
        system_prompt = "你是一个专业、严谨、有帮助的智能问答机器人。请根据提供的上下文和历史对话，准确、清晰地回答用户的问题。如果上下文和历史对话无法提供足够信息，请如实告知，不要编造答案。在回答结束时，列出你的信息来源。"

        # 构建历史对话部分
        history_str = ""
        if history:
            history_str = "历史对话：\n" + "\n".join([f"Q: {h['question']}\nA: {h['answer']}" for h in history]) + "\n\n"

        # 构建上下文部分
        context_str = ""
        if context:
            context_str = "参考上下文：\n"
            for i, doc in enumerate(context):
                context_str += f"来源 [{i + 1}] ({doc.get('source', '未知')}):\n{doc['content']}\n\n"

        # 完整的Prompt
        prompt = (
            f"{system_prompt}\n\n"
            f"{history_str}"
            f"{context_str}"
            f"用户问题：{query}"
        )

        logger.debug(f"构建完成的Prompt:\n{prompt}")
        return prompt

    async def generate_answer_stream(self, session_id: str, query: str) -> AsyncGenerator[str, None]:
        """
        处理用户的问答请求，并以流式方式生成答案。
        """
        logger.info(f"开始处理会话ID: {session_id} 的新请求，查询: '{query}'")

        full_answer = ""
        try:
            # 1. 获取对话历史
            history = self.conversation_repo.get_recent_history(session_id, limit=conf.HISTORY_LIMIT)

            # 2. 调用混合检索器获取上下文
            context = self.hybrid_retriever.retrieve(query)

            # 3. 构建 Prompt
            prompt = self._build_prompt(query, history, context)

            # 4. 调用 LLM 客户端，流式生成答案
            async for token in self.llm_client.generate_answer_stream(prompt):
                full_answer += token
                yield token

            # 5. 保存问答记录
            self.conversation_repo.add_conversation(session_id, query, full_answer)
            logger.info(f"会话 {session_id} 问答记录保存成功。")

        except Exception as e:
            logger.error(f"处理问答请求失败: {e}", exc_info=True)
            yield f"对不起，处理您的请求时发生了一个内部错误: {e}"


# 用于快速测试的 main 函数
async def main():
    """
    这是一个演示如何使用 QAService 的示例。
    """
    try:
        # 尝试相对导入（当作为模块导入时）
        from ..retrieval.hybrid_retriever import FaqRetriever, RagRetriever
        from ...db.clients import SessionLocal, disconnect_from_milvus
    except ImportError:
        # 当直接运行时使用绝对导入
        project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        print(project_base_url)
        if project_base_url not in sys.path:
            sys.path.insert(0, project_base_url)

        from edurag_v1.core.retrieval.faq_retriever import FaqRetriever
        from edurag_v1.core.retrieval.rag_retriever import RagRetriever
        from edurag_v1.db.clients import SessionLocal, disconnect_from_milvus

    # 1. 初始化所有依赖组件
    db = SessionLocal()
    connect_to_milvus()

    try:
        faq_retriever = FaqRetriever(db=db)
        rag_retriever = RagRetriever()
        hybrid_retriever = HybridRetriever(retrievers=[faq_retriever, rag_retriever])
        llm_client = LLMClient()
        conversation_repo = ConversationRepository(db=db)

        # 2. 初始化核心服务
        qa_service = QAService(
            hybrid_retriever=hybrid_retriever,
            llm_client=llm_client,
            conversation_repo=conversation_repo
        )

        # 3. 模拟一个会话
        session_id = str(uuid.uuid4())

        # 4. 模拟一个提问
        print(f"会话ID: {session_id}")
        query1 = "Python的GIL是什么？"
        print(f"用户提问: {query1}")
        print("系统回答:")
        async for token in qa_service.generate_answer_stream(session_id, query1):
            print(token, end="", flush=True)
        print()

    finally:
        db.close()
        disconnect_from_milvus()


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())