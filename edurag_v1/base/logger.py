# 日志工具
# base/logger.py

import logging
import os
from logging.handlers import RotatingFileHandler
import sys
from .config import conf

# 获取日志记录器实例
logger = logging.getLogger('edurag')
logger.setLevel(conf.LOG_LEVEL.upper())

# 清除已有的 handler，防止重复配置
if logger.hasHandlers():
    logger.handlers.clear()

# 定义日志格式
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# --- 文件处理器 ---
# 使用 RotatingFileHandler 实现日志轮转
os.makedirs(os.path.dirname(conf.LOG_FILE), exist_ok=True)
file_handler = RotatingFileHandler(
    conf.LOG_FILE,
    maxBytes=conf.LOG_MAX_BYTES,  # 最大 5MB
    backupCount=conf.LOG_BACKUP_COUNT, # 保留 3 个备份文件
    encoding='utf-8'
)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# --- 控制台处理器 ---
# 使用 StreamHandler 将日志输出到控制台
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

# 示例：记录一条配置信息，确认日志系统正常工作
logger.info("日志系统初始化完成，日志级别设置为: %s", conf.LOG_LEVEL)