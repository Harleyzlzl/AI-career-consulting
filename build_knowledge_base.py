"""
一键构建职业知识库
将 O*NET + ESCO 数据整合入 ChromaDB 向量库
用法：python build_knowledge_base.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from modules.knowledge_base import build_full_knowledge_base

if __name__ == "__main__":
    print("=" * 60)
    print("  AI 职业咨询系统 — 知识库构建工具")
    print("=" * 60)
    print()
    build_full_knowledge_base()
    print()
    print("构建完成！现在可以运行 `streamlit run app.py` 启动应用。")
