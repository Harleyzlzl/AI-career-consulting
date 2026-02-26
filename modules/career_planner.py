"""
RAG 职业规划引擎
- 基于用户画像（简历+MBTI）进行向量检索
- 结合检索结果用 LLM 生成个性化职业路径规划
- 支持多轮对话追问
"""

import re
from datetime import datetime
from typing import Optional
from openai import OpenAI
from modules.knowledge_base import search_occupations
from modules.resume_parser import profile_to_query
from modules.llm_client import create_llm_client, chat_completion_with_retry
import config


CAREER_PLAN_SYSTEM_PROMPT = """你是一位拥有 20 年经验的职业规划专家（Certified Career Counselor），精通 MBTI 性格理论、
Holland 职业兴趣模型和劳动力市场趋势分析。

你的任务是基于用户的完整画像（简历 + MBTI 测评 + 知识库检索结果），为用户生成一份专业、可执行的职业发展路径规划。

规划报告要求：
1. **现状分析**：基于简历分析用户当前的职业位置、优势和局限
2. **性格匹配**：结合 MBTI 结果分析用户的职业性格特征和工作偏好
3. **推荐职业方向**（3 个）：每个方向包含
   - 职业名称与描述
   - 与用户的匹配度分析（技能、性格、经验三维度）
   - 该职业的发展前景
4. **首选路径详细规划**：
   - 短期目标（0-6 个月）：需要立即开始学习或准备的
   - 中期目标（6-18 个月）：需要积累的经验或取得的认证
   - 长期目标（2-5 年）：预期达到的职业阶段
5. **技能差距分析**：当前技能 vs 目标职位要求的技能差距
6. **具体行动建议**：可以立即执行的 3-5 个步骤

风格要求：
- 专业但不生硬，有温度和鼓励性
- 建议要具体、可操作，不要泛泛而谈
- 结合中国就业市场实际情况
"""


def _current_timestamp() -> str:
    """Return current datetime in YYYY-MM-DD HH:MM:SS format."""
    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")


def normalize_report_date(report_text: str) -> str:
    """
    Ensure report footer date always uses current timestamp.
    It replaces common date lines like:
    - 日期：2024年5月
    - 日期: 2026-02-26 15:04:05
    and appends a footer if missing.
    """
    text = (report_text or "").strip()
    if not text:
        return text

    target_date = _current_timestamp()
    date_line = f"日期：{target_date}"

    # Replace any existing date line.
    text = re.sub(
        r"(?im)^[ \t>*-]*\*?\s*日期\s*[：:]\s*.*$",
        date_line,
        text,
    )

    # Ensure footer has report generator line and normalized date line.
    if "报告生成" not in text:
        text += "\n\n---\n*报告生成：职业规划专家系统*"
    if "日期：" not in text and "日期:" not in text:
        text += f"\n*{date_line}*"

    return text


def generate_career_plan(
    user_profile: dict,
    llm_client: Optional[OpenAI] = None,
    n_search_results: int = 15,
) -> str:
    """
    生成完整的职业路径规划报告。

    流程：
    1. 将用户画像转化为检索 query
    2. 从向量知识库检索相关职业
    3. 将画像 + 检索结果组装为 prompt
    4. 调用 LLM 生成规划报告
    """
    if llm_client is None:
        llm_client = create_llm_client()

    query = profile_to_query(user_profile)

    print("正在检索相关职业信息...")
    try:
        results = search_occupations(query, n_results=n_search_results)
        retrieved_docs = results.get("documents", [[]])[0]
        retrieved_metas = results.get("metadatas", [[]])[0]
    except Exception as e:
        print(f"检索出错（将仅使用 LLM 知识）: {e}")
        retrieved_docs = []
        retrieved_metas = []

    user_prompt = _build_planning_prompt(user_profile, retrieved_docs, retrieved_metas)

    print("正在生成职业规划报告...")
    try:
        resp = chat_completion_with_retry(
            llm_client,
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": CAREER_PLAN_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
            max_tokens=4000,
        )
        content = resp.choices[0].message.content
        return normalize_report_date(content)
    except Exception as e:
        return f"职业规划生成失败：{e}"


