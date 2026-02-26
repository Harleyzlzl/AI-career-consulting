import os

# ============ 路径配置 ============
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
ONET_DIR = os.path.join(DATA_DIR, "db_30_1_excel")
ESCO_DIR = os.path.join(DATA_DIR, "tabiya-open-dataset", "tabiya-esco-v1.1.1", "csv")
MBTI_DATA_DIR = os.path.join(DATA_DIR, "Machine-Mindset", "datasets", "behaviour", "zh")
VECTOR_DB_PATH = os.path.join(BASE_DIR, "vector_db")

# ============ 模型配置 ============
EMBEDDING_MODEL_PATH = os.path.join(BASE_DIR, "bge_m3_local")

# ============ LLM 配置 ============
LLM_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
LLM_BASE_URL = "https://api.deepseek.com"
LLM_MODEL = "deepseek-chat"
LLM_TIMEOUT_SECONDS = int(os.environ.get("LLM_TIMEOUT_SECONDS", "60"))
LLM_MAX_RETRIES = int(os.environ.get("LLM_MAX_RETRIES", "3"))
LLM_RETRY_BACKOFF_SECONDS = float(os.environ.get("LLM_RETRY_BACKOFF_SECONDS", "1.2"))

# ============ 向量库配置 ============
COLLECTION_OCCUPATIONS = "occupations_zh"
COLLECTION_SKILLS = "skills_esco"
COLLECTION_CAREER_KB = "career_knowledge_base"

# ============ MBTI 维度定义 ============
MBTI_DIMENSIONS = {
    "EI": {"name": "能量方向", "poles": ("E 外向", "I 内向")},
    "SN": {"name": "信息获取", "poles": ("S 感知", "N 直觉")},
    "TF": {"name": "决策方式", "poles": ("T 思维", "F 情感")},
    "JP": {"name": "生活态度", "poles": ("J 判断", "P 感知")},
}

MBTI_CAREER_MAP = {
    "INTJ": {
        "label": "建筑师", "strengths": ["战略规划", "系统思维", "独立分析"],
        "careers": ["数据科学家", "软件架构师", "投资分析师", "管理咨询顾问", "科研人员"],
    },
    "INTP": {
        "label": "逻辑学家", "strengths": ["逻辑分析", "创新思维", "理论构建"],
        "careers": ["算法工程师", "哲学研究员", "技术顾问", "数学家", "系统分析师"],
    },
    "ENTJ": {
        "label": "指挥官", "strengths": ["领导力", "决策力", "目标驱动"],
        "careers": ["CEO/总经理", "项目总监", "创业者", "律师", "管理咨询"],
    },
    "ENTP": {
        "label": "辩论家", "strengths": ["创新能力", "快速学习", "多角度思维"],
        "careers": ["产品经理", "创业者", "市场策略师", "风险投资人", "发明家"],
    },
    "INFJ": {
        "label": "提倡者", "strengths": ["洞察力", "同理心", "愿景驱动"],
        "careers": ["心理咨询师", "人力资源总监", "作家", "社会工作者", "教育家"],
    },
    "INFP": {
        "label": "调停者", "strengths": ["创造力", "同理心", "价值观驱动"],
        "careers": ["UX设计师", "心理咨询师", "作家/编辑", "艺术治疗师", "非营利组织"],
    },
    "ENFJ": {
        "label": "主人公", "strengths": ["感染力", "组织能力", "团队建设"],
        "careers": ["培训总监", "人力资源", "市场营销经理", "教师", "公关经理"],
    },
    "ENFP": {
        "label": "竞选者", "strengths": ["热情", "创造力", "人际沟通"],
        "careers": ["品牌策划", "新媒体运营", "创意总监", "记者", "活动策划"],
    },
    "ISTJ": {
        "label": "物流师", "strengths": ["责任感", "条理性", "可靠性"],
        "careers": ["财务经理", "审计师", "项目经理", "质量管理", "行政管理"],
    },
    "ISFJ": {
        "label": "守卫者", "strengths": ["细心", "忠诚", "服务意识"],
        "careers": ["护士/医生", "教师", "行政助理", "社会工作者", "图书管理员"],
    },
    "ESTJ": {
        "label": "总经理", "strengths": ["组织力", "执行力", "务实"],
        "careers": ["运营总监", "项目经理", "军事管理", "银行经理", "法官"],
    },
    "ESFJ": {
        "label": "执政官", "strengths": ["合作能力", "责任心", "社交技巧"],
        "careers": ["销售经理", "公关专员", "人事经理", "护士长", "社区管理"],
    },
    "ISTP": {
        "label": "鉴赏家", "strengths": ["动手能力", "灵活性", "问题解决"],
        "careers": ["机械工程师", "数据分析师", "飞行员", "法医", "软件开发"],
    },
    "ISFP": {
        "label": "探险家", "strengths": ["审美能力", "适应性", "动手实践"],
        "careers": ["平面设计师", "摄影师", "厨师", "园艺师", "兽医"],
    },
    "ESTP": {
        "label": "企业家", "strengths": ["行动力", "适应力", "谈判技巧"],
        "careers": ["销售总监", "企业家", "体育教练", "急救医生", "股票交易员"],
    },
    "ESFP": {
        "label": "表演者", "strengths": ["社交能力", "乐观", "即兴发挥"],
        "careers": ["演员/主持人", "活动策划", "旅游顾问", "健身教练", "公关"],
    },
}
