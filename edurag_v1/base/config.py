# 配置管理
import os
from dotenv import load_dotenv, find_dotenv

# 从环境变量中获取要加载的 .env 文件名，默认为 .env.dev(本地开发)、.env.prod(生产环境)
dotenv_path = os.getenv('DOTENV_FILE', '.env.dev')
# 自动向上查找 .env 文件
dotenv_path = find_dotenv(filename=dotenv_path)
print(f"Loading environment from {dotenv_path}")
load_dotenv(dotenv_path=dotenv_path)
# 加载 .env 文件中的环境变量
# load_dotenv(dotenv_path=dotenv_path)

class Config:
    """
    配置类，从环境变量或 .env 文件加载所有系统配置。
    """
    def __init__(self):
        self.BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        # --- 数据库配置 ---
        self.MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
        self.MYSQL_PORT = int(os.getenv("MYSQL_PORT", 3306))
        self.MYSQL_USER = os.getenv("MYSQL_USER", "root")
        self.MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
        self.MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "edurag_db")

        self.REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
        self.REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
        self.REDIS_PASSWORD = os.getenv("REDIS_PASSWORD")
        self.REDIS_DB = int(os.getenv("REDIS_DB", 0))

        # --- LLM 和向量库配置 ---
        self.DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "your_dashscope_api_key")
        self.DASHSCOPE_BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.LLM_MODEL = os.getenv("LLM_MODEL", "qwen-max")
        self.MILVUS_HOST = os.getenv("MILVUS_HOST", "localhost")
        self.MILVUS_PORT = os.getenv("MILVUS_PORT", "19530")
        self.MILVUS_DATABASE_NAME = os.getenv("MILVUS_DATABASE_NAME", "edurag_milvus_db")
        self.MILVUS_COLLECTION_NAME = os.getenv("MILVUS_COLLECTION_NAME", "edu_documents")

        # --- RAG 和数据处理配置 ---
        self.PARENT_CHUNK_SIZE = int(os.getenv("PARENT_CHUNK_SIZE", 1000))
        self.CHILD_CHUNK_SIZE = int(os.getenv("CHILD_CHUNK_SIZE", 250))
        self.CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 50))
        self.VALID_SOURCES = os.getenv("VALID_SOURCES", "python,java,go").split(',')
        self.FAQ_THRESHOLD = float(os.getenv("FAQ_THRESHOLD", 0.85))
        self.HISTORY_LIMIT = int(os.getenv("HISTORY_LIMIT", 50))
        self.RAG_TOP_K = int(os.getenv("RAG_TOP_K", 10))

        # --- 日志配置 ---
        self.LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
        self.LOG_FILE = os.path.join(self.BASE_DIR, 'logs', 'app.log')
        self.LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", 1024 * 1024 * 5))  # 5 MB
        self.LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", 5))

    def __repr__(self):
        """提供一个有用的表示，便于调试"""
        return f"<Config object>"

# 实例化配置对象，以便在其他模块中导入和使用
conf = Config()

if __name__ == '__main__':
    print(conf.BASE_DIR)
    print(conf.MYSQL_PASSWORD)
    print(conf.REDIS_PASSWORD)
    print(conf.DASHSCOPE_API_KEY)