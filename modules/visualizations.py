"""
职业咨询系统 - 可视化图表模块
使用 plotly 生成 MBTI 雷达图、技能差距图、职业时间线和维度条形图
"""

import re
import plotly.graph_objects as go


# 通用布局配置
_COMMON_LAYOUT = {
    "paper_bgcolor": "rgba(0,0,0,0)",
    "plot_bgcolor": "rgba(0,0,0,0)",
    "font": {"color": "#FFFFFF", "size": 12},
    "margin": dict(l=20, r=20, t=40, b=20),
    "height": 350,
    "showlegend": True,
    "legend": {"orientation": "h", "yanchor": "top", "y": 1.02, "xanchor": "center", "x": 0.5},
}


def create_mbti_radar(mbti_result: dict) -> go.Figure:
    """
    创建 MBTI 四维度雷达图。
    每个维度显示两极得分比例（0-100%），第一极（如 E）为正向比例。
    """
    dimensions = mbti_result.get("dimensions", {})
    if not dimensions:
        return _empty_figure("暂无 MBTI 数据")

    dim_order = ["EI", "SN", "TF", "JP"]
    theta_labels = []
    r_values = []

    for dim_key in dim_order:
        if dim_key not in dimensions:
            continue
        dim = dimensions[dim_key]
        scores = dim.get("scores", {})
        pole_a, pole_b = dim_key[0], dim_key[1]
        total = scores.get(pole_a, 0) + scores.get(pole_b, 0)
        if total == 0:
            ratio = 50
        else:
            ratio = (scores.get(pole_a, 0) / total) * 100
        name = dim.get("name", dim_key)
        theta_labels.append(f"{name}\n{pole_a} vs {pole_b}")
        r_values.append(ratio)

    if not theta_labels:
        return _empty_figure("暂无 MBTI 数据")

    fig = go.Figure()
    fig.add_trace(
        go.Scatterpolar(
            r=r_values + [r_values[0]],
            theta=theta_labels + [theta_labels[0]],
            fill="toself",
            fillcolor="rgba(99, 102, 241, 0.3)",
            line=dict(color="#6366F1", width=2),
            name="MBTI 维度得分",
        )
    )

    fig.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(
                visible=True,
                range=[0, 100],
                tickfont=dict(color="#E5E7EB"),
                gridcolor="rgba(255,255,255,0.1)",
            ),
            angularaxis=dict(
                gridcolor="rgba(255,255,255,0.1)",
                linecolor="rgba(255,255,255,0.2)",
                tickfont=dict(color="#E5E7EB"),
            ),
        ),
        **{**_COMMON_LAYOUT, "height": 400, "showlegend": False},
    )
    return fig


# 技能差距图：已具备/待学习/额外优势 的直观颜色（与图例一致）
COLOR_HAVE = "#22C55E"      # 已具备 - 绿色
COLOR_TO_LEARN = "#F97316"  # 待学习 - 橙色
COLOR_BONUS = "#06B6D4"     # 额外优势 - 青色

def create_skill_gap_chart(
    current_skills: list[str], target_skills: list[str]
) -> go.Figure:
    """
    创建技能差距水平条形图。
    - 已具备（绿色）：当前与目标交集
    - 待学习（橙色）：目标中有但当前没有
    - 额外优势（青色）：当前有但目标中未要求
    """
    current_set = set(s.strip() for s in current_skills if s and s.strip())
    target_set = set(s.strip() for s in target_skills if s and s.strip())

    matched = list(current_set & target_set)
    to_learn = list(target_set - current_set)
    bonus = list(current_set - target_set)

    all_skills = []
    colors = []
    for s in matched:
        all_skills.append(s)
        colors.append(COLOR_HAVE)
    for s in to_learn:
        all_skills.append(s)
        colors.append(COLOR_TO_LEARN)
    for s in bonus:
        all_skills.append(s)
        colors.append(COLOR_BONUS)

    if not all_skills:
        return _empty_figure("暂无技能数据")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=all_skills,
            x=[1] * len(all_skills),
            orientation="h",
            marker_color=colors,
            showlegend=False,
            textposition="outside",
            textfont=dict(color="#FFFFFF"),
        )
    )

    # 图例与柱子颜色一致：已具备绿、待学习橙、额外优势青
    fig.update_layout(
        **{**_COMMON_LAYOUT, "height": 400},
        xaxis=dict(
            visible=False,
            range=[0, 1.5],
        ),
        yaxis=dict(
            autorange="reversed",
            tickfont=dict(color="#FFFFFF"),
            gridcolor="rgba(255,255,255,0.05)",
        ),
        annotations=[
            dict(x=0.12, y=1.08, xref="paper", yref="paper", text="■ 已具备", showarrow=False, font=dict(color=COLOR_HAVE, size=12)),
            dict(x=0.32, y=1.08, xref="paper", yref="paper", text="■ 待学习", showarrow=False, font=dict(color=COLOR_TO_LEARN, size=12)),
            dict(x=0.52, y=1.08, xref="paper", yref="paper", text="■ 额外优势", showarrow=False, font=dict(color=COLOR_BONUS, size=12)),
        ],
    )
    return fig


