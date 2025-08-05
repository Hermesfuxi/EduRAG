# edurag_v1/db/clients.py
# 数据库客户端（MySQLClient, RedisClient）
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from redis import Redis, ConnectionPool
from pymilvus import connections, utility
from typing import Generator

# 导入Base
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

# 替换原来的相对导入
try:
    # 尝试相对导入（当作为模块导入时）
    from ..base import Config, logger
except ImportError:
    # 当直接运行时使用绝对导入
    import sys, os
    project_base_url = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
    print(project_base_url)
    if project_base_url not in sys.path:
        sys.path.insert(0, project_base_url)
    from edurag_v1.base import Config, logger

# 导入模型（在函数内部导入，避免循环导入）
def get_models():
    """延迟导入模型，避免循环导入"""
    try:
        from .models import Conversation, FAQ
    except ImportError:
        import sys, os
        if project_base_url not in sys.path:
            sys.path.insert(0, project_base_url)
        from edurag_v1.db.models import Conversation, FAQ
    return Conversation, FAQ

conf = Config()

# --- 1. MySQL 客户端 (使用 SQLAlchemy 连接池) ---

# 构建 MySQL 连接字符串
DATABASE_URL = (
    f"mysql+pymysql://{conf.MYSQL_USER}:{conf.MYSQL_PASSWORD}@"
    f"{conf.MYSQL_HOST}:{conf.MYSQL_PORT}/{conf.MYSQL_DATABASE}"
)

# 创建 SQLAlchemy 引擎，配置连接池
# pool_size: 连接池大小，max_overflow: 溢出连接数
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # 启用连接预检查，自动处理失效连接
    pool_size=10,
    max_overflow=20
)

# 创建 SessionMaker 工厂，用于生成数据库会话
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db_session() -> Generator[Session, None, None]:
    """
    FastAPI 依赖注入函数：获取一个数据库会话。
    使用 with 语句确保会话在请求结束后自动关闭，即使发生异常。
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        logger.debug("MySQL 会话已关闭。")

# --- 2. Redis 客户端 (使用连接池) ---

# 创建 Redis 连接池
redis_pool = ConnectionPool(
    host=conf.REDIS_HOST,
    port=conf.REDIS_PORT,
    db=conf.REDIS_DB,
    password=conf.REDIS_PASSWORD,
    decode_responses=True # 自动将响应解码为字符串
)

def get_redis_client() -> Redis:
    """
    获取一个 Redis 客户端实例。
    """
    return Redis(connection_pool=redis_pool)

# --- 3. Milvus 客户端 ---

def connect_to_milvus():
    """
    连接到 Milvus 向量数据库。
    """
    try:
        # 检查是否已存在连接
        if not connections.has_connection("default"):
            connections.connect(
                alias="default",
                host=conf.MILVUS_HOST,
                port=conf.MILVUS_PORT,
                db_name=conf.MILVUS_DATABASE_NAME
            )
        logger.info("Milvus 连接成功。")
    except Exception as e:
        logger.error(f"Milvus 连接失败: {e}")
        # 如果连接失败，抛出异常以阻止程序继续
        raise

def disconnect_from_milvus():
    """
    断开与 Milvus 的连接。
    """
    try:
        if connections.has_connection("default"):
            connections.disconnect("default")
            logger.info("Milvus 连接已断开。")
    except Exception as e:
        logger.error(f"Milvus 断开连接失败: {e}")

# 在程序启动时连接 Milvus
connect_to_milvus()

# 确保在程序退出时断开 Milvus 连接 (可以在 FastAPI 的 lifespan 事件中调用)
# @app.on_event("shutdown")
# async def shutdown_event():
#     disconnect_from_milvus()

def test_mysql_connection():
    """
    测试MySQL数据库连接和基本操作
    """
    print("开始测试MySQL数据库连接...")

    # 测试1: 检查数据库连接
    try:
        db_generator = get_db_session()
        db: Session = next(db_generator)
        print("✓ 数据库连接成功")

        # 导入模型
        Conversation, FAQ = get_models()

        # 测试2: 创建表（如果不存在）
        try:
            Base.metadata.create_all(bind=engine)
            print("✓ 数据库表检查/创建成功")
        except Exception as e:
            print(f"✗ 创建表时出错: {e}")

        # 测试3: 插入测试数据
        try:
            # 创建测试对话记录
            test_conversation = Conversation(
                session_id="test_session_001",
                question="这是一个测试问题？",
                answer="这是对应的测试答案。"
            )
            db.add(test_conversation)

            # 创建测试FAQ
            test_faq = FAQ(
                question="如何进行MySQL测试？",
                answer="通过创建测试连接和执行基本操作来测试MySQL。",
                source="测试文档"
            )
            db.add(test_faq)

            db.commit()
            print("✓ 测试数据插入成功")

            # 测试4: 查询测试数据
            conversation_count = db.query(Conversation).count()
            faq_count = db.query(FAQ).count()
            print(f"✓ 当前对话记录总数: {conversation_count}")
            print(f"✓ 当前FAQ总数: {faq_count}")

            # 查询刚刚插入的记录
            latest_conversation = db.query(Conversation).order_by(Conversation.id.desc()).first()
            if latest_conversation:
                print(f"✓ 最新对话记录: {latest_conversation}")

            latest_faq = db.query(FAQ).order_by(FAQ.id.desc()).first()
            if latest_faq:
                print(f"✓ 最新FAQ记录: {latest_faq}")

            # 测试5: 删除测试数据（可选）
            if latest_conversation:
                db.delete(latest_conversation)
            if latest_faq:
                db.delete(latest_faq)
            db.commit()
            print("✓ 测试数据清理成功")

        except Exception as e:
            db.rollback()
            print(f"✗ 数据操作测试失败: {e}")

        finally:
            # 关闭数据库连接
            db.close()
            print("✓ 数据库会话已关闭")

    except Exception as e:
        print(f"✗ 数据库连接测试失败: {e}")


def test_mysql_engine():
    """
    测试数据库引擎连接
    """
    print("\n开始测试数据库引擎...")
    try:
        # 测试连接
        with engine.connect() as connection:
            result = connection.execute("SELECT 1")
            print(f"✓ 引擎连接成功，测试查询结果: {result.fetchone()}")
    except Exception as e:
        print(f"✗ 引擎连接测试失败: {e}")

if __name__ == '__main__':
    config = Config()

    print("MySQL数据库测试")
    print("=" * 50)

    # 运行测试
    test_mysql_engine()
    test_mysql_connection()

    print("\n" + "=" * 50)
    print("MySQL测试完成")

    connect_to_milvus()
    logger.info("Milvus 连接成功。")
    logger.info(f"Milvus 版本: {utility.get_server_version()}")
    logger.info(f"Milvus 集合: {utility.list_collections()}")