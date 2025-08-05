# LLM客户端封装
# core/llm_client.py

from openai import AsyncOpenAI
from openai.types.chat import ChatCompletionChunk
from typing import AsyncGenerator
import asyncio

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ..base import conf, logger
except ImportError:
    # 当直接运行时使用绝对导入
    import sys, os
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)
    from edurag_v1.base import conf, logger

class LLMClient:
    """
    封装大语言模型（LLM）API调用的客户端。
    """

    def __init__(self):
        """
        初始化LLM客户端，从配置中加载API密钥和基础URL。
        """
        self.client = None
        self._init_client()
        logger.info("LLMClient 初始化成功。")

    def _init_client(self):
        """
        初始化 OpenAI 客户端，连接到 DashScope API。
        """
        try:
            self.client = AsyncOpenAI(
                api_key=conf.DASHSCOPE_API_KEY,
                base_url=conf.DASHSCOPE_BASE_URL
            )
            # 尝试调用一个简单API来验证连接
            # await self.client.models.list()  # 这里不能用 await，因为在同步方法中
            logger.info("OpenAI 客户端已成功配置。")
        except Exception as e:
            logger.error(f"OpenAI 客户端初始化失败: {e}")
            raise RuntimeError(f"LLM 客户端初始化失败: {e}")

    async def generate_answer_stream(self, prompt: str) -> AsyncGenerator[str, None]:
        """
        以异步流式方式调用LLM API生成答案。
        """
        try:
            # 异步创建聊天完成请求，启用流式输出
            stream = await self.client.chat.completions.create(
                model=conf.LLM_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个有用的助手。"},
                    {"role": "user", "content": prompt},
                ],
                stream=True,
                timeout=60
            )

            # 遍历流式输出
            async for chunk in stream:
                if isinstance(chunk, ChatCompletionChunk):
                    content = chunk.choices[0].delta.content
                    if content:
                        yield content
        except Exception as e:
            logger.error(f"LLM API调用失败: {e}")
            # 在流式输出中通过 yield 返回错误信息
            yield f"对不起，我遇到了一些问题: {e}"

    async def generate_answer_sync(self, prompt: str) -> str:
        """
        同步调用LLM API生成完整答案。
        """
        try:
            completion = await self.client.chat.completions.create(
                model=conf.LLM_MODEL,
                messages=[
                    {"role": "system", "content": "你是一个有用的助手。"},
                    {"role": "user", "content": prompt},
                ],
                stream=False,
                timeout=60
            )
            return completion.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM API调用失败: {e}")
            return f"对不起，我遇到了一些问题: {e}"


# 用于快速测试的 main 函数
async def main():
    """
    测试 LLMClient 的流式和同步功能。
    """
    llm_client = LLMClient()
    test_prompt = "介绍一下黑马程序员的课程"

    print("--- 同步生成答案 ---")
    sync_answer = await llm_client.generate_answer_sync(test_prompt)
    print(sync_answer)

    print("\n--- 流式生成答案 ---")
    async for token in llm_client.generate_answer_stream(test_prompt):
        print(token, end="", flush=True)
    print()  # 换行


if __name__ == "__main__":
    # 确保项目根目录在 sys.path 中以便正确导入
    import sys
    import os

    sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

    # 运行测试
    asyncio.run(main())