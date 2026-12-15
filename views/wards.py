import pandas as pd
import streamlit as st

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


st.title("病房與菌種分布 / Ward and species distribution")
results_for_report = begin_results("wards")
isolates = load_isolates().copy()

# 先對不重複的原始菌名做一次標準化轉換，再對應回整張表
unique_raw = isolates["organism"].dropna().unique()
name_to_species = {name: standardize_species(name) for name in unique_raw}
isolates["species"] = isolates["organism"].map(name_to_species)

reset = st.button("重設篩選 / Reset filters", key="ward_reset")

st.subheader("病房位置 / Hospital locations")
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
merge_same = st.toggle(
    "合併同種/複合群菌名 / Merge same species or complex",
    value=True,
    key="ward_merge_species",
)
group_col = "species" if merge_same else "organism"

organisms = sorted(isolates[group_col].dropna().unique())
selected = []
expander_label = (
    f"勾選菌種（共 {len(organisms)} 種） / Select species ({len(organisms)} total)"
    if merge_same
    else f"勾選菌種（共 {len(organisms)} 個原始菌名） / Select organisms ({len(organisms)} raw names)"
)
with st.expander(expander_label):
    if reset:
        st.session_state["ward_species_search"] = ""
    query = st.text_input(
        "尋找菌種 / Search species",
        placeholder="Enter part of a name, e.g. coli",
        key="ward_species_search",
        live=True,
    ).strip().casefold()
    with st.container(horizontal=True):
        select_all = st.button("全選 / Select all", key="ward_select_all")
        clear_all = st.button("清除選擇 / Clear all", key="ward_clear_all")
    matches = [name for name in organisms if query in name.casefold()]
    with st.container(height=300):
        if not matches:
            st.info("沒有符合的物種。 No species match the search text.")
        for organism in organisms:
            key = f"ward_species_{int(merge_same)}_{organism}"
            if reset or select_all or clear_all or key not in st.session_state:
                st.session_state[key] = not clear_all
            if organism in matches:
                st.checkbox(organism, key=key, persist_state="session")
            if st.session_state[key]:
                selected.append(organism)
    st.caption(
        f"搜尋符合 {len(matches)} 種，全部菌種中已勾選 {len(selected)} 種。 "
        f"{len(matches)} matching, {len(selected)} of all selected."
    )

specimens = shared_multiselect("檢體類型 / Specimen types", SPECIMENS, "specimens", "ward", reset)
matched = filter_isolates(isolates, wards, specimens)
matched = matched[matched[group_col].isin(selected)]
if matched.empty:
    st.info("目前的篩選條件沒有符合的菌株。 / No isolates match the current filters.")
    st.stop()

st.subheader("菌種分布 / Species distribution")
total_col = "合計 / Total"
share_col = "占比 / Share (%)"

# 同一菌株可有多個地點旗標，合計仍以每株一次計算。
counts = matched[group_col].value_counts()
flags = {**WARD_COLUMNS, "Unknown": "unknown_ward"}
ward_columns = {flags[ward]: ward for ward in wards}
locations = matched[[group_col, *ward_columns]].melt(
    id_vars=group_col, var_name="flag", value_name="present"
)
locations = locations.loc[locations["present"]].copy()
locations["ward"] = locations["flag"].map(ward_columns)
summary = pd.crosstab(locations[group_col], locations["ward"]).reindex(
    index=counts.index, columns=wards, fill_value=0
)
summary[total_col] = counts
summary[share_col] = counts / len(matched) * 100
summary_table = summary.reset_index()

measure = st.radio("圖表顯示 / Chart display", ["菌株數 / Isolate count", share_col], horizontal=True, key="ward_chart_mode")
chart_col = total_col if measure == "菌株數 / Isolate count" else share_col
chart = summary[chart_col].rename(measure).reset_index()
chart_height = max(180, 55 + 26 * len(chart))
st.caption(
    f"分母為符合條件的 {len(matched):,} 株。單一菌株可能跨多個就醫地點，合計則依 isolate_id 去除重複。 "
    f"Denominator is {len(matched):,} matching isolates. One isolate may appear in multiple care settings; total is deduplicated by isolate_id."
)
with st.container(height=min(510, chart_height + 40)):
    st.bar_chart(
        chart, x=group_col, y=measure, horizontal=True, sort=False,
        x_label="Species" if merge_same else "Organism", y_label=measure,
        height=chart_height, alt="Isolate counts or shares by species for the current filters.",
    )
st.dataframe(
    summary_table, hide_index=True,
    column_config={"species": "Species", "organism": "Organism"},
    alt="Counts by species and hospital location, with unique isolate totals and shares.",
)

settings = {
    "Merge same species or complex": merge_same,
    "Hospital locations": wards,
    "Specimen types": specimens,
    "Selected organisms": "All" if len(selected) == len(organisms) else selected,
}
if query:
    settings["Organism list search"] = query
results_for_report["菌種分布 / Species distribution"] = (settings, summary_table)

st.subheader(f"符合條件的菌株明細 / Matching isolates ({len(matched):,})")
details = matched.rename(columns={column: ward for ward, column in flags.items()})
detail_table = details[
    ["isolate_id", "anon_id", "species", "organism", "specimen_type", "culture_description", *flags]
]
st.dataframe(
    detail_table, hide_index=True,
    column_config={
        "isolate_id": "Isolate ID",
        "anon_id": "Patient ID",
        "species": "Species",
        "organism": "Organism",
        "specimen_type": "Specimen type",
        "culture_description": "Culture description",
    },
    alt="Matching isolates, patients, locations, and specimens.",
)
results_for_report["菌株明細 / Isolate records"] = (settings, detail_table)
