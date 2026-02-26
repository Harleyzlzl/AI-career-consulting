"""
PDF 报告生成模块
- 使用 fpdf2 生成专业中文 PDF 报告
- 支持 MBTI 人格分析报告与职业发展路径规划报告
"""

import re
from fpdf import FPDF

# 颜色定义（RGB 0-255）
COLOR_PRIMARY = (79, 70, 229)    # #4F46E5 靛蓝
COLOR_ACCENT = (124, 58, 237)    # #7C3AED 紫色
COLOR_TEXT = (31, 41, 55)         # #1F2937 深灰
COLOR_LIGHT = (243, 244, 246)     # 浅灰背景

# 字体路径
FONT_MSYH = r"C:\Windows\Fonts\msyh.ttc"
FONT_MSYH_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


class _ReportPDF(FPDF):
    """带页脚的 PDF 基类"""
    footer_title = ""

    def footer(self):
        self.set_y(-20)
        self.set_font("msyh", "", 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 8, f"AI 职业咨询系统 · {self.footer_title} | 第 {self.page_no()} 页", align="C")
        self.set_text_color(*COLOR_TEXT)


def _setup_pdf(pdf: FPDF) -> None:
    """配置 PDF 基础设置：字体、边距、颜色"""
    pdf.set_auto_page_break(auto=True, margin=25)
    pdf.set_margins(left=20, top=20, right=20)
    pdf.add_font("msyh", "", FONT_MSYH, uni=True)
    pdf.add_font("msyh", "B", FONT_MSYH_BOLD, uni=True)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)


def _strip_markdown(text: str) -> str:
    """移除 Markdown 格式，返回纯文本"""
    if not text:
        return ""
    # 移除 **粗体**
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    # 移除 ## 和 ### 标题标记（保留文字）
    text = re.sub(r'^#{1,6}\s*', '', text, flags=re.MULTILINE)
    # 移除 * 或 - 列表标记（保留缩进感）
    text = re.sub(r'^[\*\-]\s+', '• ', text, flags=re.MULTILINE)
    text = re.sub(r'^\d+\.\s+', '', text, flags=re.MULTILINE)
    return text.strip()


