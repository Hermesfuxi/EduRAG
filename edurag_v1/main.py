# 命令行入口
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, WebSocket
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.websockets import WebSocketState

# 将项目根目录添加到 sys.path
import sys, os, asyncio
project_base_url = os.path.dirname(os.path.dirname(__file__))
print(project_base_url)
if project_base_url not in sys.path:
    sys.path.insert(0, project_base_url)

from edurag_v1.base.config import conf
from edurag_v1.base.logger import logger
from edurag_v1.db.clients import get_db_session, connect_to_milvus, disconnect_from_milvus
from edurag_v1.db.repositories import ConversationRepository
from edurag_v1.core.llm_client import LLMClient
from edurag_v1.core.retrieval.hybrid_retriever import HybridRetriever
from edurag_v1.core.retrieval.faq_retriever import FaqRetriever
from edurag_v1.core.retrieval.rag_retriever import RagRetriever
from edurag_v1.core.service.qa_service import QAService


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理器，处理启动和关闭事件。
    """
    # 启动时执行
    connect_to_milvus()
    logger.info("FastAPI 应用启动成功。")

    yield  # 应用运行期间

    # 关闭时执行
    disconnect_from_milvus()
    logger.info("FastAPI 应用已关闭。")


# 创建 FastAPI 应用实例，使用 lifespan 参数
app = FastAPI(
    title="EduRAG API",
    description="An educational Retrieval-Augmented Generation system API.",
    version="1.0.0",
    lifespan=lifespan  # 使用 lifespan 替代 on_event
)

# 配置 CORS，允许所有来源访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加静态文件服务，将 'static' 目录映射到 URL '/static'
app.mount("/static", StaticFiles(directory=os.path.join(project_base_url, 'edurag_v1', "static")), name="static")

# --- 依赖注入函数 ---
def get_qa_service(db_session=Depends(get_db_session)):
    """
    FastAPI 依赖注入函数，创建并返回 QAService 实例。
    """
    faq_retriever = FaqRetriever(db=db_session, threshold=conf.FAQ_THRESHOLD)
    rag_retriever = RagRetriever(max_k=conf.RAG_TOP_K)
    hybrid_retriever = HybridRetriever(retrievers=[faq_retriever, rag_retriever])
    llm_client = LLMClient()
    conversation_repo = ConversationRepository(db=db_session)
    return QAService(hybrid_retriever=hybrid_retriever, llm_client=llm_client, conversation_repo=conversation_repo)

def get_conversation_repository(db_session=Depends(get_db_session)):
    """
    FastAPI 依赖注入函数，创建并返回 ConversationRepository 实例。
    """
    return ConversationRepository(db=db_session)


# --- API 端点 ---
@app.get("/health", summary="健康检查", tags=["系统"])
async def health_check():
    """
    简单的健康检查端点。
    """
    return {"status": "ok"}

# 新增一个根路由，用于返回静态页面
@app.get("/", tags=["系统"])
async def get_index():
    with open("edurag_v1/static/index.html", "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())

@app.get("/api/history", tags=["对话"])
async def get_all_sessions(repo: ConversationRepository = Depends(get_conversation_repository)):
    """
    获取所有对话会话的列表。
    """
    # 假设 ConversationRepository 已经有方法可以获取所有会话的第一个问题
    history_sessions = repo.get_all_sessions_first_message()
    return [{"session_id": session_id, "first_question": first_q} for session_id, first_q in history_sessions]


@app.get("/api/history/{session_id}", tags=["对话"])
async def get_session_history(session_id: str, repo: ConversationRepository = Depends(get_conversation_repository)):
    """
    获取指定会话ID的完整对话历史。
    """
    history = repo.get_all_history(session_id)
    return {"history": history}


@app.websocket("/ws/chat/{session_id}")
async def websocket_chat_endpoint(
    websocket: WebSocket,
    session_id: str,
    qa_service: QAService = Depends(get_qa_service)
):
    """
    WebSocket 聊天端点，用于多轮对话。
    """
    await websocket.accept()
    logger.info(f"新的 WebSocket 连接建立，会话ID: {session_id}")

    try:
        while True:
            data = await websocket.receive_text()
            try:
                request_data = json.loads(data)
                question = request_data.get("question")
                if not question:
                    await websocket.send_text("Error: 'question' field is required.")
                    continue

                async for token in qa_service.generate_answer_stream(session_id, question):
                    await websocket.send_text(token)

            except json.JSONDecodeError:
                await websocket.send_text("Error: Invalid JSON format.")
            except Exception as e:
                logger.error(f"WebSocket 消息处理失败: {e}")
                await websocket.send_text(f"Error: {e}")

    except asyncio.CancelledError:
        logger.info(f"WebSocket 连接 {session_id} 已断开。")
    except Exception as e:
        logger.error(f"WebSocket 连接 {session_id} 发生错误: {e}")
    finally:
        # 检查连接状态，避免重复关闭
        if websocket.client_state != WebSocketState.DISCONNECTED:
            await websocket.close()
