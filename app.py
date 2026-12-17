from pathlib import Path

import pandas as pd
import streamlit as st

st.set_page_config(page_title="抗藥性監測平台/AMR Dashboard", layout="wide")

#@st.cache_data 會把算好的結果暫存起來，避免每次切換頁面都要重新讀取整個 CSV
@st.cache_data
def overview_counts(isolate_path, ast_path, source_versions):
    """計算資料庫總共有幾位病人、幾株細菌、幾筆藥敏紀錄。"""
    isolates = pd.read_csv(isolate_path, usecols=["anon_id", "isolate_id"], dtype=str)
    ast = pd.read_csv(ast_path, usecols=["isolate_id"], dtype=str)
    return isolates["anon_id"].nunique(), isolates["isolate_id"].nunique(), len(ast)

def overview():
    st.title("互動式臨床微生物與抗藥性監測平台/Interactive Clinical Microbiology and Antimicrobial Resistance Dashboard")
    st.write("從培養紀錄探索不同病房與檢體的菌種分布，以及各菌種對不同抗生素的藥敏結果。")
    st.write("Explore organism distributions across hospital locations and specimen types, and review antimicrobial susceptibility results.")
    

    st.header("資料摘要/Dataset summary")
    st.write("平台以菌株ID串接兩張去識別化資料表，連結培養與菌株紀錄及抗生素感受性試驗 (AST) 結果。")
    st.write("Two deidentified tables link culture and isolate records with antimicrobial susceptibility testing (AST) results by isolate ID.")
    project_dir = Path(__file__).resolve().parent
    isolate_path = project_dir / "isolate_database.csv"
    ast_path = project_dir / "ast_database.csv"
    source_versions = (isolate_path.stat().st_mtime_ns, ast_path.stat().st_mtime_ns)
    patients, isolates, ast_records = overview_counts(isolate_path, ast_path, source_versions)
    st.markdown(
    f"目前資料共含有 **{patients:,} 位患者** · **{isolates:,} 株菌株** · **{ast_records:,} 筆原始藥敏紀錄**  \n"
    f"Current data contains **{patients:,} patients** · **{isolates:,} isolates** · **{ast_records:,} raw AST records**"
    )

    st.header("查詢功能/Explore the data")
    st.markdown("""
- **患者資料庫/Patient database** · 輸入去識別化患者 ID，查詢培養、菌株及藥敏明細。  
  Enter a deidentified patient ID to view cultures, isolates, and susceptibility records.
- **病房與菌種分布/Ward & organisms** · 選擇病房、檢體和菌種，查看菌株數、占比及逐株明細。  
  Filter by hospital location, specimen, and organism to view isolate counts, percentages, and details.
- **抗藥性查詢/AMR explorer** · 沿用病房與檢體條件，選擇菌種和抗生素，查看 S/I/R 與抗藥率。  
  Carry over hospital location and specimen filters, then select an organism and antibiotic to review S/I/R and resistance percentages.
- **抗藥性群聚警示/AMR cluster alert** · 監測3 天內同地點、同菌種出現 2 位以上不同病人的 ESBL、MRSA、CRE、CRAB 警示。 
  Monitor for ESBL, MRSA, CRE, and CRAB clusters with 2+ unique patients within 3 days.
- **匯出結果/Report export** · 選取最近的查詢結果與篩選條件，下載 Excel、Word 或 CSV 壓縮檔。  
  Download recent results and their filters as Excel, Word, or zipped CSV files.
""")

    st.header("使用範圍/Scope of use")
    st.write("平台供教學與資料探索使用。菌種分布以培養紀錄為基礎。感染發生率、傳播與臨床決策需另有資料與驗證。")
    st.write("This dashboard supports teaching and data exploration. Organism distributions are based on culture records. Estimating infection incidence, assessing transmission, or making clinical decisions requires additional data and validation.")


page = st.navigation([
    st.Page(overview, title="專案總覽/Overview", default=True),
    st.Page("views/patient.py", title="患者資料庫/Patient database"),
    st.Page("views/wards.py", title="病房與菌種分布 / Ward & organisms"),
    st.Page("views/amr.py", title="抗藥性查詢 / AMR explorer"),
    st.Page("views/cluster.py", title="群聚警示 / Cluster alert"),
    st.Page("views/report.py", title="匯出結果 / Report export"),
])


page.run()
