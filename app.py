"""
AI 职业咨询系统 — Streamlit 主应用 v2
流程：上传简历 → MBTI 测评 → 可视化结果 + PDF报告 → 多轮对话 + 反馈
"""

import streamlit as st
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config
from modules.mbti_assessment import get_questions, get_all_questions, calculate_mbti, generate_mbti_summary
from modules.resume_parser import extract_text, parse_resume, build_user_profile, profile_to_query
from modules.career_planner import generate_career_plan, chat_followup, normalize_report_date
from modules.knowledge_base import search_occupations
from modules.llm_client import create_llm_client
from modules.history import save_session, load_session, list_sessions, delete_session, add_feedback
from modules.pdf_report import generate_mbti_report, generate_career_report
from modules.visualizations import create_mbti_radar, create_dimension_bars, create_career_timeline, create_skill_gap_chart

# ==================== 页面配置 ====================
st.set_page_config(page_title="AI 职业咨询系统", page_icon="🎯", layout="wide", initial_sidebar_state="expanded")

# ==================== 高级感 CSS ====================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

:root {
    --primary: #6366F1;
    --primary-dark: #4F46E5;
    --accent: #8B5CF6;
    --bg-dark: #0F172A;
    --bg-card: #1E293B;
    --bg-card-hover: #334155;
    --text-primary: #F1F5F9;
    --text-secondary: #94A3B8;
    --border: #334155;
    --success: #22C55E;
    --warning: #F59E0B;
}

