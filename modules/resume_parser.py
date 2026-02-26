"""
简历解析模块
- 支持 PDF / DOCX / 纯文本输入
- 通过 LLM 提取结构化信息：技能、经验、教育、项目经历
- 自动识别简历中的「模糊项」和「缺失项」以触发补全对话
"""

import json
from typing import Optional
from openai import OpenAI
import config
from modules.llm_client import create_llm_client, chat_completion_with_retry


RESUME_PARSE_PROMPT = """你是一位专业的 HR 与简历分析专家。请将以下简历内容解析为结构化 JSON 格式。

要求：
1. 提取所有关键信息，翻译为中文（如果原文是英文）
2. 技能请尽量使用行业标准术语
3. 对于简历中模糊或缺失的维度，在 "gaps" 字段中标注

请严格按照以下 JSON 格式返回（不要添加任何其他文字）：
```json
{
  "basic_info": {
    "name": "姓名",
    "age": "年龄（如有）",
    "education_level": "最高学历",
    "years_of_experience": "工作年限（数字）",
    "current_role": "当前/最近职位",
    "current_industry": "当前行业"
  },
  "education": [
    {
      "school": "学校名称",
      "degree": "学位",
      "major": "专业",
      "year": "毕业年份"
    }
  ],
  "work_experience": [
    {
      "company": "公司名称",
      "role": "职位",
      "duration": "时长",
      "responsibilities": ["职责1", "职责2"],
      "achievements": ["成就1"]
    }
  ],
  "skills": {
    "technical": ["技术技能列表"],
    "soft": ["软技能列表"],
    "tools": ["工具/平台"],
    "languages": ["语言能力"]
  },
  "certifications": ["证书列表"],
  "interests": ["职业兴趣或目标（如简历中有体现）"],
  "gaps": [
    {
      "dimension": "缺失的维度名称",
      "description": "具体说明",
      "suggested_question": "建议向用户提问的问题"
    }
  ]
}
```

简历内容：
"""


def extract_text_from_pdf(file_path: str) -> str:
    import pdfplumber
    text = ""
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text += page_text + "\n"
    return text.strip()


def extract_text_from_docx(file_path: str) -> str:
    from docx import Document
    doc = Document(file_path)
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(file_path: str) -> str:
    ext = file_path.lower().rsplit(".", 1)[-1] if "." in file_path else ""
    if ext == "pdf":
        return extract_text_from_pdf(file_path)
    elif ext in ("docx", "doc"):
        return extract_text_from_docx(file_path)
    elif ext == "txt":
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    else:
        raise ValueError(f"不支持的文件格式: {ext}")


def parse_resume(resume_text: str, llm_client: Optional[OpenAI] = None) -> dict:
    """
    将简历文本解析为结构化数据。
    返回包含 basic_info, education, work_experience, skills, gaps 等字段的字典。
    """
    if llm_client is None:
        llm_client = create_llm_client()

    try:
        resp = chat_completion_with_retry(
            llm_client,
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": "你是一位简历解析专家。只返回 JSON，不要添加其他文字。"},
                {"role": "user", "content": RESUME_PARSE_PROMPT + resume_text},
            ],
            temperature=0.1,
        )
        content = resp.choices[0].message.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        return json.loads(content)
    except json.JSONDecodeError:
        return {"error": "简历解析返回格式异常", "raw": content}
    except Exception as e:
        return {"error": f"简历解析失败: {e}"}


def build_user_profile(resume_data: dict, mbti_result: dict) -> dict:
    """将简历结构化数据与 MBTI 测评结果合并为完整的用户画像"""
    profile = {
        "basic_info": resume_data.get("basic_info", {}),
        "education": resume_data.get("education", []),
        "work_experience": resume_data.get("work_experience", []),
        "skills": resume_data.get("skills", {}),
        "certifications": resume_data.get("certifications", []),
        "interests": resume_data.get("interests", []),
        "personality": {
            "mbti_type": mbti_result.get("type", ""),
            "mbti_label": mbti_result.get("label", ""),
            "strengths": mbti_result.get("strengths", []),
            "dimensions": mbti_result.get("dimensions", {}),
        },
        "gaps": resume_data.get("gaps", []),
    }
    return profile


def profile_to_query(profile: dict) -> str:
    """将用户画像转化为适合向量检索的查询文本"""
    parts = []

    basic = profile.get("basic_info", {})
    if basic.get("current_role"):
        parts.append(f"当前职位: {basic['current_role']}")
    if basic.get("current_industry"):
        parts.append(f"行业: {basic['current_industry']}")
    if basic.get("education_level"):
        parts.append(f"学历: {basic['education_level']}")

    skills = profile.get("skills", {})
    all_skills = skills.get("technical", []) + skills.get("soft", [])
    if all_skills:
        parts.append(f"核心技能: {', '.join(all_skills[:15])}")

    personality = profile.get("personality", {})
    if personality.get("mbti_type"):
        parts.append(f"性格类型: {personality['mbti_type']} ({personality.get('mbti_label', '')})")
        if personality.get("strengths"):
            parts.append(f"性格优势: {', '.join(personality['strengths'])}")

    interests = profile.get("interests", [])
    if interests:
        parts.append(f"职业兴趣: {', '.join(interests)}")

    return "\n".join(parts)
