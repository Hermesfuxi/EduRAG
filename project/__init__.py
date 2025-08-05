# 在项目根目录的 __init__.py 或 main.py 中添加
import sys
import os
project_root = os.path.dirname(os.path.abspath(__file__))
if project_root not in sys.path:
    sys.path.insert(0, project_root)