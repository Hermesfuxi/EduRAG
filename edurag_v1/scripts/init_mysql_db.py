# scripts/init_db.py

import sys, os

from sqlalchemy.orm import Session
# 定义FAQ模型，便于脚本插入数据
from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
# 兼容SQLAlchemy 2.0的方式
try:
    from sqlalchemy.orm import declarative_base
except ImportError:
    # 兼容旧版本SQLAlchemy
    from sqlalchemy.ext.declarative import declarative_base

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ..base import conf
    from ..db.clients import SessionLocal, Base
    from ..db.models import Conversation
except ImportError:
    # 当直接运行时使用绝对导入
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)

    from edurag_v1.base import conf
    from edurag_v1.db.clients import SessionLocal, Base
    from edurag_v1.db.models import Conversation

# 创建一个临时Base用于FAQ模型
TempBase = declarative_base()


class FAQ(TempBase):
    __tablename__ = 'faqs'
    id = Column(Integer, primary_key=True, autoincrement=True)
    question = Column(String(512), nullable=False)
    answer = Column(Text, nullable=False)
    source = Column(String(255))
    created_at = Column(DateTime, server_default=func.now())


def create_tables(db: Session):
    """
    使用 SQLAlchemy 创建所有定义的表。
    """
    try:
        # 使用Base元数据创建所有表
        Base.metadata.create_all(bind=db.get_bind())
        TempBase.metadata.create_all(bind=db.get_bind())
        print("数据库表创建成功。")
    except Exception as e:
        print(f"创建数据库表失败: {e}")
        db.rollback()


def insert_faq_data(db: Session):
    """
    插入FAQ测试数据。
    """
    faqs = [
        ('Python中如何定义一个函数？', '在Python中，可以使用`def`关键字来定义函数。例如：`def my_function(): pass`。',
         'python'),
        ('什么是Python的GIL？',
         'GIL，即全局解释器锁（Global Interpreter Lock），是Python解释器中的一个机制，它确保同一时刻只有一个线程在执行Python字节码。',
         'python'),
        ('如何用Java创建线程？', '在Java中，可以通过两种方式创建线程：1.实现`Runnable`接口；2.继承`Thread`类。', 'java'),
        ('Java中的`==`和`equals`方法有什么区别？',
         '`==`用于比较两个对象的内存地址是否相同，而`equals()`方法用于比较两个对象的内容是否相同。', 'java'),
        ('Go语言的goroutine是什么？',
         'Goroutine是Go语言中轻量级的执行线程，由Go运行时管理。它比操作系统线程开销小得多，能实现高并发。', 'go'),
        ('Go语言如何实现并发？',
         'Go语言通过`goroutine`和`channel`来实现并发编程。`goroutine`用于执行并发任务，`channel`用于在`goroutine`之间进行通信。',
         'go'),
        ('黑马程序员的课程有哪些？',
         '黑马程序员提供了多种IT技术课程，包括Java、Python、前端、大数据、人工智能等，详情请访问官网。', '通用'),
        ('黑马程序员的学费是多少？', '学费根据不同的课程和学习模式有所不同，建议直接咨询课程顾问获取最准确的信息。',
         '通用'),
    ]

    for q, a, s in faqs:
        faq_entry = FAQ(question=q, answer=a, source=s)
        db.add(faq_entry)

    try:
        db.commit()
        print("FAQ测试数据插入成功。")
    except Exception as e:
        db.rollback()
        print(f"插入FAQ数据失败: {e}")


if __name__ == '__main__':
    # 获取数据库会话
    db: Session = SessionLocal()
    try:
        # 创建表
        create_tables(db)
        # 插入FAQ数据
        insert_faq_data(db)
    finally:
        db.close()
        print("脚本执行完毕，数据库会话已关闭。")