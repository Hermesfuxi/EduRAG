# edurag_v1/db/base.py
# 数据库Base类定义，用于避免循环导入

from sqlalchemy.orm import declarative_base

# 声明 ORM 模型基类
Base = declarative_base()