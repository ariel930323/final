import pandas as pd
import streamlit as st

from language import tr
from exports import begin_results

from ward_filters import (
    SPECIMENS, WARD_COLUMNS, available_wards, filter_isolates, load_isolates,
    shared_multiselect,
)


# 同種／複合群合併規則：統一菌種名稱 -> 原始菌名包含的關鍵字（全大寫比對）
SPECIES_RULES = {
    "Escherichia coli": ("ESCHERICHIA COLI",),
    "Staphylococcus aureus": ("STAPHYLOCOCCUS AUREUS",),
    "Klebsiella pneumoniae": ("KLEBSIELLA PNEUMONIAE",),
    "Klebsiella oxytoca": ("KLEBSIELLA OXYTOCA",),
    "Enterobacter cloacae complex": ("ENTEROBACTER CLOACAE",),
    "Pseudomonas aeruginosa": ("PSEUDOMONAS AERUGINOSA",),
    "Acinetobacter baumannii complex": ("ACINETOBACTER BAUMANNII", "ACINETOBACTER PITTII"),
    "Proteus mirabilis": ("PROTEUS MIRABILIS",),
    "Mycobacterium abscessus": ("MYCOBACTERIUM ABSCESSUS",),
    "Streptococcus salivarius/vestibularis group": ("STREPTOCOCCUS SALIVARIUS",),
    "Mixta calida/gaviniae/intestinalis": ("MIXTA CALIDA",),
}


def standardize_species(organism_name: str) -> str:
    """將同種或同複合群的原始菌名統一；其餘菌種轉為首字大寫以維持排序一致。"""
    upper_name = organism_name.strip().upper()
    for species, keywords in SPECIES_RULES.items():
        if any(kw in upper_name for kw in keywords):
            return species
    return upper_name.capitalize()


st.title(tr("病房與菌種分布"))
results_for_report = begin_results("wards")
isolates = load_isolates().copy()

# 先對不重複的原始菌名做一次標準化轉換，再對應回整張表
unique_raw = isolates["organism"].dropna().unique()
name_to_species = {name: standardize_species(name) for name in unique_raw}
isolates["species"] = isolates["organism"].map(name_to_species)

reset = st.button(tr("重設篩選"), key="ward_reset")

st.subheader(tr("病房／就醫地點"))
ward_options = available_wards(isolates)
saved_wards = st.session_state.get("selected_wards", ward_options)
wards = []
with st.container(horizontal=True):
    for ward in ward_options:
        key = "ward_flag_" + ward
        if reset or key not in st.session_state:
            st.session_state[key] = reset or ward in saved_wards
        if st.checkbox(ward, key=key):
            wards.append(ward)
st.session_state["selected_wards"] = wards

if reset:
    st.session_state["ward_merge_species"] = True
merge_same = st.toggle(tr("合併同種／複合群菌名"), value=True, key="ward_merge_species")
group_col = "species" if merge_same else "organism"

organisms = sorted(isolates[group_col].dropna().unique())
selected = []
expander_label = (
    tr("勾選菌種（共 {count} 種）", count=len(organisms))
    if merge_same
    else tr("勾選菌種（共 {count} 個原始菌名）", count=len(organisms))
)
with st.expander(expander_label):
    if reset:
        st.session_state["ward_species_search"] = ""
    query = st.text_input(tr("搜尋菌名"), placeholder=tr("輸入部分菌名，例如 coli"),
                          key="ward_species_search", live=True).strip().casefold()
    with st.container(horizontal=True):
        select_all = st.button(tr("全選菌種"), key="ward_select_all")
        clear_all = st.button(tr("全取消菌種"), key="ward_clear_all")
    matches = [name for name in organisms if query in name.casefold()]
    with st.container(height=300):
        if not matches:
            st.info(tr("找不到符合搜尋文字的菌名。"))
        for organism in organisms:
            key = f"ward_species_{int(merge_same)}_{organism}"
            if reset or select_all or clear_all or key not in st.session_state:
                st.session_state[key] = not clear_all
            if organism in matches:
                st.checkbox(organism, key=key, persist_state="session")
            if st.session_state[key]:
                selected.append(organism)
    st.caption(tr("搜尋符合 {matches} 種，全部菌種中已勾選 {selected} 種。", matches=len(matches), selected=len(selected)))

specimens = shared_multiselect(tr("檢體類型"), SPECIMENS, "specimens", "ward", reset)
matched = filter_isolates(isolates, wards, specimens)
matched = matched[matched[group_col].isin(selected)]
if matched.empty:
    st.info(tr("目前的病房、檢體和菌種條件沒有符合的菌株。"))
    st.stop()

st.subheader(tr("菌種分布"))
# 病房旗標可重疊。各病房分開計數，合計直接從每株一列的明細計算。
counts = matched[group_col].value_counts().rename(tr("合計"))
flags = {**WARD_COLUMNS, "Unknown": "unknown_ward"}
locations = matched[[group_col, *[flags[ward] for ward in wards]]].melt(
    id_vars=group_col, var_name="flag", value_name="present"
)
locations = locations[locations["present"]]
locations["ward"] = locations["flag"].map({flags[ward]: ward for ward in wards})
summary = pd.crosstab(locations[group_col], locations["ward"]).reindex(
    index=counts.index, columns=wards, fill_value=0
)
summary[tr("合計")] = counts
summary[tr("占比 (%)")] = counts / len(matched) * 100
measure_labels = {name: tr(name) for name in ("菌株數", "占比 (%)")}
mode = st.radio(tr("圖表顯示"), list(measure_labels), format_func=measure_labels.get,
                horizontal=True, key="ward_chart_mode")
st.caption(tr("分母為符合目前全部條件的 {count:,} 株。病房旗標可重疊，合計依 isolate_id 去重。", count=len(matched)))
chart = summary[tr("合計") if mode == "菌株數" else tr(mode)].rename(tr(mode)).reset_index()
chart_height = max(180, 55 + 26 * len(chart))
with st.container(height=min(510, chart_height + 40)):
    st.bar_chart(chart, x=group_col, y=tr(mode), horizontal=True, sort=False,
                 x_label=tr("菌種"), y_label=tr(mode), height=chart_height,
                 alt=tr("依目前條件顯示各菌種的菌株數或占比。"))
summary_table = summary.reset_index()
st.dataframe(summary_table, hide_index=True, alt=tr("各菌種在所選病房的株數、去重合計及占比。"))
settings = {
    "合併同種菌名": merge_same,
    "病房／就醫地點": wards,
    "檢體類型": specimens,
    "菌種勾選": "All" if len(selected) == len(organisms) else selected,
}
if query:
    settings["菌名搜尋文字"] = query
results_for_report["菌種分布"] = (settings, summary_table)

st.subheader(tr("符合條件的菌株明細（{count:,} 筆）", count=len(matched)))
details = matched.rename(columns={col: ward for ward, col in flags.items()})
detail_table = details[
    ["isolate_id", "anon_id", "species", "organism", "specimen_type", "culture_description", *flags]
]
st.dataframe(
    detail_table,
    hide_index=True,
    alt=tr("符合圖表條件的菌株、病人、就醫地點及檢體紀錄。"),
)
results_for_report["菌株明細"] = (settings, detail_table)