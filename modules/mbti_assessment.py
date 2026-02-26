"""
MBTI 性格测评模块
- 标准题库 48 题（每维度 12 题）
- 支持根据简历内容用 LLM 动态生成个性化补充问题
- 评分与类型判定
"""

import json
from typing import Optional
from openai import OpenAI
import config
from modules.llm_client import create_llm_client, chat_completion_with_retry

MBTI_QUESTIONS = [
    # ===== E/I 能量方向 (12题) =====
    {"id": 1, "dim": "EI", "text": "周末你更倾向于？",
     "options": {"A": "参加朋友聚会或社交活动", "B": "在家安静地看书或独处"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 2, "dim": "EI", "text": "团队讨论中，你通常会？",
     "options": {"A": "积极发言，喜欢碰撞想法", "B": "先思考再发言，更喜欢深思熟虑"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 3, "dim": "EI", "text": "长时间社交后，你会感到？",
     "options": {"A": "充满能量，很兴奋", "B": "有些疲惫，需要独处充电"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 4, "dim": "EI", "text": "面对新环境，你通常会？",
     "options": {"A": "主动结交新朋友", "B": "先观察环境，慢慢融入"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 5, "dim": "EI", "text": "你觉得最好的工作方式是？",
     "options": {"A": "开放式办公，随时和同事交流", "B": "安静的独立空间，专注工作"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 6, "dim": "EI", "text": "别人通常形容你是？",
     "options": {"A": "热情、健谈的人", "B": "沉稳、深思的人"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 7, "dim": "EI", "text": "你更喜欢的沟通方式是？",
     "options": {"A": "面对面交谈或电话沟通", "B": "文字消息或邮件"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 8, "dim": "EI", "text": "解决工作难题时，你倾向于？",
     "options": {"A": "找同事一起头脑风暴", "B": "自己先深入研究再讨论"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 9, "dim": "EI", "text": "参加行业会议或培训时，你会？",
     "options": {"A": "积极社交，交换名片认识人脉", "B": "专注听讲，会后再私下联系感兴趣的人"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 10, "dim": "EI", "text": "压力大的时候，你更希望？",
     "options": {"A": "约朋友出去吃饭聊天缓解", "B": "一个人待着消化情绪"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 11, "dim": "EI", "text": "你理想的午餐时间是？",
     "options": {"A": "和同事一起吃饭聊天", "B": "独自安静地吃完然后休息一会"}, "scoring": {"A": "E", "B": "I"}},
    {"id": 12, "dim": "EI", "text": "你的朋友圈特点是？",
     "options": {"A": "朋友很多，来自各个圈子", "B": "朋友不多但关系都很深"}, "scoring": {"A": "E", "B": "I"}},

    # ===== S/N 信息获取 (12题) =====
    {"id": 13, "dim": "SN", "text": "学习新知识时，你更喜欢？",
     "options": {"A": "循序渐进，从具体事例入手", "B": "先了解整体框架和理论"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 14, "dim": "SN", "text": "描述一件事情时，你倾向于？",
     "options": {"A": "注重细节和具体事实", "B": "描绘整体画面和可能性"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 15, "dim": "SN", "text": "工作中你更关注？",
     "options": {"A": "当前实际需要解决的问题", "B": "未来的趋势和潜在机遇"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 16, "dim": "SN", "text": "你更信赖？",
     "options": {"A": "自己的亲身经验", "B": "自己的直觉和第六感"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 17, "dim": "SN", "text": "阅读一本书时，你更偏好？",
     "options": {"A": "实用类、操作性强的内容", "B": "充满想象力和创意的内容"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 18, "dim": "SN", "text": "面对一个项目，你首先会？",
     "options": {"A": "收集数据和事实", "B": "构思创新方案和可能性"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 19, "dim": "SN", "text": "你认为更有价值的能力是？",
     "options": {"A": "脚踏实地的执行力", "B": "富有远见的想象力"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 20, "dim": "SN", "text": "写报告或做汇报时，你偏好？",
     "options": {"A": "列出详细的数据和事实支撑", "B": "重点阐述愿景和战略方向"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 21, "dim": "SN", "text": "对于已经运行良好的流程，你会？",
     "options": {"A": "保持现状，没问题就不改", "B": "思考有没有更好的优化方式"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 22, "dim": "SN", "text": "与人沟通时你更注意？",
     "options": {"A": "对方说了什么具体内容", "B": "对方话语背后的潜台词和弦外之音"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 23, "dim": "SN", "text": "你在选择职业时更看重？",
     "options": {"A": "稳定可靠的发展路径", "B": "充满可能性和创新空间"}, "scoring": {"A": "S", "B": "N"}},
    {"id": 24, "dim": "SN", "text": "别人评价你的工作风格是？",
     "options": {"A": "细致、务实、靠谱", "B": "有创意、有想法、脑洞大"}, "scoring": {"A": "S", "B": "N"}},

    # ===== T/F 决策方式 (12题) =====
    {"id": 25, "dim": "TF", "text": "做决策时，你更看重？",
     "options": {"A": "逻辑分析和客观事实", "B": "对人的影响和情感因素"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 26, "dim": "TF", "text": "朋友做了你认为错误的决定，你会？",
     "options": {"A": "直接指出问题，给出理性建议", "B": "先表示理解，委婉地提出看法"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 27, "dim": "TF", "text": "团队冲突中，你更倾向于？",
     "options": {"A": "分析问题根源，找出最优解", "B": "协调各方感受，维持和谐"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 28, "dim": "TF", "text": "你认为好的领导者应该？",
     "options": {"A": "公正客观，以结果为导向", "B": "有同理心，关心团队成员"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 29, "dim": "TF", "text": "别人给你反馈时，你更希望？",
     "options": {"A": "直接了当地指出优缺点", "B": "先肯定优点，再温和地提建议"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 30, "dim": "TF", "text": "评价他人工作时，你更注重？",
     "options": {"A": "工作成果和效率", "B": "付出的努力和态度"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 31, "dim": "TF", "text": "你更认同哪句话？",
     "options": {"A": "真理比面子更重要", "B": "方式比道理更重要"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 32, "dim": "TF", "text": "需要裁员时，你会更倾向于？",
     "options": {"A": "根据绩效数据做客观决定", "B": "综合考虑每个人的家庭和情感情况"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 33, "dim": "TF", "text": "讨论方案时你觉得更重要的是？",
     "options": {"A": "方案是否合理有效", "B": "团队成员是否认同和接受"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 34, "dim": "TF", "text": "被批评后，你的第一反应是？",
     "options": {"A": "分析批评是否有道理", "B": "感到受伤或不被理解"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 35, "dim": "TF", "text": "你更擅长？",
     "options": {"A": "发现流程中的逻辑漏洞", "B": "察觉团队中的情绪变化"}, "scoring": {"A": "T", "B": "F"}},
    {"id": 36, "dim": "TF", "text": "处理客户投诉时，你会优先？",
     "options": {"A": "分析问题原因并提供解决方案", "B": "安抚客户情绪，表达理解和歉意"}, "scoring": {"A": "T", "B": "F"}},

    # ===== J/P 生活态度 (12题) =====
    {"id": 37, "dim": "JP", "text": "你更喜欢哪种工作节奏？",
     "options": {"A": "按计划有条不紊地推进", "B": "灵活应变，保持弹性"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 38, "dim": "JP", "text": "面对截止日期，你通常会？",
     "options": {"A": "提前完成，留出缓冲时间", "B": "在最后时刻爆发，也能按时完成"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 39, "dim": "JP", "text": "出去旅行，你更偏好？",
     "options": {"A": "详细规划好行程和酒店", "B": "说走就走，到了再说"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 40, "dim": "JP", "text": "你的桌面/工作区通常是？",
     "options": {"A": "整洁有序，每样东西有固定位置", "B": "看似凌乱，但自己知道东西在哪"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 41, "dim": "JP", "text": "面对多个任务，你会？",
     "options": {"A": "列清单，按优先级逐一完成", "B": "同时推进多个，哪个有灵感做哪个"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 42, "dim": "JP", "text": "你觉得规则和流程？",
     "options": {"A": "是必要的，能提高效率", "B": "有时太死板，灵活变通更好"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 43, "dim": "JP", "text": "做购物决定时？",
     "options": {"A": "提前想好要买什么，直接去买", "B": "逛着看，遇到喜欢的再决定"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 44, "dim": "JP", "text": "开始做一个项目时，你会？",
     "options": {"A": "先制定详细的计划和里程碑", "B": "先动手试试，边做边调整"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 45, "dim": "JP", "text": "如果日程临时变更，你会？",
     "options": {"A": "感到有些不适，需要调整心态", "B": "觉得无所谓，甚至有点兴奋"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 46, "dim": "JP", "text": "对于手头没完成的事情，你会？",
     "options": {"A": "心里一直惦记着，直到完成", "B": "顺其自然，不急着结束"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 47, "dim": "JP", "text": "你写邮件/消息的风格是？",
     "options": {"A": "结构清晰，分点说明", "B": "比较随意，想到哪写到哪"}, "scoring": {"A": "J", "B": "P"}},
    {"id": 48, "dim": "JP", "text": "面对人生重大选择（如择业），你倾向？",
     "options": {"A": "做充分调研后做出决定并坚持", "B": "保持选项开放，不急于下定论"}, "scoring": {"A": "J", "B": "P"}},
]


def get_questions() -> list[dict]:
    return MBTI_QUESTIONS


def generate_personalized_questions(resume_data: dict, llm_client: Optional[OpenAI] = None) -> list[dict]:
    """
    根据简历内容，用 LLM 生成 8 道个性化 MBTI 补充问题（每维度 2 道）。
    这些问题会结合用户的行业、职位、技能背景，使测评更贴合实际工作场景。
    """
    if llm_client is None:
        llm_client = create_llm_client()

    basic = resume_data.get("basic_info", {})
    skills = resume_data.get("skills", {})
    experience = resume_data.get("work_experience", [])

    context_parts = []
    if basic.get("current_role"):
        context_parts.append(f"当前职位: {basic['current_role']}")
    if basic.get("current_industry"):
        context_parts.append(f"行业: {basic['current_industry']}")
    if skills.get("technical"):
        context_parts.append(f"技术技能: {', '.join(skills['technical'][:8])}")
    if experience:
        exp = experience[0]
        context_parts.append(f"最近工作: {exp.get('company', '')} {exp.get('role', '')}")

    if not context_parts:
        return []

    user_context = "\n".join(context_parts)

    prompt = f"""你是 MBTI 性格测评专家。根据以下用户的职业背景，为每个 MBTI 维度各生成 2 道与其工作场景紧密相关的选择题。

用户背景：
{user_context}

要求：
1. 每道题必须与用户的行业/职位/技能直接相关
2. 每道题有 A、B 两个选项，分别对应维度的两极
3. 题目要贴近真实工作场景，不要太抽象
4. 严格按以下 JSON 数组格式返回 8 道题，不要其他文字：

```json
[
  {{"dim": "EI", "text": "问题内容", "options": {{"A": "选项A（对应E）", "B": "选项B（对应I）"}}, "scoring": {{"A": "E", "B": "I"}}}},
  {{"dim": "EI", "text": "...", "options": {{"A": "...", "B": "..."}}, "scoring": {{"A": "E", "B": "I"}}}},
  {{"dim": "SN", "text": "...", "options": {{"A": "...(对应S)", "B": "...(对应N)"}}, "scoring": {{"A": "S", "B": "N"}}}},
  {{"dim": "SN", "text": "...", "options": {{"A": "...", "B": "..."}}, "scoring": {{"A": "S", "B": "N"}}}},
  {{"dim": "TF", "text": "...", "options": {{"A": "...(对应T)", "B": "...(对应F)"}}, "scoring": {{"A": "T", "B": "F"}}}},
  {{"dim": "TF", "text": "...", "options": {{"A": "...", "B": "..."}}, "scoring": {{"A": "T", "B": "F"}}}},
  {{"dim": "JP", "text": "...", "options": {{"A": "...(对应J)", "B": "...(对应P)"}}, "scoring": {{"A": "J", "B": "P"}}}},
  {{"dim": "JP", "text": "...", "options": {{"A": "...", "B": "..."}}, "scoring": {{"A": "J", "B": "P"}}}}
]
```"""

    try:
        resp = chat_completion_with_retry(
            llm_client,
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": "你是 MBTI 测评专家。只返回 JSON 数组，不要其他文字。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
        )
        content = resp.choices[0].message.content.strip()
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        questions = json.loads(content)
        base_id = 100
        for i, q in enumerate(questions):
            q["id"] = base_id + i
            q["personalized"] = True
        return questions
    except Exception as e:
        print(f"个性化问题生成失败: {e}")
        return []


def get_all_questions(resume_data: dict = None, llm_client: Optional[OpenAI] = None) -> list[dict]:
    """获取完整题库：48 道标准题 + 最多 8 道个性化题"""
    all_qs = list(MBTI_QUESTIONS)
    if resume_data:
        personalized = generate_personalized_questions(resume_data, llm_client)
        all_qs.extend(personalized)
    return all_qs


def calculate_mbti(answers: dict[int, str], questions: list[dict] = None) -> dict:
    """
    根据用户答案计算 MBTI 类型。
    answers: {question_id: "A" or "B"}
    """
    if questions is None:
        questions = MBTI_QUESTIONS

    scores = {letter: 0 for letter in "EISNTFJP"}

    for q in questions:
        qid = q["id"]
        if qid in answers:
            chosen = answers[qid]
            result_letter = q["scoring"].get(chosen)
            if result_letter:
                scores[result_letter] += 1

    dims = {}
    mbti_type = ""
    for dim_key, dim_info in config.MBTI_DIMENSIONS.items():
        pole_a, pole_b = dim_key[0], dim_key[1]
        score_a, score_b = scores[pole_a], scores[pole_b]
        winner = pole_a if score_a >= score_b else pole_b
        mbti_type += winner
        dims[dim_key] = {
            "name": dim_info["name"],
            "result": winner,
            "confidence": max(score_a, score_b) / max(score_a + score_b, 1),
            "scores": {pole_a: score_a, pole_b: score_b},
        }

    career_info = config.MBTI_CAREER_MAP.get(mbti_type, {})
    return {
        "type": mbti_type,
        "label": career_info.get("label", ""),
        "strengths": career_info.get("strengths", []),
        "suggested_careers": career_info.get("careers", []),
        "dimensions": dims,
        "raw_scores": scores,
    }


def generate_mbti_summary(mbti_result: dict, llm_client: Optional[OpenAI] = None) -> str:
    """用 LLM 生成个性化的 MBTI 性格与职业发展解读"""
    if llm_client is None:
        llm_client = create_llm_client()

    prompt = f"""你是一位资深的职业规划专家和 MBTI 性格分析师。请根据以下测评结果，生成一段专业、温暖、有洞察力的性格与职业发展解读。

测评结果：
- MBTI 类型：{mbti_result['type']} ({mbti_result['label']})
- 核心优势：{', '.join(mbti_result['strengths'])}
- 建议职业方向：{', '.join(mbti_result['suggested_careers'])}
- 各维度得分：
"""
    for dim_key, dim_data in mbti_result["dimensions"].items():
        scores = dim_data["scores"]
        pole_a, pole_b = dim_key[0], dim_key[1]
        prompt += f"  {dim_data['name']}：{pole_a}={scores[pole_a]} vs {pole_b}={scores[pole_b]}（倾向 {dim_data['result']}，置信度 {dim_data['confidence']:.0%}）\n"

    prompt += """
请从以下角度进行解读（约 500 字）：
1. 性格特质概述
2. 职业环境偏好
3. 职场优势与潜在挑战
4. 与推荐职业的匹配逻辑
"""
    try:
        resp = chat_completion_with_retry(
            llm_client,
            model=config.LLM_MODEL,
            messages=[
                {"role": "system", "content": "你是专业的 MBTI 职业规划分析师，语言风格专业但不失亲切。"},
                {"role": "user", "content": prompt},
            ],
        )
        return resp.choices[0].message.content
    except Exception as e:
        return f"性格解读生成失败：{e}"
