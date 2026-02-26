import pandas as pd
import os

# === 核心配置 ===
# 你设定的数据根目录
BASE_DIR = r"D:\workfile\AI 职业咨询系统\data"

def load_onet_data():
    print(f"📂 正在扫描目录: {BASE_DIR}")
    
    # --- 1. 智能路径检查与修正 ---
    if not os.path.exists(BASE_DIR):
        raise FileNotFoundError(f"目录不存在: {BASE_DIR}")

    # 获取目录下所有文件列表
    files_in_dir = os.listdir(BASE_DIR)
    
    # 定义我们需要寻找的三个文件名
    required_files = {
        "occupation": "Occupation Data.xlsx",
        "skills": "Skills.xlsx",
        "content": "Content Model Reference.xlsx"
    }

    # 检查: 如果文件不在根目录，是否在子文件夹里？
    # 很多时候 O*NET 解压后会像这样: data/db_28_0_excel/Occupation Data.xlsx
    actual_dir = BASE_DIR
    if "Occupation Data.xlsx" not in files_in_dir:
        # 尝试寻找是不是有个子文件夹看起来像数据库目录
        subfolders = [f for f in files_in_dir if os.path.isdir(os.path.join(BASE_DIR, f))]
        for sub in subfolders:
            # 检查子文件夹里有没有我们要的文件
            sub_path = os.path.join(BASE_DIR, sub)
            if os.path.exists(os.path.join(sub_path, "Occupation Data.xlsx")):
                print(f"💡 发现文件其实在子目录里: {sub}")
                actual_dir = sub_path
                break
    
    print(f"✅ 最终锁定数据路径: {actual_dir}")

    # --- 2. 开始读取数据 ---
    
    # 读取职位主表
    occ_path = os.path.join(actual_dir, required_files["occupation"])
    if not os.path.exists(occ_path):
        # 如果还是找不到，抛出详细错误，列出当前目录下有什么
        raise FileNotFoundError(
            f"\n❌ 找不到文件: {required_files['occupation']}\n"
            f"   在路径: {actual_dir}\n"
            f"   该目录下实际只有这些文件: {os.listdir(actual_dir)}"
        )
    
    print("正在读取 Occupation Data (职位库)...")
    df_occupations = pd.read_excel(occ_path)
    
    # 读取技能表
    print("正在读取 Skills (技能库)...")
    skills_path = os.path.join(actual_dir, required_files["skills"])
    if not os.path.exists(skills_path):
        raise FileNotFoundError(f"找不到文件: {skills_path}")
    df_skills = pd.read_excel(skills_path)
    
    # 筛选技能
    df_skills = df_skills[df_skills['Scale ID'] == 'IM'] # 只看重要性
    df_skills = df_skills[df_skills['Data Value'] > 3.0] # 只看核心技能
    
    # 读取引用表
    print("正在读取 Content Model (名称索引)...")
    content_path = os.path.join(actual_dir, required_files["content"])
    if not os.path.exists(content_path):
        raise FileNotFoundError(f"找不到文件: {content_path}")
    df_content = pd.read_excel(content_path)
    
    skill_map = dict(zip(df_content['Element ID'], df_content['Element Name']))
    
    print("正在聚合职位与技能 (这需要一点时间)...")
    
    documents = []
    metadatas = []
    ids = []

    # 遍历每个职位
    for index, row in df_occupations.iterrows():
        job_code = row['O*NET-SOC Code']
        job_title = row['Title']
        job_desc = row['Description']
        
        # 找到该职位对应的技能
        job_skills_df = df_skills[df_skills['O*NET-SOC Code'] == job_code]
        
        # 将技能 ID 转为文字名称
        skill_list = []
        for ele_id in job_skills_df['Element ID']:
            if ele_id in skill_map:
                skill_list.append(skill_map[ele_id])
        
        # 去重并取前15个
        skill_list = list(dict.fromkeys(skill_list))
        skills_str = ", ".join(skill_list[:15]) 
        
        # 构建 RAG 文本
        rag_text = (
            f"职位名称: {job_title}\n"
            f"职位描述: {job_desc}\n"
            f"核心技能要求: {skills_str}\n"
            f"数据来源: O*NET数据库"
        )
        
        documents.append(rag_text)
        metadatas.append({
            "source": "onet",
            "code": job_code,
            "title": job_title
        })
        ids.append(f"onet_{job_code}")

    return documents, metadatas, ids

if __name__ == "__main__":
    try:
        docs, metas, ids = load_onet_data()
        
        print("\n" + "="*30)
        print(f"🎉 成功提取了 {len(docs)} 条职位数据！")
        print("="*30)
        
        if len(docs) > 0:
            print("【数据示例】:")
            print(docs[0])
            
    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        print("\n👉 建议: 请看上面报错信息里列出的'实际文件列表'，检查文件名是否匹配。")