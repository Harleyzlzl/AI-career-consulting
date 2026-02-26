"""
咨询历史管理模块
- 将会话以 JSON 文件形式存储在 history 目录
- 支持会话的保存、加载、列表、删除及反馈添加
- 自动处理 numpy 数组的 JSON 序列化
"""

import json
import os
import uuid
from datetime import datetime
from pathlib import Path

import config


# 历史记录存储目录
HISTORY_DIR = os.path.join(config.BASE_DIR, "history")


class _NumpyEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，将 numpy 数组转换为 list，以支持嵌入向量等数据的序列化"""

    def default(self, obj):
        try:
            import numpy as np
            if isinstance(obj, np.ndarray):
                return obj.tolist()
            if isinstance(obj, (np.integer, np.int64, np.int32)):
                return int(obj)
            if isinstance(obj, (np.floating, np.float64, np.float32)):
                return float(obj)
        except ImportError:
            pass
        return super().default(obj)


def _ensure_history_dir():
    """确保历史记录目录存在，不存在则自动创建"""
    Path(HISTORY_DIR).mkdir(parents=True, exist_ok=True)


def _session_path(session_id: str) -> str:
    """根据 session_id 返回对应的 JSON 文件路径"""
    return os.path.join(HISTORY_DIR, f"{session_id}.json")


def _json_dumps(obj) -> str:
    """使用支持 numpy 的编码器进行 JSON 序列化"""
    return json.dumps(obj, ensure_ascii=False, indent=2, cls=_NumpyEncoder)


def save_session(session_data: dict) -> str:
    """
    保存或更新咨询会话
    :param session_data: 会话数据字典，应包含 timestamp, resume_data, mbti_result,
                        career_plan, chat_history, feedback, status 等字段
    :return: session_id，若传入数据无 session_id 则自动生成 uuid
    """
    _ensure_history_dir()

    session_id = session_data.get("session_id")
    if not session_id:
        session_id = str(uuid.uuid4())
        session_data["session_id"] = session_id

    # 确保必要字段存在，未提供 timestamp 时自动生成
    session_data.setdefault("timestamp", datetime.now().isoformat())
    session_data.setdefault("name", "")
    session_data.setdefault("resume_data", {})
    session_data.setdefault("mbti_result", {})
    session_data.setdefault("career_plan", "")
    session_data.setdefault("chat_history", [])
    session_data.setdefault("feedback", {})
    session_data.setdefault("status", "in_progress")

    path = _session_path(session_id)
    with open(path, "w", encoding="utf-8") as f:
        f.write(_json_dumps(session_data))

    return session_id


def load_session(session_id: str) -> dict:
    """
    根据 session_id 加载会话数据
    :param session_id: 会话唯一标识
    :return: 会话数据字典
    :raises FileNotFoundError: 当对应会话文件不存在时
    """
    path = _session_path(session_id)
    if not os.path.exists(path):
        raise FileNotFoundError(f"会话不存在: {session_id}")

    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def list_sessions() -> list[dict]:
    """
    列出所有会话的摘要信息
    :return: 按时间倒序排列的会话摘要列表，每项包含 id, timestamp, name, mbti_type, status
    """
    _ensure_history_dir()

    sessions = []
    for filename in os.listdir(HISTORY_DIR):
        if not filename.endswith(".json"):
            continue
        session_id = filename[:-5]  # 去掉 .json
        path = _session_path(session_id)
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            continue

        # 优先使用用户命名的名称，否则从 resume_data 提取姓名
        name = (data.get("name") or "").strip()
        if not name:
            resume = data.get("resume_data", {}) or {}
            name = resume.get("name") or resume.get("姓名") or "未命名"

        # 从 mbti_result 提取类型
        mbti = data.get("mbti_result", {}) or {}
        mbti_type = mbti.get("mbti_type") or mbti.get("type") or ""

        sessions.append({
            "id": session_id,
            "timestamp": data.get("timestamp", ""),
            "name": name,
            "mbti_type": mbti_type,
            "status": data.get("status", "in_progress"),
        })

    # 按时间倒序（最新的在前）
    sessions.sort(key=lambda x: x["timestamp"], reverse=True)
    return sessions


def delete_session(session_id: str) -> None:
    """
    删除指定会话
    :param session_id: 会话唯一标识
    :raises FileNotFoundError: 当对应会话文件不存在时
    """
    path = _session_path(session_id)
    if not os.path.exists(path):
        raise FileNotFoundError(f"会话不存在: {session_id}")
    os.remove(path)


def add_feedback(session_id: str, rating: int, text: str) -> None:
    """
    为指定会话添加反馈
    :param session_id: 会话唯一标识
    :param rating: 评分
    :param text: 反馈文本
    :raises FileNotFoundError: 当对应会话文件不存在时
    """
    data = load_session(session_id)
    data["feedback"] = {"rating": rating, "text": text}
    save_session(data)
