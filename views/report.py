import streamlit as st

from exports import REPORT_RESULTS_KEY, make_report


st.title("匯出結果 / Report export")
st.caption("這裡會顯示各頁最近一次的查詢結果。 Results from your most recent query on each page appear here.")
pages = {"patient": "Patient database", "wards": "Ward & organisms", "amr": "AMR explorer"}
snapshots = st.session_state.get(REPORT_RESULTS_KEY, {})
sections = {}
for page, label in pages.items():
    for name, result in snapshots.get(page, {}).items():
        sections[name] = (label, *result)
if not sections:
    st.info("請先在查詢頁取得結果。 Run a query on a data page first.")
    st.stop()

labels = {name: f"{name} · {source}" for name, (source, _, _) in sections.items()}
selected = st.multiselect("選擇報表內容 / Select report sections", list(sections), default=list(sections),
                          format_func=labels.get, key="report_sections")
if not selected:
    st.stop()
file_format = st.radio("檔案格式 / File format", ["Excel", "Word", "CSV (ZIP)"], horizontal=True)
word_limit = 100
if file_format == "Word":
    word_limit = st.number_input("Word 每表最多筆數 / Maximum records per table in Word", min_value=1, value=100)
filter_labels = {
    "Hospital locations": "病房位置 / Hospital locations",
    "Specimen types": "檢體類型 / Specimen types",
    "Organism": "菌種 / Organism",
    "Antibiotic": "抗生素 / Antibiotic",
    "Merge same species or complex": "合併同種或複合群 / Merge same species or complex",
    "Selected organisms": "勾選菌種 / Selected organisms",
    "Organism list search": "菌名搜尋 / Organism list search",
}
report = []
for name in selected:
    _, settings, frame = sections[name]
    filters = []
    preview_filters = []
    for label, value in settings.items():
        if isinstance(value, list):
            value = ", ".join(value)
        english_label = label.rsplit(" / ", 1)[-1]
        filters.append(f"{english_label} · {value}")
        preview_filters.append(f"{filter_labels.get(label, label)} · {value}")
    count = f"{len(frame):,} records"
    count_zh = f"共 {len(frame):,} 筆"
    if file_format == "Word":
        shown = min(word_limit, len(frame))
        count = f"Included {shown:,} of {len(frame):,} records"
        count_zh = f"收錄 {shown:,}／{len(frame):,} 筆"
    st.subheader(name)
    st.text("\n".join(preview_filters))
    st.caption(f"{count_zh} / {count}")
    report.append((name, filters, frame, count))

formats = {
    "Excel": ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "Word": ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "CSV (ZIP)": ("zip", "application/zip"),
}
extension, mime = formats[file_format]
title, settings_title = "匯出結果 / Report export", "Query settings"
st.download_button("下載報表 / Download report", data=lambda: make_report(report, file_format, title, settings_title, word_limit),
                   file_name=f"microbiology_report.{extension}", mime=mime, on_click="ignore")
