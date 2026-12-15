from pathlib import Path
import pandas as pd
import streamlit as st


# 1. 對照表：網頁顯示的病房名稱 -> CSV 裡的欄位名稱
WARD_COLUMNS = {
    "ICU": "hosp_ward_ICU",
    "OPD": "hosp_ward_OP",
    "IP": "hosp_ward_IP",
    "ER": "hosp_ward_ER",
}

# 2. 網頁上固定的 5 種檢體分類選項
SPECIMENS = ["Blood", "Urine", "Respiratory", "Other", "Unknown"]


def available_wards(isolates):
    """檢查哪些病房在資料裡有出現，整理成選項清單。"""
    ward_list = []
    for ward, column in WARD_COLUMNS.items():
        #只要該病房欄位裡有至少一筆 True，就放進選項清單
        if isolates[column].any():
            ward_list.append(ward)

    ward_list.append("Unknown")
    return ward_list


def specimen_type(description):
    """把原始檢體名稱歸類成 5 大類。"""
    if pd.isna(description):
        return "Unknown"

    name = str(description).strip().upper()

    if name in ("", "NULL", "UNKNOWN", "N/A"):
        return "Unknown"
    if "BLOOD" in name:
        return "Blood"
    if "URINE" in name:
        return "Urine"
    if ("RESPIR" in name) or ("SPUTUM" in name) or ("BRONCH" in name) or ("TRACHE" in name) or (name == "BAL"):
        return "Respiratory"

    return "Other"


@st.cache_data
def load_isolates():
    """讀取菌株資料表，並把病房與檢體欄位整理好。"""
    # 找到同一層資料夾裡的 isolate_database.csv
    path = Path(__file__).resolve().parent / "isolate_database.csv"
    isolates = pd.read_csv(path, dtype={"isolate_id": str})

    # 去掉沒有菌株編號的資料，重複的編號只留最後一筆
    isolates = isolates.dropna(subset=["isolate_id"])
    isolates = isolates.drop_duplicates("isolate_id", keep="last").copy()

    # 把原本的 1 / 0 轉成 True / False，方便後面篩選
    for column in WARD_COLUMNS.values():
        isolates[column] = pd.to_numeric(isolates[column], errors="coerce") == 1

    # 如果不屬於四種病房之一，就標記為 Unknown
    ward_cols = list(WARD_COLUMNS.values())
    isolates["unknown_ward"] = isolates[ward_cols].sum(axis=1) == 0

    # 把每列的檢體描述轉換成 5 大分類
    isolates["specimen_type"] = isolates["culture_description"].map(specimen_type)

    return isolates


def shared_multiselect(label, options, name, page, reset):
    """建立多選下拉選單，並記住使用者選過的條件。"""
    saved_key = "selected_" + name   # 跨分頁共用的記憶名稱
    widget_key = page + "_" + name     # 目前這個分頁的元件名稱

    if reset:
        # 按下「重設篩選」時，恢復成全部勾選
        st.session_state[widget_key] = list(options)
    elif widget_key not in st.session_state:
        # 第一次打開這頁時，看看別頁有沒有存過選項；沒有就預設全選
        st.session_state[widget_key] = st.session_state.get(saved_key, list(options))

    selected = st.multiselect(label, options, key=widget_key)
    st.session_state[saved_key] = selected
    return selected


def show_filters(isolates, page, reset=False):
    """在畫面上同時顯示「病房」和「檢體」兩個多選選單。"""
    ward_options = available_wards(isolates)
    wards = shared_multiselect("病房位置 / Hospital locations", ward_options, "wards", page, reset)
    specimens = shared_multiselect("檢體類型 / Specimen types", SPECIMENS, "specimens", page, reset)
    return wards, specimens


def filter_isolates(isolates, wards, specimens):
    """依照勾選的病房和檢體，篩選出符合條件的資料列。"""
    # 先準備一排全部都是 False 的開關
    ward_match = pd.Series(False, index=isolates.index)

    # 只要符合勾選的「任一」病房，就把開關打開
    for ward in wards:
        if ward == "Unknown":
            ward_match = ward_match | isolates["unknown_ward"]
        else:
            column_name = WARD_COLUMNS[ward]
            ward_match = ward_match | isolates[column_name]

    # 檢體必須在勾選的清單裡 (用 isin)
    specimen_match = isolates["specimen_type"].isin(specimens)

    # 同時符合「病房」且「檢體」
    result = isolates[ward_match & specimen_match].copy()
    return result
