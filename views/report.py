import streamlit as st

from exports import make_report
from language import tr


st.title(tr("報表匯出"))
st.caption(tr("各查詢頁最近一次的結果會顯示在這裡。"))
pages = {"patient": "患者資料庫", "wards": "病房與菌種分布", "amr": "抗藥性查詢"}
snapshots = st.session_state.get("report_results", {})
sections = {}
for page, label in pages.items():
    for name, result in snapshots.get(page, {}).items():
        sections[name] = (label, *result)
if not sections:
    st.info(tr("請先前往查詢頁取得結果。"))
    st.stop()

labels = {name: f"{tr(source)} · {tr(name)}" for name, (source, _, _) in sections.items()}
selected = st.multiselect(tr("選擇匯出內容"), list(sections), default=list(sections),
                          format_func=labels.get, key="report_sections")
if not selected:
    st.stop()
file_format = st.radio(tr("檔案格式"), ["Excel", "Word", "CSV (ZIP)"], horizontal=True)
word_limit = 100
if file_format == "Word":
    word_limit = st.number_input(tr("Word 每張表最多收錄筆數"), min_value=1, value=100)
report = []
for name in selected:
    source, settings, frame = sections[name]
    filters = []
    for label, value in settings.items():
        if isinstance(value, list):
            value = ", ".join(value)
        elif value == "All":
            value = tr("全部")
        filters.append(f"{tr(label)} · {value}")
    count = tr("共 {count:,} 筆", count=len(frame))
    if file_format == "Word":
        count = tr("收錄 {shown:,} / {total:,} 筆", shown=min(word_limit, len(frame)), total=len(frame))
    st.subheader(labels[name])
    st.text("\n".join(filters))
    st.caption(count)
    report.append((tr(name), filters, frame, count))

formats = {
    "Excel": ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "Word": ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "CSV (ZIP)": ("zip", "application/zip"),
}
extension, mime = formats[file_format]
title, settings_title = tr("報表匯出"), tr("查詢條件")
st.download_button(tr("下載報表"), data=lambda: make_report(report, file_format, title, settings_title, word_limit),
                   file_name=f"microbiology_report.{extension}", mime=mime, on_click="ignore")
