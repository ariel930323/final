from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

from language import tr
from exports import begin_results

from ward_filters import filter_isolates, load_isolates, show_filters


@st.cache_data
def load_ast():
    path = Path(__file__).resolve().parents[1] / "ast_database.csv"
    ast = pd.read_csv(path, dtype=str)
    codes = {"Susceptible": "S", "Intermediate": "I", "Resistant": "R"}
    ast["S/I/R"] = ast["susceptibility"].map(codes)
    return ast.dropna(subset=["isolate_id", "antibiotic", "S/I/R"])


st.title(tr("抗藥性查詢"))
results_for_report = begin_results("amr")
isolates = load_isolates()
wards, specimens = show_filters(isolates, "amr")
matched = filter_isolates(isolates, wards, specimens)
results = matched[["isolate_id", "organism"]].merge(
    load_ast(), on="isolate_id", validate="one_to_many"
)
organisms = sorted(results["organism"].dropna().unique())
if not organisms:
    st.info(tr("這組地點和檢體條件查不到有效的藥敏紀錄。"))
    st.stop()

target_organism = st.selectbox(tr("菌種"), organisms, key="amr_organism")
records = results[results["organism"] == target_organism].copy()
records[tr("重複菌株")] = records.duplicated(["antibiotic", "isolate_id"], keep=False)

# 每筆有效 AST 都計入 S/I/R；重複菌株數則按各藥物的不重複 ID 計算。
summary = pd.crosstab(records["antibiotic"], records["S/I/R"]).reindex(
    columns=["S", "I", "R"], fill_value=0
)
summary["N"] = summary.sum(axis=1)
for code in ["S", "R"]:
    summary[code + "%"] = (summary[code] / summary["N"]).map("{:.1%}".format)
repeated = records[records[tr("重複菌株")]]
summary[tr("重複菌株數")] = repeated.groupby("antibiotic")["isolate_id"].nunique().reindex(
    summary.index, fill_value=0
)

st.subheader(tr("各抗生素的 S/I/R 統計"))
summary_table = summary.rename_axis(tr("抗生素")).reset_index()
st.dataframe(summary_table, hide_index=True, alt=tr("所選菌種的各抗生素藥敏統計"))
settings = {"病房／就醫地點": wards, "檢體類型": specimens, "菌種": target_organism}
results_for_report["藥敏統計"] = (settings, summary_table.assign(organism=target_organism))
st.caption(tr("N 是有效 AST 紀錄筆數，重複紀錄仍計入。"))

target_antibiotic = st.selectbox(tr("查看抗生素明細"), summary.index, key="amr_antibiotic")
drug_details = records.loc[records["antibiotic"] == target_antibiotic, ["isolate_id", "S/I/R", tr("重複菌株")]]
repeated_ids = drug_details.loc[drug_details[tr("重複菌株")], "isolate_id"].unique()
st.caption(tr("明細共 {count} 筆，包含 {repeats} 個重複出現的菌株 ID。", count=len(drug_details), repeats=len(repeated_ids)))
if len(repeated_ids):
    with st.expander(tr("查看重複菌株 ID")):
        st.write(", ".join(sorted(repeated_ids)))
st.dataframe(drug_details, hide_index=True, alt=tr("所選抗生素的逐筆藥敏結果與重複菌株標記"))
results_for_report["抗生素明細"] = (
    {**settings, "抗生素": target_antibiotic},
    drug_details.assign(organism=target_organism, antibiotic=target_antibiotic),
)

drug_url = "https://pubchem.ncbi.nlm.nih.gov/#query=" + quote(target_antibiotic, safe="")
organism_url = "https://www.ncbi.nlm.nih.gov/taxonomy/?term=" + quote(target_organism, safe="")
st.link_button(tr("藥物查詢"), drug_url)
st.link_button(tr("菌種查詢"), organism_url)
