from pathlib import Path
import pandas as pd
import numpy as np

RANDOM_SEED = 42  # 固定 seed，任何隨機步驟都要用它，確保可重現
np.random.seed(RANDOM_SEED)

# 自動尋找 credit-dirty.csv（檢查當前工作目錄、腳本同層目錄及子目錄）
search_dirs = [Path.cwd(), Path(__file__).resolve().parent]
input_file = None

for base in search_dirs:
    candidate = base / "credit-dirty.csv"
    if candidate.exists():
        input_file = candidate
        break
    matches = list(base.rglob("credit-dirty.csv"))
    if matches:
        input_file = matches[0]
        break

if input_file is None:
    raise FileNotFoundError(
        f"找不到 credit-dirty.csv！目前執行目錄為：{Path.cwd()}，請確認檔案是否已下載或放入專案資料夾中。"
    )

output_file = input_file.parent / "credit-clean.csv"
print(f"讀取檔案路徑: {input_file}")

# 以純字串讀取並去除前後空白
df = pd.read_csv(input_file, dtype=str, keep_default_na=False)
df = df.apply(lambda col: col.str.strip())

# --- 以下接續原本的清洗邏輯 ---
raw_rows = len(df)
print(f"處理前總列數: {raw_rows}")

empty_id_mask = df["ID"] == ""
print(f"隔離列數 (ID 為空): {int(empty_id_mask.sum())} 筆")
df_clean = df[~empty_id_mask].copy()

dup_id_mask = df_clean.duplicated(subset=["ID"], keep="first")
print(f"排除列數 (ID 完全重複): {int(dup_id_mask.sum())} 筆")
df_clean = df_clean[~dup_id_mask].copy()

age_num = pd.to_numeric(df_clean["AGE"], errors="coerce")
df_clean["AGE"] = age_num.where((age_num >= 18) & (age_num <= 100), np.nan).astype("Int64")

valid_marital = {"single", "married", "divorced"}
df_clean["MARITAL_STATUS"] = df_clean["MARITAL_STATUS"].where(
    df_clean["MARITAL_STATUS"].isin(valid_marital), np.nan
)

pay0_num = pd.to_numeric(df_clean["PAY_0"], errors="coerce")
df_clean["PAY_0"] = pay0_num.where((pay0_num >= -2) & (pay0_num <= 9), np.nan).astype("Int64")

df_clean["BILL_AMT1"] = pd.to_numeric(df_clean["BILL_AMT1"], errors="coerce").astype("Float64")
df_clean["default"] = pd.to_numeric(df_clean["default"], errors="coerce").astype("Int64")

def normalize_signup_at(val: str):
    if not val or val == "not-a-date":
        return np.nan
    if len(val) == 10 and val[4] == "-" and val[7] == "-":
        dt = pd.to_datetime(val + " 00:00:00+08:00", utc=True, errors="coerce")
    else:
        dt = pd.to_datetime(val, format="mixed", utc=True, errors="coerce")
    return np.nan if pd.isna(dt) else dt.strftime("%Y-%m-%dT%H:%M:%SZ")

df_clean["signup_at"] = df_clean["signup_at"].apply(normalize_signup_at)
df_clean["LEAK_FUTURE_DEFAULT"] = pd.to_numeric(
    df_clean["LEAK_FUTURE_DEFAULT"], errors="coerce"
).astype("Int64")

clean_rows = len(df_clean)
print(f"處理後總列數: {clean_rows}")

df_clean.to_csv(output_file, index=False)
print(f"已成功輸出至: {output_file}")