def create_career_timeline(plan_text: str) -> go.Figure:
    """
    解析职业规划文本中的时间节点，生成三阶段时间线图。
    支持解析：短期/0-6个月、中期/6-18个月、长期/2-5年
    """
    text = plan_text or ""

    # 多组正则，优先匹配带具体内容的句式；内容长度放宽以便列出具体目标
    short_patterns = [
        r"短期目标[（(]0[-–]?6\s*个?月[)）][：:]\s*([^\n#]+?)(?=\n\s*[-*]?\s*中期|\n#|中期目标|$)",
        r"短期[：:]\s*([^\n#]+?)(?=\n\s*[-*]?\s*中期|\n#|中期目标|$)",
        r"0[-–]?6\s*个?月[：:]\s*([^\n#]+?)(?=\n|6[-–]?18|中期|$)",
        r"短期目标[：:]\s*(.+?)(?=中期|长期|$)",
    ]
    mid_patterns = [
        r"中期目标[（(]6[-–]?18\s*个?月[)）][：:]\s*([^\n#]+?)(?=\n\s*[-*]?\s*长期|\n#|长期目标|$)",
        r"中期[：:]\s*([^\n#]+?)(?=\n\s*[-*]?\s*长期|\n#|长期目标|$)",
        r"6[-–]?18\s*个?月[：:]\s*([^\n#]+?)(?=\n|2[-–]?5\s*年|长期|$)",
        r"中期目标[：:]\s*(.+?)(?=短期|长期|$)",
    ]
    long_patterns = [
        r"长期目标[（(]2[-–]?5\s*年[)）][：:]\s*([^\n#]+?)(?=\n|技能差距|具体行动|$)",
        r"长期[：:]\s*([^\n#]+?)(?=\n#|技能差距|具体行动|$)",
        r"2[-–]?5\s*年[：:]\s*([^\n#]+?)(?=\n|技能|$)",
        r"长期目标[：:]\s*(.+?)(?=短期|中期|$)",
    ]
    max_content_len = 100

    def extract_first_match(patterns: list, default: str) -> str:
        for pat in patterns:
            m = re.search(pat, text, re.DOTALL | re.IGNORECASE)
            if m:
                content = m.group(1).strip()
                content = re.sub(r"\s+", " ", content)
                if len(content) > max_content_len:
                    content = content[: max_content_len - 1] + "…"
                return content if content else default
        return default

    short_content = extract_first_match(short_patterns, "（请查看下方报告详情）")
    mid_content = extract_first_match(mid_patterns, "（请查看下方报告详情）")
    long_content = extract_first_match(long_patterns, "（请查看下方报告详情）")

    # 短期/中期/长期明显色差，便于区分
    phases = [
        {"label": "短期 (0-6月)", "content": short_content, "x0": 0, "x1": 1, "color": "rgba(59, 130, 246, 0.55)", "line": "#3B82F6", "linewidth": 1, "subtitle": ""},
        {"label": "中期 (6-18月)", "content": mid_content, "x0": 1, "x1": 2, "color": "rgba(139, 92, 246, 0.55)", "line": "#8B5CF6", "linewidth": 1, "subtitle": ""},
        {"label": "长期 (2-5年)", "content": long_content, "x0": 2, "x1": 3, "color": "rgba(16, 185, 129, 0.5)", "line": "#10B981", "linewidth": 2, "subtitle": "▼ 目标终点"},
    ]

    shapes = []
    annotations = []
    for p in phases:
        shapes.append(
            dict(
                type="rect",
                xref="x",
                yref="paper",
                x0=p["x0"],
                y0=0.1,
                x1=p["x1"],
                y1=0.9,
                fillcolor=p["color"],
                line=dict(color=p["line"], width=p.get("linewidth", 1)),
                layer="below",
            )
        )
        text_line = f"<b>{p['label']}</b><br>{p['content']}"
        if p.get("subtitle"):
            text_line += f"<br><span style='color:rgba(255,255,255,0.85);font-size:10px;'>{p['subtitle']}</span>"
        annotations.append(
            dict(
                x=(p["x0"] + p["x1"]) / 2,
                y=0.5,
                xref="x",
                yref="paper",
                text=text_line,
                showarrow=False,
                font=dict(color="#E5E7EB", size=11),
            )
        )

    fig = go.Figure()
    fig.update_layout(
        **{k: v for k, v in _COMMON_LAYOUT.items() if k != "showlegend"},
        showlegend=False,
        shapes=shapes,
        annotations=annotations,
        xaxis=dict(
            range=[-0.1, 3.1],
            showticklabels=True,
            tickvals=[0.5, 1.5, 2.5],
            ticktext=["0-6月", "6-18月", "2-5年"],
            zeroline=False,
            showgrid=False,
            tickfont=dict(color="#E5E7EB"),
        ),
        yaxis=dict(
            visible=False,
            range=[0, 1],
        ),
    )
    return fig


