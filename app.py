import streamlit as st

from language import tr

st.set_page_config(page_title="AMR Dashboard", layout="wide")
st.sidebar.radio("語言 / Language", ["繁體中文", "English"], key="language")

def overview():
    st.title(tr("專案總覽"))
    st.write(tr("本專案將四份資料整合成可重複使用的查詢平台，讓使用者選擇病房、菌種、檢體與抗生素，即時更新菌種分布及 S/I/R 結果，並連結相關知識網站。"))

page = st.navigation([
    st.Page(overview, title=tr("專案總覽"), default=True),
    st.Page("views/patient.py", title=tr("患者資料庫")),
    st.Page("views/wards.py", title=tr("病房與菌種分布")),
    st.Page("views/amr.py", title=tr("抗藥性查詢")),
    st.Page("views/report.py", title=tr("報表匯出"))
])


page.run()
