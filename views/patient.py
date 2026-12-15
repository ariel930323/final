from pathlib import Path

import pandas as pd
import streamlit as st

from exports import begin_results

# 自訂查詢函式：串接「isolate_database」與「ast_database」
def find_patient(patient_id, isolates, ast):
    """用患者 ID 查菌株，再用菌株 ID 查藥敏結果。"""
    # 先格式化後輸入，從菌株總表中找出 anon_id 符合該患者的所有培養紀錄
    patient_id = patient_id.strip().upper()
    patient_isolates = isolates[isolates["anon_id"] == patient_id]

    # 取出該患者所有的菌株編號 (isolate_id)，並排除空值 (dropna)
    isolate_ids = patient_isolates["isolate_id"].dropna()

    # 用 .isin() 找出 ast_database 中屬於這批菌株編號的所有抗生素檢測結果
    patient_ast = ast[ast["isolate_id"].isin(isolate_ids)]

    return patient_isolates, patient_ast


# 初始化本頁
st.title("患者資料庫 / Patient database")
results_for_report = begin_results("patient")

# 取得專案根目錄路徑
project_dir = Path(__file__).resolve().parent.parent

# 讀取兩張關聯資料表；設定 dtype=str 強制所有欄位當作純文字讀取
isolates = pd.read_csv(project_dir / "isolate_database.csv", dtype=str)
ast = pd.read_csv(project_dir / "ast_database.csv", dtype=str)


# 設置查詢輸入框，並呼叫上面的 function
patient_id = st.text_input(
    "輸入患者 ID / Enter patient ID",
    placeholder="輸入後按 Enter 搜尋 / Press Enter to search.",
    key="patient_query",
)

if patient_id.strip():
    patient_isolates, patient_ast = find_patient(patient_id, isolates, ast)

    # 查找並回傳資料
    if patient_isolates.empty:
        st.warning("找不到這個患者 ID，請確認後再試。 / No patient matches this ID. Check the ID and try again.")
    else:
        st.subheader("培養與菌株紀錄 / Cultures and isolates")
        columns = [
            "isolate_id", "pat_enc_csn_id_coded", "order_proc_id_coded",
            "order_time_jittered", "age", "gender", "ordering_mode",
            "culture_description", "organism",
        ]

        st.dataframe(
            patient_isolates[columns], hide_index=True,
            column_config={
                "isolate_id": "Isolate ID",
                "pat_enc_csn_id_coded": "Encounter ID",
                "order_proc_id_coded": "Order ID",
                "order_time_jittered": "Culture order time",
                "age": "Age",
                "gender": "Gender",
                "ordering_mode": "Ordering mode",
                "culture_description": "Specimen description",
                "organism": "Organism",
            },
        )
        # 將查詢結果存入報表匯出物件
        results_for_report["培養紀錄 / Culture records"] = (
            {"患者 ID / Patient ID": patient_id.strip().upper()},
            patient_isolates[["anon_id", *columns]],
        )

        # 下面區塊顯示對應菌株的抗生素藥敏結果
        st.subheader("藥敏結果 / Antimicrobial susceptibility results")

        # 整理該患者所有不重複的菌株 ID，並在最前面插入 "All" 作為預設全選選項
        if patient_ast.empty:
            st.info("此患者的菌株沒有藥敏紀錄。 / No AST records match this patient’s isolates.")
        else:
            isolate_options = patient_ast["isolate_id"].unique().tolist()
            isolate_options.insert(0, "All")

            selected_id = st.selectbox(
                "選擇菌株 ID / Select isolate ID", isolate_options,
                format_func=lambda value: "All" if value == "All" else value,
                key="patient_isolate",
            )

            if selected_id == "All":
                selected_ast = patient_ast
            else:
                selected_ast = patient_ast[patient_ast["isolate_id"] == selected_id]

            st.dataframe(
                selected_ast, hide_index=True,
                column_config={
                    "isolate_id": "Isolate ID",
                    "antibiotic": "Antibiotic",
                    "susceptibility": "Susceptibility",
                },
            )
            # 將查詢結果存入報表匯出物件
            results_for_report["藥敏紀錄 / AST records"] = (
                {
                    "患者 ID / Patient ID": patient_id.strip().upper(),
                    "菌株 ID / Isolate ID": selected_id,
                },
                selected_ast,
            )