def create_dimension_bars(mbti_result: dict) -> go.Figure:
    """
    为 MBTI 四维度创建发散式水平条形图。
    左侧为一极，右侧为另一极，主导侧高亮，非主导侧灰色。
    """
    dimensions = mbti_result.get("dimensions", {})
    if not dimensions:
        return _empty_figure("暂无 MBTI 数据")

    dim_order = ["EI", "SN", "TF", "JP"]
    dim_names = {"EI": "能量方向 E-I", "SN": "信息获取 S-N", "TF": "决策方式 T-F", "JP": "生活态度 J-P"}

    y_labels = []
    left_scores = []
    right_scores = []
    left_colors = []
    right_colors = []
    left_texts = []
    right_texts = []

    for dim_key in dim_order:
        if dim_key not in dimensions:
            continue
        dim = dimensions[dim_key]
        scores = dim.get("scores", {})
        pole_a, pole_b = dim_key[0], dim_key[1]
        score_a = scores.get(pole_a, 0)
        score_b = scores.get(pole_b, 0)
        if score_a + score_b == 0:
            score_a, score_b = 3.5, 3.5

        dominant = dim.get("result", pole_a)
        color_a = "#6366F1" if pole_a == dominant else "rgba(107, 114, 128, 0.5)"
        color_b = "#6366F1" if pole_b == dominant else "rgba(107, 114, 128, 0.5)"

        y_labels.append(dim_names.get(dim_key, dim_key))
        left_scores.append(-score_a)
        right_scores.append(score_b)
        left_colors.append(color_a)
        right_colors.append(color_b)
        left_texts.append(f"{pole_a} {score_a}")
        right_texts.append(f"{score_b} {pole_b}")

    if not y_labels:
        return _empty_figure("暂无 MBTI 数据")

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=y_labels,
            x=left_scores,
            orientation="h",
            name="左极",
            marker_color=left_colors,
            base=[0] * len(left_scores),
            showlegend=False,
            text=left_texts,
            textposition="outside",
            textfont=dict(color="#E5E7EB"),
        )
    )
    fig.add_trace(
        go.Bar(
            y=y_labels,
            x=right_scores,
            orientation="h",
            name="右极",
            marker_color=right_colors,
            base=[0] * len(right_scores),
            showlegend=False,
            text=right_texts,
            textposition="outside",
            textfont=dict(color="#E5E7EB"),
        )
    )

    fig.update_layout(
        **{k: v for k, v in _COMMON_LAYOUT.items() if k not in ("height", "showlegend")},
        height=350,
        barmode="overlay",
        bargap=0.2,
        xaxis=dict(
            title="",
            zeroline=True,
            zerolinecolor="rgba(255,255,255,0.3)",
            zerolinewidth=1,
            range=[-8, 8],
            tickfont=dict(color="#E5E7EB"),
            gridcolor="rgba(255,255,255,0.05)",
        ),
        yaxis=dict(
            tickfont=dict(color="#E5E7EB"),
            gridcolor="rgba(255,255,255,0.05)",
            autorange="reversed",
        ),
        showlegend=False,
    )
    return fig


def _empty_figure(message: str) -> go.Figure:
    """返回空状态提示图"""
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=14, color="#9CA3AF"),
    )
    fig.update_layout(**_COMMON_LAYOUT)
    return fig