def _build_planning_prompt(profile: dict, docs: list, metas: list) -> str:
    """组装职业规划的完整 prompt"""
    sections = []

    # 1. 用户基本信息
    basic = profile.get("basic_info", {})
    sections.append("## 用户基本信息")
    sections.append(f"- 当前职位：{basic.get('current_role', '未知')}")
    sections.append(f"- 所在行业：{basic.get('current_industry', '未知')}")
    sections.append(f"- 工作年限：{basic.get('years_of_experience', '未知')}")
    sections.append(f"- 最高学历：{basic.get('education_level', '未知')}")

    # 2. 教育背景
    education = profile.get("education", [])
    if education:
        sections.append("\n## 教育背景")
        for edu in education:
            sections.append(f"- {edu.get('school', '')} | {edu.get('degree', '')} | {edu.get('major', '')} | {edu.get('year', '')}")

    # 3. 工作经历
    experience = profile.get("work_experience", [])
    if experience:
        sections.append("\n## 工作经历")
        for exp in experience:
            sections.append(f"- **{exp.get('company', '')}** - {exp.get('role', '')} ({exp.get('duration', '')})")
            for resp_item in exp.get("responsibilities", [])[:3]:
                sections.append(f"  - {resp_item}")

    # 4. 技能清单
    skills = profile.get("skills", {})
    sections.append("\n## 技能清单")
    if skills.get("technical"):
        sections.append(f"- 技术技能：{', '.join(skills['technical'])}")
    if skills.get("soft"):
        sections.append(f"- 软技能：{', '.join(skills['soft'])}")
    if skills.get("tools"):
        sections.append(f"- 工具/平台：{', '.join(skills['tools'])}")

    # 5. MBTI 性格分析
    personality = profile.get("personality", {})
    if personality.get("mbti_type"):
        sections.append(f"\n## MBTI 性格测评结果")
        sections.append(f"- 类型：{personality['mbti_type']} ({personality.get('mbti_label', '')})")
        sections.append(f"- 核心优势：{', '.join(personality.get('strengths', []))}")
        dims = personality.get("dimensions", {})
        for dim_key, dim_data in dims.items():
            scores = dim_data.get("scores", {})
            sections.append(f"- {dim_data.get('name', dim_key)}：{dim_data.get('result', '')} (置信度 {dim_data.get('confidence', 0):.0%})")

    # 6. 知识库检索结果
    if docs:
        sections.append(f"\n## 知识库检索到的相关职业（共 {len(docs)} 条）")
        for i, (doc, meta) in enumerate(zip(docs[:10], metas[:10])):
            source = meta.get("source", "unknown")
            title = meta.get("title", "")
            sections.append(f"\n### 参考职业 {i+1}: {title} (来源: {source})")
            sections.append(doc[:500])

    # 7. 用户画像中的缺失项
    gaps = profile.get("gaps", [])
    if gaps:
        sections.append("\n## 简历中发现的待补充信息")
        for gap in gaps:
            sections.append(f"- {gap.get('dimension', '')}: {gap.get('description', '')}")

    sections.append("\n---")
    sections.append("请基于以上完整信息，生成一份详细的职业发展路径规划报告。")

    return "\n".join(sections)


def chat_followup(
    user_profile: dict,
    chat_history: list[dict],
    user_message: str,
    llm_client: Optional[OpenAI] = None,
) -> str:
    """
    处理用户的追问（多轮对话）。
    chat_history: [{"role": "user"/"assistant", "content": "..."}]
    """
    if llm_client is None:
        llm_client = create_llm_client()

    context_query = user_message
    try:
        results = search_occupations(context_query, n_results=5)
        extra_context = results.get("documents", [[]])[0]
    except Exception:
        extra_context = []

    system_msg = CAREER_PLAN_SYSTEM_PROMPT + "\n\n你正在与用户进行职业规划的后续对话。"
    if extra_context:
        system_msg += f"\n\n参考知识库信息：\n" + "\n---\n".join(extra_context[:3])

    profile_summary = profile_to_query(user_profile)
    system_msg += f"\n\n用户画像摘要：\n{profile_summary}"

    messages = [{"role": "system", "content": system_msg}]
    messages.extend(chat_history[-10:])
    messages.append({"role": "user", "content": user_message})

    try:
        resp = chat_completion_with_retry(
            llm_client,
            model=config.LLM_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"回答生成失败：{e}"
