# edurag_v1/db/models.py
# 数据库 ORM 模型（如 SQLAlchemy）
from sqlalchemy import Column, Integer, String, Text, DateTime, Index
from sqlalchemy.sql import func

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from .base import Base
except ImportError:
    # 当直接运行时使用绝对导入
    import sys, os
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)
    from edurag_v1.db.base import Base

class Conversation(Base):
    """
    MySQL 中用于存储对话历史的 ORM 模型。
    """
    __tablename__ = 'conversations'
    __table_args__ = {'extend_existing': True}

    # 对话记录的唯一ID，自增主键
    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # 用户的会话ID，用于标识同一会话中的所有对话
    session_id = Column(String(36), nullable=False, index=True, comment='会话ID')

    # 用户提出的问题
    question = Column(Text, nullable=False, comment='用户问题')

    # 系统生成的回答
    answer = Column(Text, nullable=False, comment='系统回答')

    # 对话记录的创建时间，使用数据库时间戳
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), comment='创建时间')

    def __repr__(self):
        """
        提供一个有用的模型表示，便于调试。
        """
        return f"<Conversation(id='{self.id}', session_id='{self.session_id}', question='{self.question[:30]}...')>"

# 数据库中定义的索引
# 确保在会话ID上创建索引，可以显著提高根据 session_id 检索历史记录的性能。
Index('idx_session_id', Conversation.session_id)

class FAQ(Base):
    """
    MySQL 中用于存储常见问题及答案的 ORM 模型。
    """
    __tablename__ = 'faqs'
    __table_args__ = {'extend_existing': True}

    id = Column(Integer, primary_key=True, autoincrement=True)
    question = Column(String(512), nullable=False, comment='常见问题')
    answer = Column(Text, nullable=False, comment='标准答案')
    source = Column(String(255), comment='问题来源/学科分类')
    created_at = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<FAQ(id='{self.id}', question='{self.question[:30]}...')>"


# 测试
if __name__ == '__main__':
    from edurag_v1.db.clients import get_db_session
    db_session_generator = get_db_session()
    db1 = next(db_session_generator)  # 获取生成器中的 session 对象
    faq = FAQ(question='如何使用？', answer='请先注册，然后登录。', source='用户手册')
    db1.add(faq)
    db1.commit()
    db1.close()