.stApp { background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 50%, #0F172A 100%); }

/* ===== 主内容区暗色主题 ===== */
/* Markdown 文字白色 */
.stMainBlockContainer div[data-testid="stMarkdownContainer"] h1,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] h2,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] h3,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] h4,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] h5,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] p,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] li,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] strong,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] span,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] table,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] th,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] td {
    color: #FFFFFF !important;
}
/* 技能差距分析等表格：边框与背景便于阅读 */
.stMainBlockContainer div[data-testid="stMarkdownContainer"] table {
    border-collapse: collapse;
    border: 1px solid rgba(148, 163, 184, 0.4);
}
.stMainBlockContainer div[data-testid="stMarkdownContainer"] th,
.stMainBlockContainer div[data-testid="stMarkdownContainer"] td {
    border: 1px solid rgba(148, 163, 184, 0.3);
    padding: 0.5rem 0.75rem;
}
.stMainBlockContainer div[data-testid="stMarkdownContainer"] th {
    background: rgba(99, 102, 241, 0.2);
}
.stMainBlockContainer div[data-testid="stMarkdownContainer"] td {
    background: rgba(30, 41, 59, 0.4);
}
/* 表单标签白色 */
.stMainBlockContainer div[data-testid="stCaptionContainer"],
.stMainBlockContainer div[data-testid="stExpander"] summary span,
.stMainBlockContainer div[data-testid="stRadio"] label > div:last-child,
.stMainBlockContainer div[data-testid="stRadio"] label p,
.stMainBlockContainer div[data-testid="stCheckbox"] label span,
.stMainBlockContainer div[data-testid="stFileUploader"] > label p,
.stMainBlockContainer div[data-testid="stTextArea"] > label p,
.stMainBlockContainer div[data-testid="stTextInput"] > label p,
.stMainBlockContainer div[data-testid="stSelectSlider"] > label p,
.stMainBlockContainer div[data-testid="stProgressBar"] div { color: #FFFFFF !important; }

/* tab 标签 */
.stMainBlockContainer button[data-baseweb="tab"] { color: #CBD5E1 !important; }
.stMainBlockContainer button[data-baseweb="tab"][aria-selected="true"] { color: #FFFFFF !important; }

/* 输入框/文本域内部文字深色（浅色背景） */
.stMainBlockContainer input,
.stMainBlockContainer textarea { color: #1F2937 !important; }

/* 文件上传区内部文字深色 */
div[data-testid="stFileUploaderDropzone"] span,
div[data-testid="stFileUploaderDropzone"] div { color: #000000 !important; fill: #000000 !important; }

/* ===== 按钮样式 - 确保文字可见 ===== */
/* 主要按钮：白字 + 靛蓝底 */
.stMainBlockContainer button[data-testid="stBaseButton-primary"] {
    color: #FFFFFF !important;
    background: #4F46E5 !important;
    border: none !important;
}
.stMainBlockContainer button[data-testid="stBaseButton-primary"]:hover {
    background: #4338CA !important;
}
/* 次要按钮：深色字 + 浅色底 */
.stMainBlockContainer button[data-testid="stBaseButton-secondary"] {
    color: #1E293B !important;
    background: #E2E8F0 !important;
    border: 1px solid #CBD5E1 !important;
}
.stMainBlockContainer button[data-testid="stBaseButton-secondary"]:hover {
    background: #CBD5E1 !important;
}
/* 下载按钮 */
.stMainBlockContainer button[data-testid="stDownloadButton"] button,
.stMainBlockContainer div[data-testid="stDownloadButton"] button {
    color: #FFFFFF !important;
    background: #6366F1 !important;
    border: none !important;
}
/* 通用 Streamlit 按钮兜底 */
.stMainBlockContainer .stButton button {
    color: #1E293B !important;
    background: #E2E8F0 !important;
    border: 1px solid #CBD5E1 !important;
}
.stMainBlockContainer .stButton button[kind="primary"] {
    color: #FFFFFF !important;
    background: #4F46E5 !important;
    border: none !important;
}

.hero-banner {
    background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 50%, #6366F1 100%);
    padding: 2.5rem 3rem;
    border-radius: 16px;
    color: white;
    text-align: center;
    margin-bottom: 2rem;
    box-shadow: 0 20px 60px rgba(99, 102, 241, 0.3);
    position: relative;
    overflow: hidden;
}
.hero-banner::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle, rgba(255,255,255,0.05) 0%, transparent 70%);
}
.hero-banner h1 { font-size: 2rem; font-weight: 700; margin: 0; position: relative; letter-spacing: 2px; }
.hero-banner p { opacity: 0.9; margin-top: 0.5rem; font-size: 0.95rem; position: relative; }

.glass-card {
    background: rgba(30, 41, 59, 0.7);
    backdrop-filter: blur(12px);
    border: 1px solid rgba(99, 102, 241, 0.2);
    border-radius: 16px;
    padding: 1.8rem;
    margin: 1rem 0;
    box-shadow: 0 8px 32px rgba(0,0,0,0.3);
    transition: all 0.3s ease;
}
.glass-card:hover { border-color: rgba(99, 102, 241, 0.4); box-shadow: 0 12px 48px rgba(0,0,0,0.4); }

.metric-card {
    background: linear-gradient(135deg, rgba(99,102,241,0.15), rgba(139,92,246,0.1));
    border: 1px solid rgba(99,102,241,0.25);
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
}
.metric-card .value { font-size: 1.8rem; font-weight: 700; color: #A5B4FC; }
.metric-card .label { font-size: 0.8rem; color: #94A3B8; margin-top: 0.3rem; }

.mbti-hero {
    background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
    border-radius: 16px;
    padding: 2rem;
    text-align: center;
    color: white;
    box-shadow: 0 12px 40px rgba(99,102,241,0.4);
}
.mbti-hero .type { font-size: 3rem; font-weight: 800; letter-spacing: 8px; }
.mbti-hero .label { font-size: 1.1rem; opacity: 0.9; margin-top: 0.3rem; }

.step-indicator {
    display: flex;
    justify-content: center;
    gap: 0.5rem;
    margin-bottom: 1.5rem;
}
.step-dot {
    width: 10px; height: 10px;
    border-radius: 50%;
    background: #334155;
    transition: all 0.3s;
}
.step-dot.active { background: #6366F1; box-shadow: 0 0 12px rgba(99,102,241,0.6); width: 32px; border-radius: 5px; }
.step-dot.done { background: #22C55E; }

.q-card {
    background: rgba(30, 41, 59, 0.5);
    border: 1px solid #334155;
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin: 0.5rem 0;
    transition: border-color 0.2s;
}
.q-card:hover { border-color: #6366F1; }

.sidebar-session {
    background: rgba(30,41,59,0.6);
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 0.6rem 0.8rem;
    margin: 0.3rem 0;
    cursor: pointer;
    font-size: 0.85rem;
}

.feedback-card {
    background: linear-gradient(135deg, rgba(34,197,94,0.1), rgba(99,102,241,0.1));
    border: 1px solid rgba(34,197,94,0.3);
    border-radius: 12px;
    padding: 1.5rem;
}

div[data-testid="stSidebar"] {
    border-right: 1px solid #334155 !important;
}
div[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}
div[data-testid="stSidebar"] input {
    color: #FFFFFF !important;
    background: rgba(255,255,255,0.1) !important;
}
div[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.15) !important;
}
div[data-testid="stSidebar"] button {
    background: rgba(99,102,241,0.3) !important;
    border: 1px solid rgba(99,102,241,0.5) !important;
    color: #FFFFFF !important;
}

.stChatMessage { background: rgba(30,41,59,0.5) !important; border-radius: 12px !important; border: 1px solid #334155 !important; }

/* 固定底部进度条 */
.progress-bar-fixed {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    z-index: 999;
    background: rgba(15, 23, 42, 0.95);
    backdrop-filter: blur(8px);
    border-top: 1px solid rgba(99, 102, 241, 0.3);
    padding: 12px 24px;
    display: flex;
    align-items: center;
    gap: 16px;
}
.progress-bar-fixed .label { color: #94A3B8; font-size: 0.9rem; }
.progress-bar-fixed .count { color: #FFFFFF !important; font-weight: 700 !important; font-size: 1.2rem !important; min-width: 4em; }
.progress-bar-fixed .pct { color: #A5B4FC !important; font-size: 1.1rem !important; font-weight: 600 !important; min-width: 4em; }
.progress-bar-fixed .bar-wrap { flex: 1; height: 8px; background: #334155; border-radius: 4px; overflow: hidden; }
.progress-bar-fixed .bar-fill { height: 100%; background: linear-gradient(90deg, #4F46E5, #7C3AED); border-radius: 4px; transition: width 0.3s; }
.progress-bar-spacer { height: 56px; }

/* MBTI 单题页：选项按钮加大、和谐布局 */
.mbti-q-card { background: rgba(30,41,59,0.6); border: 1px solid rgba(99,102,241,0.3); border-radius: 16px; padding: 2rem; margin: 1.5rem 0; }
.mbti-q-title { color: #E2E8F0; font-size: 1.15rem; line-height: 1.6; margin-bottom: 1.5rem; }
.mbti-opt-btn-wrap { display: flex; gap: 1rem; margin-top: 1rem; }
/* 题与题切换：题目+选项一起滑动翻页 */
.mbti-slide-anchor { overflow: hidden; }
.mbti-slide-anchor .mbti-q-card { margin-bottom: 0; }
/* 下一题：题目与紧跟的选项块、导航块一起从右滑入 */
.mbti-slide-anchor.mbti-slide-next,
div:has(.mbti-slide-anchor.mbti-slide-next) + div,
div:has(.mbti-slide-anchor.mbti-slide-next) + div + div {
    animation: mbti-slide-from-right 0.35s ease-out forwards;
}
.mbti-slide-anchor.mbti-slide-prev,
div:has(.mbti-slide-anchor.mbti-slide-prev) + div,
div:has(.mbti-slide-anchor.mbti-slide-prev) + div + div {
    animation: mbti-slide-from-left 0.35s ease-out forwards;
}
.mbti-slide-anchor.mbti-slide-initial,
div:has(.mbti-slide-anchor.mbti-slide-initial) + div,
div:has(.mbti-slide-anchor.mbti-slide-initial) + div + div {
    animation: mbti-fade-in 0.3s ease-out forwards;
}
@keyframes mbti-slide-from-right {
    from { opacity: 0; transform: translateX(36px); }
    to { opacity: 1; transform: translateX(0); }
}
@keyframes mbti-slide-from-left {
    from { opacity: 0; transform: translateX(-36px); }
    to { opacity: 1; transform: translateX(0); }
}
@keyframes mbti-fade-in {
    from { opacity: 0; }
    to { opacity: 1; }
}
/* 选项与导航按钮稍大、和谐 */
.stButton > button { min-height: 52px !important; padding: 14px 22px !important; font-size: 1rem !important; line-height: 1.4 !important; border-radius: 10px !important; }
/* A/B 选项按钮：与问题卡片同背景 */
div:has(.mbti-slide-anchor) + div .stButton > button {
    background: rgba(30,41,59,0.6) !important;
    border: 1px solid rgba(99,102,241,0.3) !important;
    border-radius: 16px !important;
    color: #E2E8F0 !important;
}
div:has(.mbti-slide-anchor) + div .stButton > button:hover {
    border-color: rgba(99,102,241,0.6) !important;
    background: rgba(30,41,59,0.8) !important;
}
/* 选中项：同背景上略高亮 */
div:has(.mbti-slide-anchor) + div .stButton > button[data-testid="baseButton-primary"],
div:has(.mbti-slide-anchor) + div .stButton > button[kind="primary"] {
    background: rgba(99,102,241,0.25) !important;
    border-color: rgba(99,102,241,0.6) !important;
}
</style>
""", unsafe_allow_html=True)


# ==================== Session State ====================
def init_session():
    defaults = {
        "step": 1, "resume_text": "", "resume_data": None,
        "mbti_answers": {}, "mbti_current_index": 0, "mbti_result": None, "user_profile": None,
        "career_plan": "", "mbti_summary": "", "chat_history": [],
        "llm_client": None, "session_id": None, "session_name": "", "feedback_submitted": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v
    if st.session_state.llm_client is None:
        st.session_state.llm_client = create_llm_client()

init_session()
if st.session_state.career_plan:
    st.session_state.career_plan = normalize_report_date(st.session_state.career_plan)


def _save_current_session():
    data = {
        "session_id": st.session_state.session_id,
        "name": st.session_state.get("session_name", ""),
        "resume_data": st.session_state.resume_data or {},
        "mbti_result": st.session_state.mbti_result or {},
        "mbti_summary": st.session_state.mbti_summary,
        "career_plan": st.session_state.career_plan,
        "chat_history": st.session_state.chat_history,
        "user_profile": st.session_state.user_profile or {},
        "status": "completed" if st.session_state.career_plan else "in_progress",
    }
    sid = save_session(data)
    st.session_state.session_id = sid


def _load_history_session(sid: str):
    data = load_session(sid)
    st.session_state.session_id = sid
    st.session_state.session_name = data.get("name", "") or ""
    st.session_state.resume_data = data.get("resume_data")
    st.session_state.mbti_result = data.get("mbti_result")
    st.session_state.mbti_summary = data.get("mbti_summary", "")
    st.session_state.career_plan = normalize_report_date(data.get("career_plan", ""))
    st.session_state.chat_history = data.get("chat_history", [])
    st.session_state.user_profile = data.get("user_profile")
    st.session_state.feedback_submitted = bool(data.get("feedback", {}).get("rating"))
    if st.session_state.career_plan:
        st.session_state.step = 4
    elif st.session_state.mbti_result:
        st.session_state.step = 3
    elif st.session_state.resume_data:
        st.session_state.step = 2
    else:
        st.session_state.step = 1


def _extract_target_skills_from_docs(docs: list[str], max_skills: int = 20) -> list[str]:
    prefixes = ("Core Skills:", "Required skills:", "Knowledge Required:")
    extracted: list[str] = []
    seen: set[str] = set()
    for doc in docs:
        for line in str(doc).splitlines():
            stripped = line.strip()
            for prefix in prefixes:
                if not stripped.lower().startswith(prefix.lower()):
                    continue
                values = stripped[len(prefix):].strip()
                for token in values.split(","):
                    skill = token.strip()
                    if not skill:
                        continue
                    key = skill.lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    extracted.append(skill)
                    if len(extracted) >= max_skills:
                        return extracted
    return extracted


# ==================== 侧边栏 ====================
with st.sidebar:
    st.markdown("### 🎯 AI 职业咨询")
    st.caption("智能职业规划平台 v2.0")
    st.divider()

    st.markdown("##### 📋 咨询进度")
    steps_info = [("上传简历", 1), ("MBTI 测评", 2), ("职业规划", 3), ("深入咨询", 4)]
    for name, num in steps_info:
        icon = "✅" if num < st.session_state.step else ("▶️" if num == st.session_state.step else "⬜")
        st.markdown(f"{icon} {name}")

    st.divider()
    st.markdown("##### ✏️ 记录命名")
    if st.session_state.session_id:
        sid = st.session_state.session_id
        default_name = st.session_state.get("session_name", "")
        name_key = f"sidebar_name_{sid[:8]}"
        st.text_input("当前记录名称", value=default_name, key=name_key, placeholder="输入名称便于在历史中识别")
        if st.button("💾 保存名称", key="sidebar_save_name", use_container_width=True):
            new_name = (st.session_state.get(name_key) or "").strip()
            st.session_state.session_name = new_name
            _save_current_session()
            st.success("名称已保存")
            st.rerun()
    else:
        st.caption("进行咨询后将可命名并保存记录")

    st.divider()
    st.markdown("##### 📂 历史记录")
    sessions = list_sessions()
    if sessions:
        for s in sessions[:10]:
            ts = s["timestamp"][:10] if s["timestamp"] else ""
            name = s.get("name", "未命名")
            mbti = s.get("mbti_type", "")
            label = f"{ts} · {name}"
            if mbti:
                label += f" · {mbti}"
            col_a, col_b = st.columns([4, 1])
            with col_a:
                if st.button(label, key=f"load_{s['id']}", use_container_width=True):
                    _load_history_session(s["id"])
                    st.rerun()
            with col_b:
                if st.button("🗑", key=f"del_{s['id']}"):
                    delete_session(s["id"])
                    st.rerun()
    else:
        st.caption("暂无历史记录")

    st.divider()
    st.markdown("##### ⚙️ 设置")
    api_key = st.text_input("DeepSeek API Key", value=config.LLM_API_KEY, type="password")
    if api_key != config.LLM_API_KEY:
        config.LLM_API_KEY = api_key
        st.session_state.llm_client = create_llm_client(api_key=api_key)
    if st.button("🔄 新建咨询", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()


# ==================== 主区域 ====================
st.markdown("""
<div class="hero-banner">
    <h1>🎯 AI 职业咨询系统</h1>
    <p>简历智能解析 · MBTI 深度测评 · RAG 驱动职业路径规划</p>
</div>
""", unsafe_allow_html=True)

# 步骤指示器
dots = ""
for i in range(1, 5):
    cls = "done" if i < st.session_state.step else ("active" if i == st.session_state.step else "")
    dots += f'<div class="step-dot {cls}"></div>'
st.markdown(f'<div class="step-indicator">{dots}</div>', unsafe_allow_html=True)


# ==================== Step 1 ====================
if st.session_state.step == 1:
    st.markdown("## 📄 上传简历")
    st.markdown('<div class="glass-card">', unsafe_allow_html=True)
    col1, col2 = st.columns([1, 1], gap="large")
    with col1:
        st.markdown("#### 📎 文件上传")
        uploaded = st.file_uploader("支持 PDF / DOCX / TXT", type=["pdf", "docx", "txt"], label_visibility="collapsed")
    with col2:
        st.markdown("#### ✍️ 粘贴文本")
        pasted = st.text_area("简历内容", height=220, placeholder="将简历内容粘贴至此...", label_visibility="collapsed")
    st.markdown('</div>', unsafe_allow_html=True)

    resume_text = ""
    if uploaded:
        suffix = "." + uploaded.name.rsplit(".", 1)[-1]
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded.getvalue())
            tmp_path = tmp.name
        try:
            resume_text = extract_text(tmp_path)
        except Exception as e:
            st.error(f"解析失败：{e}")
        finally:
            os.unlink(tmp_path)
    elif pasted.strip():
        resume_text = pasted.strip()

    if resume_text:
        with st.expander("📃 预览简历文本"):
            st.code(resume_text[:3000], language=None)
        if st.button("🚀 AI 智能解析", type="primary", use_container_width=True):
            with st.spinner("AI 正在深度解析你的简历..."):
                result = parse_resume(resume_text, st.session_state.llm_client)
            if "error" in result:
                st.error(f"解析出错：{result['error']}")
            else:
                st.session_state.resume_text = resume_text
                st.session_state.resume_data = result
                st.session_state.step = 2
                _save_current_session()
                st.rerun()


# ==================== Step 2 ====================
elif st.session_state.step == 2:
    st.markdown("## 🧠 MBTI 性格测评")

    # 生成题目（含个性化），缓存到 session_state 避免重复调用 LLM
    if "mbti_questions_cache" not in st.session_state:
        with st.spinner("正在根据你的简历生成个性化测评题目..."):
            st.session_state.mbti_questions_cache = get_all_questions(
                st.session_state.resume_data, st.session_state.llm_client
            )

    questions = st.session_state.mbti_questions_cache
    dim_labels = {"EI": "🔋 能量方向", "SN": "🔍 信息获取", "TF": "⚖️ 决策方式", "JP": "📐 生活态度"}
    dim_groups = {}
    for q in questions:
        dim_groups.setdefault(q["dim"], []).append(q)
    # 按维度顺序展平题目列表（同维度内按 id 排序），用于逐题翻页
    questions_ordered = []
    for dim_key in dim_labels:
        qs = sorted(dim_groups.get(dim_key, []), key=lambda x: x["id"])
        questions_ordered.extend(qs)

    total_q = len(questions_ordered)
    current_idx = max(0, min(st.session_state.get("mbti_current_index", 0), total_q - 1 if total_q else 0))
    answered_now = len(st.session_state.mbti_answers)
    pct_now = int((answered_now / total_q * 100)) if total_q else 0

    st.markdown(f"共 **{total_q}** 题，当前第 **{current_idx + 1}** 题")
    st.markdown(f"""
    <div style="background: linear-gradient(90deg, rgba(79,70,229,0.2), rgba(124,58,237,0.2)); border: 1px solid rgba(99,102,241,0.5); border-radius: 12px; padding: 12px 20px; margin: 12px 0;">
        <span style="color: #94A3B8; font-size: 0.95rem;">答题进度</span>
        <span style="color: #FFFFFF; font-size: 1.4rem; font-weight: 700; margin: 0 8px;">{answered_now}</span>
        <span style="color: #94A3B8;">/</span>
        <span style="color: #FFFFFF; font-size: 1.4rem; font-weight: 700; margin: 0 4px;">{total_q}</span>
        <span style="color: #94A3B8; margin-left: 8px;">题</span>
        <span style="color: #A5B4FC; font-size: 1.2rem; font-weight: 700; margin-left: 12px;">({pct_now}%)</span>
        <div style="margin-top: 8px; height: 8px; background: #334155; border-radius: 4px; overflow: hidden;">
            <div style="height: 100%; width: {pct_now}%; background: linear-gradient(90deg, #4F46E5, #7C3AED); border-radius: 4px;"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    q = questions_ordered[current_idx]
    dim_label = dim_labels.get(q["dim"], q["dim"])
    is_personal = q.get("personalized", False)
    tag = " 🎯" if is_personal else ""
    nav_dir = st.session_state.get("mbti_nav_direction")
    slide_class = "mbti-slide-next" if nav_dir == "next" else ("mbti-slide-prev" if nav_dir == "prev" else "mbti-slide-initial")

    st.markdown(f"""
    <div class="mbti-slide-anchor {slide_class}">
        <div class="mbti-q-card">
            <div style="color:#94A3B8; font-size: 0.9rem; margin-bottom: 0.5rem;">{dim_label}</div>
            <div class="mbti-q-title">Q{q['id']}.{tag} {q['text']}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 选项按钮：未选时 A/B 同色，已选时仅选中项高亮；选后自动翻到下一题
    current_choice = st.session_state.mbti_answers.get(q["id"])
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button(
            f"**A**\n\n{q['options']['A']}",
            key="mbti_opt_a",
            use_container_width=True,
            type="primary" if current_choice == "A" else "secondary",
        ):
            st.session_state.mbti_answers[q["id"]] = "A"
            st.session_state.mbti_current_index = min(current_idx + 1, total_q - 1)
            st.session_state.mbti_nav_direction = "next"
            st.rerun()
    with col_b:
        if st.button(
            f"**B**\n\n{q['options']['B']}",
            key="mbti_opt_b",
            use_container_width=True,
            type="primary" if current_choice == "B" else "secondary",
        ):
            st.session_state.mbti_answers[q["id"]] = "B"
            st.session_state.mbti_current_index = min(current_idx + 1, total_q - 1)
            st.session_state.mbti_nav_direction = "next"
            st.rerun()

    # 上一题 / 下一题
    st.markdown("")
    prev_col, nav_col, next_col = st.columns([1, 2, 1])
    with prev_col:
        if current_idx > 0 and st.button("⬅️ 上一题", key="btn_prev", use_container_width=True, type="primary"):
            st.session_state.mbti_current_index = current_idx - 1
            st.session_state.mbti_nav_direction = "prev"
            st.rerun()
    with next_col:
        if current_idx < total_q - 1 and st.button("下一题 ➡️", key="btn_next", use_container_width=True, type="primary"):
            st.session_state.mbti_current_index = current_idx + 1
            st.session_state.mbti_nav_direction = "next"
            st.rerun()

    # 底部固定进度条（不变）
    answered = len(st.session_state.mbti_answers)
    total = len(questions_ordered)
    pct = (answered / total * 100) if total else 0
    pct_display = int(round(pct))
    st.markdown(f"""
    <div class="progress-bar-fixed">
        <span class="label">MBTI 答题进度</span>
        <span class="count" style="color:#FFF!important;font-size:1.2rem!important;">{answered}</span>
        <span style="color:#64748B;">/</span>
        <span class="count" style="color:#FFF!important;font-size:1.2rem!important;">{total}</span>
        <span class="pct" style="color:#A5B4FC!important;">（{pct_display}%）</span>
        <div class="bar-wrap"><div class="bar-fill" style="width:{pct:.1f}%;"></div></div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns([1, 2])
    with c1:
        if st.button("⬅️ 上一步", key="step2_back", type="primary"):
            st.session_state.step = 1
            st.rerun()
    with c2:
        if st.button("📊 提交测评", type="primary", use_container_width=True, key="step2_submit"):
            if answered < total:
                st.error(f"请先完成全部题目（已答 {answered}/{total}）。")
                st.stop()
            result = calculate_mbti(st.session_state.mbti_answers, questions_ordered)
            st.session_state.mbti_result = result
            with st.spinner("AI 正在生成性格深度解读..."):
                st.session_state.mbti_summary = generate_mbti_summary(result, st.session_state.llm_client)
            st.session_state.step = 3
            st.session_state.mbti_current_index = 0
            _save_current_session()
            st.rerun()

    st.markdown('<div class="progress-bar-spacer"></div>', unsafe_allow_html=True)

    # 本帧已用于动画，清除方向以免下次误用
    if "mbti_nav_direction" in st.session_state:
        st.session_state.mbti_nav_direction = None


# ==================== Step 3 ====================
elif st.session_state.step == 3:
    mbti = st.session_state.mbti_result

    st.markdown(f"""
    <div class="mbti-hero">
        <div class="type">{mbti['type']}</div>
        <div class="label">{mbti['label']}</div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("")

    # MBTI 可视化
    tab1, tab2 = st.tabs(["📊 维度分析", "🎯 雷达图"])
    with tab1:
        fig_bars = create_dimension_bars(mbti)
        st.plotly_chart(fig_bars, use_container_width=True, config={"displayModeBar": False})
    with tab2:
        fig_radar = create_mbti_radar(mbti)
        st.plotly_chart(fig_radar, use_container_width=True, config={"displayModeBar": False})

    # 核心信息卡
    c1, c2, c3, c4 = st.columns(4)
    for col, (dim_key, dim_data) in zip([c1, c2, c3, c4], mbti["dimensions"].items()):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div class="label">{dim_data['name']}</div>
                <div class="value">{dim_data['result']}</div>
                <div class="label">{dim_data['confidence']:.0%} 置信</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("")
    c_str, c_car = st.columns(2)
    with c_str:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 🌟 核心优势")
        for s in mbti.get("strengths", []):
            st.markdown(f"- {s}")
        st.markdown('</div>', unsafe_allow_html=True)
    with c_car:
        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown("#### 💼 推荐方向")
        for c in mbti.get("suggested_careers", []):
            st.markdown(f"- {c}")
        st.markdown('</div>', unsafe_allow_html=True)

    with st.expander("📝 AI 性格深度解读", expanded=True):
        st.markdown(st.session_state.mbti_summary)

    # PDF 下载
    st.markdown("")
    col_dl1, col_dl2 = st.columns(2)
    with col_dl1:
        try:
            mbti_pdf = generate_mbti_report(mbti, st.session_state.mbti_summary)
            st.download_button("📥 下载 MBTI 人格分析报告 (PDF)", mbti_pdf, f"MBTI_{mbti['type']}_报告.pdf", "application/pdf", use_container_width=True)
        except Exception as e:
            st.warning(f"PDF 生成失败: {e}")

    st.divider()

    # 生成职业规划
    if st.session_state.career_plan:
        st.markdown("### 🗺️ 职业发展路径规划")

        # 时间线可视化
        fig_timeline = create_career_timeline(st.session_state.career_plan)
        st.plotly_chart(fig_timeline, use_container_width=True, config={"displayModeBar": False})

        # 技能差距分析
        if st.session_state.user_profile:
            skills = st.session_state.user_profile.get("skills", {})
            current = skills.get("technical", []) + skills.get("soft", [])
            query = profile_to_query(st.session_state.user_profile)
            target_skills = []
            if query.strip():
                try:
                    matches = search_occupations(query, n_results=5)
                    docs = matches.get("documents", [[]])[0]
                    target_skills = _extract_target_skills_from_docs(docs)
                except Exception:
                    target_skills = []
            if current and target_skills:
                fig_skills = create_skill_gap_chart(current, target_skills)
                st.plotly_chart(fig_skills, use_container_width=True, config={"displayModeBar": False})

        st.markdown('<div class="glass-card">', unsafe_allow_html=True)
        st.markdown(st.session_state.career_plan)
        st.markdown('</div>', unsafe_allow_html=True)

        # PDF 下载
        with col_dl2:
            try:
                career_pdf = generate_career_report(st.session_state.user_profile or {}, st.session_state.career_plan, mbti)
                st.download_button("📥 下载职业规划报告 (PDF)", career_pdf, "职业发展路径规划报告.pdf", "application/pdf", use_container_width=True)
            except Exception as e:
                st.warning(f"PDF 生成失败: {e}")

        c1, c2 = st.columns(2)
        with c1:
            if st.button("🔄 重新生成"):
                st.session_state.career_plan = ""
                st.rerun()
        with c2:
            if st.button("💬 进入深入咨询", type="primary", use_container_width=True):
                st.session_state.step = 4
                st.rerun()
    else:
        if st.button("🚀 生成职业发展路径规划", type="primary", use_container_width=True):
            profile = build_user_profile(st.session_state.resume_data, mbti)
            st.session_state.user_profile = profile
            with st.spinner("正在结合简历、性格特征与职业知识库，生成个性化规划..."):
                st.session_state.career_plan = generate_career_plan(profile, st.session_state.llm_client)
            _save_current_session()
            st.rerun()


# ==================== Step 4 ====================
elif st.session_state.step == 4:
    st.markdown("## 💬 深入咨询")

    mbti = st.session_state.mbti_result or {}
    col_info, col_actions = st.columns([3, 1])
    with col_info:
        st.markdown(f"**{mbti.get('type', '')}** · {mbti.get('label', '')} | "
                    f"优势: {', '.join(mbti.get('strengths', []))}")
    with col_actions:
        if st.button("⬅️ 返回规划"):
            st.session_state.step = 3
            st.rerun()

    with st.expander("📋 查看职业规划报告"):
        st.markdown(st.session_state.career_plan)
        try:
            career_pdf = generate_career_report(st.session_state.user_profile or {}, st.session_state.career_plan, mbti)
            st.download_button("📥 下载报告 PDF", career_pdf, "职业规划报告.pdf", "application/pdf")
        except Exception:
            pass

    # 对话区
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if prompt := st.chat_input("输入问题，如：这个方向需要学哪些技术？转行难度大吗？"):
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # 反馈上下文注入
        feedback_ctx = ""
        if st.session_state.session_id:
            try:
                sess = load_session(st.session_state.session_id)
                fb = sess.get("feedback", {})
                if fb.get("text"):
                    feedback_ctx = f"\n\n用户之前的反馈（请据此调整建议）：评分 {fb.get('rating', 'N/A')}/5，内容：{fb['text']}"
            except Exception:
                pass

        with st.chat_message("assistant"):
            with st.spinner("思考中..."):
                if feedback_ctx:
                    enhanced_prompt = prompt + feedback_ctx
                else:
                    enhanced_prompt = prompt
                reply = chat_followup(
                    st.session_state.user_profile,
                    st.session_state.chat_history[:-1],
                    enhanced_prompt,
                    st.session_state.llm_client,
                )
            st.markdown(reply)
            st.session_state.chat_history.append({"role": "assistant", "content": reply})
            _save_current_session()

    # 保存咨询记录（命名后保存，便于在历史中识别）
    st.divider()
    with st.expander("💾 保存咨询记录", expanded=False):
        st.caption("为本次咨询命名并保存，可在侧边栏「历史记录」中按名称找回。")
        save_name = st.text_input("记录名称", value=st.session_state.get("session_name", ""), key="step4_save_name", placeholder="例如：张三-技术方向咨询")
        if st.button("保存记录", key="step4_save_btn", type="primary"):
            st.session_state.session_name = (save_name or "").strip()
            _save_current_session()
            st.success("咨询记录已保存，可在侧边栏历史记录中查看。")

    # 反馈区
    st.divider()
    st.markdown('<div class="feedback-card">', unsafe_allow_html=True)
    st.markdown("#### 📝 反馈评价")
    st.markdown("你的反馈将帮助 AI 更好地调整后续建议。")

    fb_col1, fb_col2 = st.columns([1, 3])
    with fb_col1:
        rating = st.select_slider("满意度", options=[1, 2, 3, 4, 5], value=4, format_func=lambda x: "⭐" * x)
    with fb_col2:
        fb_text = st.text_area("具体反馈", placeholder="例如：希望推荐更偏技术方向的岗位 / 规划中的学习资源不够具体...", height=100, label_visibility="collapsed")

    if st.button("✅ 提交反馈", use_container_width=True):
        if st.session_state.session_id:
            add_feedback(st.session_state.session_id, rating, fb_text)
            st.session_state.feedback_submitted = True
            st.success("反馈已提交！后续对话将基于你的反馈进行优化。")
        else:
            _save_current_session()
            if st.session_state.session_id:
                add_feedback(st.session_state.session_id, rating, fb_text)
                st.success("反馈已提交！")

    if st.session_state.feedback_submitted:
        st.info("💡 你的反馈已纳入系统，AI 将在后续对话中参考你的偏好进行调整。")

    st.markdown('</div>', unsafe_allow_html=True)
