# 互動式臨床微生物與抗藥性監測平台

這是一個用 Python 製作的查詢網站。你可以查看哪些菌出現在特定病房或檢體中，再查這些菌對不同抗生素的檢測結果。也可以用去識別化的患者 ID 查詢紀錄，或把查詢結果匯出成報表。

更方便的方法->前往網頁版 https://pxkvvogatucgod2utqi9zg.streamlit.app/

## 如何啟動

先準備 Python，再到這個專案資料夾開啟終端機。下列兩行指令會先安裝套件，再啟動網站。

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

啟動後，在瀏覽器打開終端機顯示的網址。兩張主要資料表 [isolate_database.csv](isolate_database.csv) 和 [ast_database.csv](ast_database.csv) 要和 [app.py](app.py) 放在同一層。

## 在網站上可以做什麼

| 頁面 | 可以做的事 |
|---|---|
| **Overview** | 查看平台用途和資料筆數。 |
| **Patient database** | 輸入患者 ID（`anon_id`），查看該患者的培養紀錄和藥敏結果。 |
| **Ward & organisms** | 選擇病房、檢體和菌種，查看菌株數、占比和明細。 |
| **AMR explorer** | 可帶入 Ward 頁的病房和檢體條件，也可在這裡調整。選擇菌名與抗生素後，可查看統計及逐筆藥敏結果。 |
| **Report export** | 選取各頁最近一次的查詢結果，下載 Excel、Word 或 CSV 壓縮檔。 |

例如想看加護病房尿液檢體中的菌，可以先到 **Ward & organisms** 選 `ICU` 和 `Urine`，再到 **AMR explorer** 選菌名與抗生素。查詢完成後，到 **Report export** 選擇要下載的結果。

## 程式怎麼處理資料

1. **讀入兩張 CSV。** 菌株表記錄患者、菌名、培養開單時間、檢體和就醫地點。藥敏表記錄每次抗生素檢測的藥名與結果。
2. **用菌株 ID 串接。** `isolate_id` 就像菌株的編號。同一株可能測過多種抗生素，因此一筆菌株資料可以對應多筆藥敏結果。
3. **按頁面需求計數。** 菌種分布按菌株計數，每個 `isolate_id` 在合計中只算一次。藥敏頁則按每筆有效檢測統計 S（敏感）、I（中介）和 R（抗藥），抗藥率以 R 除以 S、I、R 的合計。重複藥敏紀錄會標記，並照原有規則計入藥敏統計。
4. **顯示並保留查詢結果。** 改變篩選條件時，網站會重新計算圖表和表格。報表頁可取用同一次使用期間各頁最新的查詢結果及其條件。

## 程式檔案分工

| 檔案 | 用途 |
|---|---|
| [app.py](app.py) | 網站入口，設定首頁和側欄導覽。 |
| [views/patient.py](views/patient.py) | 查詢單一患者的菌株與藥敏紀錄。 |
| [views/wards.py](views/wards.py) | 產生菌種分布圖、統計表與明細。 |
| [views/amr.py](views/amr.py) | 計算每種抗生素的 S/I/R、百分比與重複菌株數。 |
| [ward_filters.py](ward_filters.py) | 讓 Ward 和 AMR 共用病房、檢體分類與篩選條件。 |
| [views/report.py](views/report.py) | 讓使用者選擇要匯出的結果和檔案格式。 |
| [exports.py](exports.py) | 保存本次查詢結果並產生下載檔案。 |
| [requirements.txt](requirements.txt) | 列出安裝所需套件。 |

網站用 **Streamlit** 製作畫面與操作元件，用 **pandas** 讀取、串接和統計資料。**openpyxl** 和 **python-docx** 分別用於產生 Excel 和 Word 檔。

平台供教學與資料探索使用。統計以資料中記錄的培養與藥敏結果為準。估算感染發生率、判斷傳播或做臨床決策，需要額外資料與驗證。
