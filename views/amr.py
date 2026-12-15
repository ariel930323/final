from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st

from exports import begin_results

from ward_filters import filter_isolates, load_isolates, show_filters


@st.cache_data
def load_ast():
    path = Path(__file__).resolve().parents[1] / "ast_database.csv"
    ast = pd.read_csv(path, dtype=str)
    codes = {"Susceptible": "S", "Intermediate": "I", "Resistant": "R"}
    ast["S/I/R"] = ast["susceptibility"].map(codes)
    return ast.dropna(subset=["isolate_id", "antibiotic", "S/I/R"])


st.title("抗藥性查詢 / AMR explorer")
results_for_report = begin_results("amr")
isolates = load_isolates()
st.subheader("查詢條件 / Query filters")
wards, specimens = show_filters(isolates, "amr")
matched = filter_isolates(isolates, wards, specimens)
results = matched[["isolate_id", "organism"]].merge(
    load_ast(), on="isolate_id", validate="one_to_many"
)
organisms = sorted(results["organism"].dropna().unique())
if not organisms:
    st.info("所選病房和檢體沒有有效的藥敏結果。 No valid susceptibility results match the selected locations and specimens.")
    st.stop()

target_organism = st.selectbox("菌種 / Organism", organisms, key="amr_organism")
records = results[results["organism"] == target_organism].copy()
records["Repeated isolate"] = records.duplicated(["antibiotic", "isolate_id"], keep=False)

# 每筆有效 AST 都計入 S/I/R；重複菌株數則按各藥物的不重複 ID 計算。
summary = pd.crosstab(records["antibiotic"], records["S/I/R"]).reindex(
    columns=["S", "I", "R"], fill_value=0
)
summary["N"] = summary.sum(axis=1)
for code in ["S", "R"]:
    summary[code + "%"] = (summary[code] / summary["N"]).map("{:.1%}".format)
repeated = records[records["Repeated isolate"]]
summary["Repeated isolate count"] = repeated.groupby("antibiotic")["isolate_id"].nunique().reindex(
    summary.index, fill_value=0
)

st.subheader("各抗生素的 S/I/R 統計 / S/I/R counts by antibiotic")
summary_table = summary.rename_axis("Antibiotic").reset_index()
st.dataframe(
    summary_table, hide_index=True,
    alt="Susceptibility by antibiotic for the selected organism.",
)
settings = {
    "Hospital locations": wards,
    "Specimen types": specimens,
    "Organism": target_organism,
}
results_for_report["藥敏統計 / Susceptibility summary"] = (settings, summary_table.assign(organism=target_organism))
st.caption("N 為有效藥敏紀錄的筆數，包含重複紀錄。 N counts valid AST records, including repeats.")

st.subheader("抗生素明細 / Antibiotic records")
target_antibiotic = st.selectbox("選擇抗生素 / Select an antibiotic", summary.index, key="amr_antibiotic")
drug_details = records.loc[records["antibiotic"] == target_antibiotic, ["isolate_id", "S/I/R", "Repeated isolate"]]
repeated_ids = drug_details.loc[drug_details["Repeated isolate"], "isolate_id"].unique()
st.caption(
    f"共 {len(drug_details)} 筆紀錄，其中 {len(repeated_ids)} 個菌株 ID 有重複結果。 "
    f"{len(drug_details)} records, with repeated results for {len(repeated_ids)} isolate IDs."
)
if len(repeated_ids):
    with st.expander("重複菌株 ID / Repeated isolate IDs"):
        st.write(", ".join(sorted(repeated_ids)))
st.dataframe(
    drug_details, hide_index=True,
    column_config={
        "isolate_id": "Isolate ID",
    },
    alt="Individual susceptibility results and repeated isolate flags.",
)
results_for_report["抗生素明細 / Antibiotic records"] = (
    {**settings, "Antibiotic": target_antibiotic},
    drug_details.assign(organism=target_organism, antibiotic=target_antibiotic),
)

drug_url = "https://pubchem.ncbi.nlm.nih.gov/#query=" + quote(target_antibiotic, safe="")
organism_url = "https://www.ncbi.nlm.nih.gov/taxonomy/?term=" + quote(target_organism, safe="")
st.link_button("查詢抗生素 / Look up antibiotic", drug_url)
st.link_button("查詢菌種 / Look up organism", organism_url)
