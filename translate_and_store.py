import time
import os

import pandas as pd

import config
from modules.knowledge_base import _load_store_cached, upsert_documents
from modules.llm_client import chat_completion_with_retry, create_llm_client


def translate_text(text: str, llm_client) -> str | None:
    """Use DeepSeek to translate occupation content into professional Chinese."""
    try:
        response = chat_completion_with_retry(
            llm_client,
            model=config.LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是一位职业规划专家和专业翻译。"
                        "请将输入的职业信息翻译为准确、专业、术语标准的中文。"
                    ),
                },
                {"role": "user", "content": f"请翻译以下内容：\n{text}"},
            ],
            temperature=0.1,
        )
        return response.choices[0].message.content
    except Exception as exc:
        print(f"翻译失败: {exc}")
        return None


def build_zh_database(sleep_seconds: float = 0.1):
    if not config.LLM_API_KEY:
        raise RuntimeError("请先设置环境变量 DEEPSEEK_API_KEY。")

    llm_client = create_llm_client()
    occ_path = os.path.join(config.ONET_DIR, "Occupation Data.xlsx")
    print("正在加载 O*NET 原始数据...")
    df_occ = pd.read_excel(occ_path)

    existing_ids = set(_load_store_cached().get("ids", []))
    documents = []
    metadatas = []
    ids = []

    print(f"开始处理 {len(df_occ)} 条数据，翻译后写入主向量库...")
    for _, row in df_occ.iterrows():
        job_id = f"onet_zh_{row['O*NET-SOC Code']}"
        if job_id in existing_ids:
            continue

        english_text = f"Job Title: {row['Title']}\nDescription: {row['Description']}"
        chinese_content = translate_text(english_text, llm_client)
        if not chinese_content:
            continue

        documents.append(chinese_content)
        metadatas.append(
            {
                "title": row["Title"],
                "title_en": row["Title"],
                "code": row["O*NET-SOC Code"],
                "source": "onet_zh",
            }
        )
        ids.append(job_id)
        time.sleep(sleep_seconds)

    upsert_documents(documents, metadatas, ids)
    print(f"中文职业文档已写入主知识库，共新增 {len(ids)} 条。")


if __name__ == "__main__":
    build_zh_database()
