# 🎯 AI 职业咨询系统

> 基于 RAG 的智能职业规划平台，结合简历解析、MBTI 性格测评与向量检索，为用户提供个性化职业发展路径建议。

[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?logo=streamlit)](https://streamlit.io)
[![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white)](https://python.org)

---

## ✨ 功能特性

| 模块 | 说明 |
|------|------|
| 📄 **简历智能解析** | 支持 PDF/Word/TXT 格式，提取基本信息、技能、经历等 |
| 🧠 **MBTI 性格测评** | 48 道标准题 + 根据简历生成的个性化题目，单题翻页、进度可视化 |
| 📊 **职业路径规划** | RAG 检索 + LLM 生成短期/中期/长期目标，技能差距分析 |
| 💬 **深入咨询对话** | 多轮问答，基于用户画像与职业知识库进行追问答疑 |
| 📥 **PDF 报告导出** | MBTI 人格分析报告、职业发展路径规划报告 |
| 📂 **历史记录** | 会话保存、命名、加载，支持反馈评价 |

---

## 🚀 快速开始

### 环境要求

- Python 3.8+
- [DeepSeek API Key](https://platform.deepseek.com/)（用于 LLM 调用）

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置 API Key

在系统环境变量中设置：

```bash
# Windows (PowerShell)
$env:DEEPSEEK_API_KEY="your-api-key"

# Linux / macOS
export DEEPSEEK_API_KEY="your-api-key"
```

也可在运行后，于 Streamlit 侧边栏的「设置」中填写 API Key。

### 启动应用

```bash
streamlit run app.py
```

浏览器访问默认地址 `http://localhost:8501`。

---

## 📁 项目结构

```
AI 职业咨询系统/
├── app.py                 # Streamlit 主应用
├── config.py              # 配置（路径、LLM、向量库等）
├── requirements.txt       # Python 依赖
├── modules/
│   ├── mbti_assessment.py # MBTI 测评（题库、评分、LLM 生成个性化题）
│   ├── resume_parser.py   # 简历解析
│   ├── career_planner.py  # 职业规划 RAG 引擎
│   ├── knowledge_base.py  # 向量检索
│   ├── history.py         # 会话历史管理
│   ├── pdf_report.py      # PDF 报告生成
│   └── visualizations.py  # MBTI 雷达图、职业时间线、技能差距图
├── vector_db/             # 向量库（需单独构建）
├── history/               # 本地会话记录
└── data/                  # 数据目录（按需配置）
```

---

## ⚙️ 配置说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `DEEPSEEK_API_KEY` | DeepSeek API 密钥 | 环境变量 |
| `LLM_BASE_URL` | LLM 服务地址 | `https://api.deepseek.com` |
| `LLM_MODEL` | 模型名称 | `deepseek-chat` |
| 向量库路径 | 职业知识库 | `vector_db/` |

详见 `config.py`。

---

## 📝 使用流程

1. **上传简历** → AI 解析基本信息与技能
2. **MBTI 测评** → 完成 48+ 道题目，获取性格类型与解读
3. **职业规划** → 生成短期/中期/长期目标与技能差距分析
4. **深入咨询** → 对话追问，保存记录与反馈

---

## 📄 License

MIT License
