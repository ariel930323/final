from pathlib import Path

import pandas as pd
import streamlit as st

from language import tr
from exports import begin_results


def find_patient(patient_id, isolates, ast):
    """用患者 ID 查菌株，再用菌株 ID 查藥敏結果。"""
    patient_id = patient_id.strip().upper()
    patient_isolates = isolates[isolates["anon_id"] == patient_id]

    isolate_ids = patient_isolates["isolate_id"].dropna()
    patient_ast = ast[ast["isolate_id"].isin(isolate_ids)]

    return patient_isolates, patient_ast


st.title(tr("患者資料庫"))
results_for_report = begin_results("patient")

# patient.py 放在 views，兩張 CSV 放在 app.py 的同一層。
project_dir = Path(__file__).resolve().parent.parent
isolates = pd.read_csv(project_dir / "isolate_database.csv", dtype=str)
ast = pd.read_csv(project_dir / "ast_database.csv", dtype=str)

patient_id = st.text_input(tr("輸入患者 ID（anon_id）"), placeholder=tr("輸入後按 Enter"), key="patient_query")

if patient_id.strip():
    patient_isolates, patient_ast = find_patient(patient_id, isolates, ast)

    if patient_isolates.empty:
        st.warning(tr("找不到這個患者 ID，請確認輸入是否正確。"))
    else:
        st.subheader(tr("培養與菌株紀錄"))
        columns = [
            "isolate_id", "pat_enc_csn_id_coded", "order_proc_id_coded",
            "order_time_jittered", "age", "gender", "ordering_mode",
            "culture_description", "organism",
        ]
        st.dataframe(patient_isolates[columns], hide_index=True)
        results_for_report["培養紀錄"] = ({"患者 ID": patient_id.strip().upper()}, patient_isolates[["anon_id", *columns]])
        st.caption(tr("採檢時間經過去識別化處理，gender 顯示資料中的原始代碼。"))
        st.subheader(tr("AST 藥敏結果"))

        if patient_ast.empty:
            st.info(tr("這位患者的菌株沒有對應的 AST 紀錄。"))
        else:
            isolate_options = patient_ast["isolate_id"].unique().tolist()
            isolate_options.insert(0, "All")

            selected_id = st.selectbox(tr("選擇菌株 ID"), isolate_options, key="patient_isolate")

            if selected_id == "All":
                selected_ast = patient_ast
            else:
                selected_ast = patient_ast[patient_ast["isolate_id"] == selected_id]

            st.dataframe(selected_ast, hide_index=True)
            results_for_report["藥敏紀錄"] = ({"患者 ID": patient_id.strip().upper(), "菌株 ID": selected_id}, selected_ast)