def _write_markdown_content(pdf: FPDF, text: str, width: float, line_height: float = 6) -> None:
    """
    将 Markdown 文本写入 PDF，处理 ##、###、**、列表等格式
    """
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    for line in lines:
        line = line.rstrip()
        if not line:
            pdf.ln(line_height * 0.5)
            continue

        # ## 二级标题
        if line.startswith('## '):
            pdf.set_font("msyh", "B", 12)
            pdf.set_text_color(*COLOR_PRIMARY)
            pdf.multi_cell(width, line_height * 1.5, line[3:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("msyh", "", 10)
            pdf.set_text_color(*COLOR_TEXT)
            pdf.ln(2)
            continue

        # ### 三级标题
        if line.startswith('### '):
            pdf.set_font("msyh", "B", 11)
            pdf.set_text_color(*COLOR_ACCENT)
            pdf.multi_cell(width, line_height * 1.3, line[4:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("msyh", "", 10)
            pdf.set_text_color(*COLOR_TEXT)
            pdf.ln(2)
            continue

        # 列表项 - 或 *
        if line.strip().startswith('- ') or line.strip().startswith('* '):
            content = line.strip()[2:]
            pdf.set_font("msyh", "", 10)
            pdf.cell(5)
            pdf.multi_cell(width - 5, line_height, '• ' + content, new_x="LMARGIN", new_y="NEXT")
            continue

        # 数字列表
        num_match = re.match(r'^(\d+)\.\s+(.+)$', line.strip())
        if num_match:
            pdf.set_font("msyh", "", 10)
            pdf.cell(5)
            pdf.multi_cell(width - 5, line_height, num_match.group(1) + '. ' + num_match.group(2), new_x="LMARGIN", new_y="NEXT")
            continue

        # 普通段落，处理行内 **粗体**
        pdf.set_font("msyh", "", 10)
        parts = re.split(r'(\*\*.+?\*\*)', line)
        for part in parts:
            if part.startswith('**') and part.endswith('**'):
                pdf.set_font("msyh", "B", 10)
                pdf.write(line_height, part[2:-2])
                pdf.set_font("msyh", "", 10)
            else:
                pdf.multi_cell(width, line_height, part, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)


def generate_mbti_report(mbti_result: dict, mbti_summary: str) -> bytes:
    """
    生成 MBTI 人格分析报告 PDF，返回 bytes。

    mbti_result 结构：
    - type: str (如 "INTJ")
    - label: str (如 "建筑师")
    - strengths: list[str]
    - suggested_careers: list[str]
    - dimensions: dict {EI/SN/TF/JP: {name, result, confidence, scores}}
    - raw_scores: dict
    """
    pdf = _ReportPDF()
    pdf.footer_title = "MBTI 人格分析报告"
    _setup_pdf(pdf)
    pdf.add_page()
    w = pdf.w - 40  # 有效宽度

    # ========== 标题页 ==========
    pdf.set_fill_color(*COLOR_PRIMARY)
    pdf.rect(0, 0, pdf.w, 45, style='F')
    pdf.set_y(12)
    pdf.set_font("msyh", "B", 24)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 15, "MBTI 人格分析报告", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*COLOR_TEXT)
    pdf.set_font("msyh", "", 10)
    pdf.ln(30)

    # ========== Section 1: 你的性格类型 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "一、你的性格类型", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "B", 20)
    mbti_type = mbti_result.get("type", "")
    mbti_label = mbti_result.get("label", "")
    pdf.cell(0, 10, f"{mbti_type} · {mbti_label}", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)
    pdf.ln(12)

    # ========== Section 2: 四维度分析 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "二、四维度分析", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)

    dimensions = mbti_result.get("dimensions", {})
    bar_width = w - 60
    bar_height = 6

    for dim_key, dim_data in dimensions.items():
        name = dim_data.get("name", dim_key)
        scores = dim_data.get("scores", {})
        pole_a, pole_b = dim_key[0], dim_key[1]
        score_a = scores.get(pole_a, 0)
        score_b = scores.get(pole_b, 0)
        total = max(score_a + score_b, 1)
        pct_a = score_a / total

        pdf.set_font("msyh", "", 10)
        pdf.cell(0, 6, name, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("msyh", "", 9)
        pdf.cell(30, 5, f"{pole_a}: {score_a}  {pole_b}: {score_b}")
        pdf.ln(2)

        # 绘制水平条形图
        x0 = pdf.get_x() + 30
        y0 = pdf.get_y()
        # 背景条
        pdf.set_fill_color(230, 230, 230)
        pdf.rect(x0, y0, bar_width, bar_height, style='F')
        # 左侧填充（pole_a 占比）
        fill_w = bar_width * pct_a
        pdf.set_fill_color(*COLOR_PRIMARY)
        pdf.rect(x0, y0, fill_w, bar_height, style='F')
        # 标签
        pdf.set_xy(x0, y0 + 1)
        pdf.set_font("msyh", "", 8)
        pdf.set_text_color(255, 255, 255)
        if fill_w > 25:
            pdf.cell(fill_w, 4, pole_a, align="C")
        pdf.set_xy(x0 + fill_w, y0 + 1)
        pdf.set_text_color(*COLOR_TEXT)
        if bar_width - fill_w > 25:
            pdf.cell(bar_width - fill_w, 4, pole_b, align="C")
        pdf.set_text_color(*COLOR_TEXT)
        pdf.set_font("msyh", "", 10)
        pdf.set_xy(20, y0 + bar_height + 4)
        pdf.ln(12)

    pdf.ln(4)

    # ========== Section 3: 核心优势 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "三、核心优势", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)
    strengths = mbti_result.get("strengths", [])
    for s in strengths:
        pdf.cell(5)
        pdf.multi_cell(w - 5, 6, "• " + str(s), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # ========== Section 4: 推荐职业方向 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "四、推荐职业方向", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)
    careers = mbti_result.get("suggested_careers", [])
    for c in careers:
        pdf.cell(5)
        pdf.multi_cell(w - 5, 6, "• " + str(c), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # ========== Section 5: 详细解读 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "五、详细解读", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)
    summary_clean = _strip_markdown(mbti_summary or "")
    pdf.multi_cell(w, 6, summary_clean, new_x="LMARGIN", new_y="NEXT")

    return bytes(pdf.output())


def generate_career_report(user_profile: dict, career_plan: str, mbti_result: dict) -> bytes:
    """
    生成职业发展路径规划报告 PDF，返回 bytes。

    user_profile 结构：
    - basic_info: dict
    - education: list
    - work_experience: list
    - skills: dict {technical, soft, tools}
    - personality: dict {mbti_type, mbti_label, strengths}
    """
    pdf = _ReportPDF()
    pdf.footer_title = "职业发展路径规划报告"
    _setup_pdf(pdf)
    pdf.add_page()
    w = pdf.w - 40

    # ========== 标题页 ==========
    pdf.set_fill_color(*COLOR_ACCENT)
    pdf.rect(0, 0, pdf.w, 45, style='F')
    pdf.set_y(12)
    pdf.set_font("msyh", "B", 24)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 15, "职业发展路径规划报告", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(*COLOR_TEXT)
    pdf.set_font("msyh", "", 10)
    pdf.ln(30)

    # ========== Section 1: 用户画像摘要 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "一、用户画像摘要", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)

    basic = user_profile.get("basic_info", {})
    rows = [
        ("当前职位", basic.get("current_role", "—")),
        ("所在行业", basic.get("current_industry", "—")),
        ("工作年限", str(basic.get("years_of_experience", "—"))),
        ("最高学历", basic.get("education_level", "—")),
    ]
    col_w = w / 2
    for label, val in rows:
        pdf.set_font("msyh", "B", 10)
        pdf.cell(col_w * 0.4, 7, label + "：")
        pdf.set_font("msyh", "", 10)
        pdf.multi_cell(col_w * 0.6, 7, str(val), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # ========== Section 2: MBTI 性格概要 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "二、MBTI 性格概要", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)
    mbti_type = mbti_result.get("type", "") or user_profile.get("personality", {}).get("mbti_type", "")
    mbti_label = mbti_result.get("label", "") or user_profile.get("personality", {}).get("mbti_label", "")
    pdf.multi_cell(w, 6, f"性格类型：{mbti_type}（{mbti_label}）", new_x="LMARGIN", new_y="NEXT")
    strengths = mbti_result.get("strengths", []) or user_profile.get("personality", {}).get("strengths", [])
    if strengths:
        pdf.cell(0, 4, "核心优势：", new_x="LMARGIN", new_y="NEXT")
        for s in strengths[:5]:
            pdf.cell(5)
            pdf.multi_cell(w - 5, 6, "• " + str(s), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    # ========== Section 3: 职业发展规划 ==========
    pdf.set_font("msyh", "B", 14)
    pdf.set_text_color(*COLOR_PRIMARY)
    pdf.cell(0, 8, "三、职业发展规划", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)
    pdf.set_font("msyh", "", 10)
    pdf.set_text_color(*COLOR_TEXT)
    _write_markdown_content(pdf, career_plan or "", w)

    return bytes(pdf.output())
