# 数据库操作仓库（ConversationRepository）
# db/repositories.py
import sys, os, datetime
from sqlalchemy.orm import Session, InstrumentedAttribute
from sqlalchemy import desc, func
from typing import List, Dict, Any, Tuple

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ..base import Config, logger
    from .models import Conversation
except ImportError:
    # 当直接运行时使用绝对导入
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)

    from edurag_v1.base import Config, logger
    from edurag_v1.db.models import Conversation


class ConversationRepository:
    """
    用于封装所有对话历史数据库操作的仓库。
    """

    def __init__(self, db: Session):
        """
        初始化仓库，注入一个 SQLAlchemy 数据库会话。
        """
        self.db = db
        logger.info("ConversationRepository 初始化成功。")

    def add_conversation(self, session_id: str, question: str, answer: str) -> Conversation:
        """
        向数据库添加一条新的对话记录。
        """
        try:
            new_entry = Conversation(
                session_id=session_id,
                question=question,
                answer=answer
            )
            self.db.add(new_entry)
            self.db.commit()
            self.db.refresh(new_entry)
            logger.info(f"会话 {session_id} 历史记录添加成功。")
            return new_entry
        except Exception as e:
            self.db.rollback()
            logger.error(f"添加对话记录失败: {e}")
            raise

    def get_recent_history(self, session_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """
        根据会话ID获取最近的N轮对话历史。
        返回的格式为字典列表，以便于上层服务使用。
        """
        try:
            # 查询最近的 N 条记录，并按时间倒序排列
            history_models = self.db.query(Conversation) \
                .filter(Conversation.session_id == session_id) \
                .order_by(desc(Conversation.timestamp)) \
                .limit(limit) \
                .all()

            # 将查询结果转换为字典列表，并按时间正序排列
            history = [
                {
                    "question": entry.question,
                    "answer": entry.answer,
                    "timestamp": entry.timestamp.isoformat() if isinstance(entry.timestamp, datetime.datetime) else str(
                        entry.timestamp)
                }
                for entry in history_models
            ]

            history.reverse()
            logger.debug(f"获取会话 {session_id} 最近 {len(history)} 条历史记录成功。")
            return history
        except Exception as e:
            logger.error(f"获取对话历史失败: {e}")
            return []

    def get_all_history(self, session_id: str) -> list[dict[str, InstrumentedAttribute]]:
        """
        获取指定会话ID的所有对话历史。
        """
        records = self.db.query(Conversation) \
            .filter(Conversation.session_id == session_id) \
            .order_by(Conversation.timestamp) \
            .all()
        return [{"question": r.question, "answer": r.answer} for r in records]

    def get_all_sessions_first_message(self) -> List[Tuple[str, str]]:
        """
        获取所有会话的列表，每个会话只返回第一个问题作为标题。
        """
        # 查询每个 session_id 的第一条记录
        subquery = self.db.query(
            Conversation.session_id,
            func.min(Conversation.timestamp).label("min_timestamp")
        ).group_by(Conversation.session_id).subquery()

        records = self.db.query(Conversation.session_id, Conversation.question) \
            .join(subquery, subquery.c.session_id == Conversation.session_id) \
            .filter(subquery.c.min_timestamp == Conversation.timestamp) \
            .order_by(subquery.c.min_timestamp.desc()) \
            .all()

        return records

    def clear_history(self, session_id: str) -> bool:
        """
        删除指定会话ID的所有历史记录。
        """
        try:
            # 删除所有匹配会话ID的记录
            self.db.query(Conversation).filter(Conversation.session_id == session_id).delete()
            self.db.commit()
            logger.info(f"会话 {session_id} 的历史记录已清除。")
            return True
        except Exception as e:
            self.db.rollback()
            logger.error(f"清除会话 {session_id} 历史记录失败: {e}")
            return False

    def cleanup_old_history(self, session_id: str, limit: int = 5):
        """
        保留最新的 N 条记录，删除其余旧记录。
        该方法可以在 add_conversation 后调用，以保持数据量可控。
        """
        try:
            # 找到需要保留的记录ID
            retained_ids = self.db.query(Conversation.id) \
                .filter(Conversation.session_id == session_id) \
                .order_by(desc(Conversation.timestamp)) \
                .limit(limit) \
                .scalar_subquery()  # 改为 scalar_subquery()

            # 删除不在保留列表中的旧记录
            self.db.query(Conversation) \
                .filter(Conversation.session_id == session_id) \
                .filter(Conversation.id.notin_(retained_ids)) \
                .delete(synchronize_session=False)

            self.db.commit()
            logger.debug(f"会话 {session_id} 的旧历史记录已清理，仅保留最近 {limit} 条。")
        except Exception as e:
            self.db.rollback()
            logger.error(f"清理旧对话历史失败: {e}")
            raise
