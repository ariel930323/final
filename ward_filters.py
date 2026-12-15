from pathlib import Path

import pandas as pd
import streamlit as st

from language import tr

WARD_COLUMNS = {
    "ICU": "hosp_ward_ICU",
    "OPD": "hosp_ward_OP",
    "IP": "hosp_ward_IP",
    "ER": "hosp_ward_ER",
}
SPECIMENS = ["Blood", "Urine", "Respiratory", "Other", "Unknown"]


def available_wards(isolates):
    return [ward for ward, column in WARD_COLUMNS.items() if isolates[column].any()] + ["Unknown"]


def specimen_type(description):
    if pd.isna(description):
        return "Unknown"

    name = str(description).strip().upper()
    if name in ("", "NULL", "UNKNOWN", "N/A"):
        return "Unknown"
    if "BLOOD" in name:
        return "Blood"
    if "URINE" in name:
        return "Urine"
    if any(word in name for word in ("RESPIR", "SPUTUM", "BRONCH", "TRACHE")) or name == "BAL":
        return "Respiratory"
    return "Other"


@st.cache_data
def load_isolates():
    path = Path(__file__).resolve().parent / "isolate_database.csv"
    isolates = pd.read_csv(path, dtype={"isolate_id": str})

    # 每個 isolate_id 保留一列。若有重複，沿用組員取最後一列的做法。
    isolates = isolates.dropna(subset=["isolate_id"])
    isolates = isolates.drop_duplicates("isolate_id", keep="last").copy()

    for column in WARD_COLUMNS.values():
        isolates[column] = pd.to_numeric(isolates[column], errors="coerce") == 1

    # 四個就醫地點都沒有標記，就歸到 Unknown。
    isolates["unknown_ward"] = ~isolates[list(WARD_COLUMNS.values())].any(axis=1)
    isolates["specimen_type"] = isolates["culture_description"].map(specimen_type)
    return isolates


def shared_multiselect(label, options, name, page, reset):
    saved_key = "selected_" + name
    widget_key = page + "_" + name

    if reset:
        st.session_state[widget_key] = list(options)
    elif widget_key not in st.session_state:
        st.session_state[widget_key] = st.session_state.get(
            saved_key, list(options)
        )

    selected = st.multiselect(label, options, key=widget_key)
    st.session_state[saved_key] = selected
    return selected


def show_filters(isolates, page, reset=False):
    ward_options = available_wards(isolates)
    specimen_options = SPECIMENS

    wards = shared_multiselect(tr("病房／就醫地點"), ward_options, "wards", page, reset)
    specimens = shared_multiselect(tr("檢體類型"), specimen_options, "specimens", page, reset)

    return wards, specimens


def filter_isolates(isolates, wards, specimens):
    ward_match = pd.Series(False, index=isolates.index)

    for ward in wards:
        if ward == "Unknown":
            ward_match = ward_match | isolates["unknown_ward"]
        else:
            ward_match = ward_match | isolates[WARD_COLUMNS[ward]]

    specimen_match = isolates["specimen_type"].isin(specimens)
    return isolates[ward_match & specimen_match].copy()
