from pathlib import Path
import pandas as pd
import streamlit as st
from exports import begin_results

st.title("院內群聚警示 / Cluster alert")
results_for_report = begin_results("cluster")

# 1. 設定資料夾路徑（views 的上一層就是 app.py 所在的資料夾）
project_dir = Path(__file__).resolve().parent.parent
bacteria_path = project_dir / "bacteria_resistance_2020_2025.csv"
ward_path = project_dir / "isolate_database.csv"

# 2. 網頁互動設定區（讓使用者自己調參數）
col1, col2, col3 = st.columns(3)
with col1:
    window_days = st.number_input("觀察天數 / Window (days)", min_value=1, max_value=14, value=3)
with col2:
    min_patients = st.number_input("最少不同病人數 / Min patients", min_value=2, max_value=10, value=2)
with col3:
    target_locations = st.multiselect(
        "監測地點 / Locations",
        ["ICU", "IP", "ER", "OP"],
        default=["ICU", "IP"],
    )

# 3. 讀取抗藥性培養資料 + 從 isolate_database.csv 接上病房欄位
cols = [
    "anon_id", "pat_enc_csn_id_coded", "order_proc_id_coded",
    "culture_date", "culture_time", "culture_description",
    "organism", "resistance_label",
]
bacteria = pd.read_csv(bacteria_path, dtype=str, keep_default_na=False, usecols=cols)

ward_cols = ["order_proc_id_coded", "hosp_ward_IP", "hosp_ward_OP", "hosp_ward_ER", "hosp_ward_ICU"]
ward = pd.read_csv(ward_path, dtype=str, keep_default_na=False, usecols=ward_cols)
# 同一張檢驗單可能有多株菌，先去重再合併，避免資料列數變兩倍
ward = ward.drop_duplicates(subset=["order_proc_id_coded"])

data = bacteria.merge(ward, on="order_proc_id_coded", how="left")

# 4. 依優先順序決定單一就醫地點（ICU > ER > IP > OP）
data["location"] = "Unknown"
data.loc[data["hosp_ward_OP"].isin(["1", "1.0"]), "location"] = "OP"
data.loc[data["hosp_ward_IP"].isin(["1", "1.0"]), "location"] = "IP"
data.loc[data["hosp_ward_ER"].isin(["1", "1.0"]), "location"] = "ER"
data.loc[data["hosp_ward_ICU"].isin(["1", "1.0"]), "location"] = "ICU"

# 5. 只留「目標地點」且「有抗藥性標籤」的紀錄
data = data[data["location"].isin(target_locations)]
data = data[data["resistance_label"] != ""]

# 合併日期與時間，並排除同一位病人同次住院重複驗出同一種菌
data["time"] = pd.to_datetime(data["culture_date"] + " " + data["culture_time"], errors="coerce")
data = data.dropna(subset=["time"]).sort_values("time")
data = data.drop_duplicates(subset=["pat_enc_csn_id_coded", "organism"], keep="first")

# 6. 逐筆往回檢查過去 N 天內是否有足夠多不同病人
window = pd.Timedelta(days=int(window_days))
alerts = []

for (location, organism), group in data.groupby(["location", "organism"]):
    for _, row in group.iterrows():
        recent = group[
            (group["time"] >= row["time"] - window) &
            (group["time"] <= row["time"])
        ]
        patients = recent["anon_id"].unique()

        if len(patients) >= min_patients:
            alerts.append({
                "alert_time": row["time"].strftime("%Y-%m-%d %H:%M"),
                "location": location,
                "organism": organism,
                "resistance_label": row["resistance_label"],
                "n_patients": len(patients),
                "patients": "; ".join(patients),
                "trigger_culture": row["order_proc_id_coded"],
            })

# 7. 顯示結果與匯出報表
if not alerts:
    st.info("目前條件下沒有觸發任何群聚警示。 / No cluster alerts triggered under current settings.")
else:
    alerts_df = pd.DataFrame(alerts).sort_values("alert_time", ascending=False)
    st.warning(f"共偵測到 {len(alerts_df):,} 筆群聚警示事件！ / Detected {len(alerts_df):,} cluster alert events!")

    st.dataframe(
        alerts_df,
        hide_index=True,
        column_config={
            "alert_time": "Alert time",
            "location": "Location",
            "organism": "Organism",
            "resistance_label": "Resistance label",
            "n_patients": "Patients count",
            "patients": "Patient IDs",
            "trigger_culture": "Trigger order ID",
        },
    )

    settings = {
        "Window (days)": int(window_days),
        "Min patients": int(min_patients),
        "Locations": target_locations,
    }
    results_for_report["群聚警示 / Cluster alerts"] = (settings, alerts_df)
