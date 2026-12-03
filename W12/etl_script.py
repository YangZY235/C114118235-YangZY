import pandas as pd
import numpy as np

RANDOM_SEED = 42  # 固定 seed，任何隨機步驟都要用它，確保可重現
np.random.seed(RANDOM_SEED)

# QA 工程師定義的缺值寫法
MISSING = ["", "NULL", "null", "n/a", "N/A", "na", "NA", "unknown", "??"]

df = pd.read_csv("credit-dirty.csv", dtype=str, keep_default_na=False)
df = df.apply(lambda s: s.str.strip())
df = df.replace({m: np.nan for m in MISSING})
n_before = len(df)
print(f"處理前總列數：{n_before}")

# ---- 1. ID：空白排除（客戶：匯出遺失，不能自行編號）----
mask = df["ID"].isna()
print(f"排除 ID 空白：{mask.sum()} 列（匯出遺失，無法對帳，不可自編 ID）")
df = df[~mask]

# ---- 2. ID：重複保留第一筆（客戶：匯出兩次；已確認重複列內容完全相同）----
dup = df.duplicated(subset="ID", keep="first")
conflict = df[df["ID"].duplicated(keep=False)].groupby("ID").nunique(dropna=False).max(axis=1).gt(1).sum()
print(f"排除重複 ID：{dup.sum()} 列（匯出兩次，內容衝突的 ID 數：{conflict}）")
df = df[~dup]

# ---- 3. 數值欄位轉型；超出合法範圍或無法解析 → 設 NULL ----
# PAY_0 的 late：客戶說明是舊系統由催收人員手動標記的「已逾期」，至少逾期 1 個月，
# 沒有記錄確切月數。不是缺值 → 轉成 1（合法範圍內最保守的下限），並加旗標欄位保留「這是下限」的資訊
df["PAY_0_IS_LATE_LABEL"] = (df["PAY_0"].str.lower() == "late").astype(int)
print(f"PAY_0 文字值 'late' 轉成 1（至少逾期 1 個月）：{df['PAY_0_IS_LATE_LABEL'].sum()} 列")
df.loc[df["PAY_0_IS_LATE_LABEL"] == 1, "PAY_0"] = "1"
for c in ["AGE", "PAY_0", "BILL_AMT1", "default", "LEAK_FUTURE_DEFAULT"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
bad_age = df["AGE"].notna() & ~df["AGE"].between(18, 100)
print(f"AGE 超出 18-100（-1）設 NULL：{bad_age.sum()} 列")
df.loc[bad_age, "AGE"] = np.nan
bad_pay = df["PAY_0"].notna() & ~df["PAY_0"].between(-2, 9)
df.loc[bad_pay, "PAY_0"] = np.nan

# default 目標變數：缺值或非 0/1 整列排除，不補值（此資料無此情況）
bad_def = df["default"].isna() | ~df["default"].isin([0, 1])
print(f"排除 default 缺值或非 0/1：{bad_def.sum()} 列")
df = df[~bad_def]

# ---- 4. 類別欄位 ----
df["MARITAL_STATUS"] = df["MARITAL_STATUS"].str.lower()
bad_ms = df["MARITAL_STATUS"].notna() & ~df["MARITAL_STATUS"].isin(["single", "married", "divorced"])
df.loc[bad_ms, "MARITAL_STATUS"] = np.nan

# ---- 5. signup_at：統一成 ISO-8601 UTC；無法解析設 NULL ----
raw = df["signup_at"]
parsed = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns, UTC]")
iso = raw.str.match(r"^\d{4}-\d{2}-\d{2}T.*Z$", na=False)
slash = raw.str.match(r"^\d{4}/\d{2}/\d{2} ", na=False)
parsed[iso] = pd.to_datetime(raw[iso], utc=True)
parsed[slash] = pd.to_datetime(raw[slash], format="%Y/%m/%d %H:%M%z", utc=True)
# 01/02/2024：沒有時間、沒有時區、月日順序有歧義 → 不猜，設 NULL
print(f"signup_at 無法確定（'01/02/2024' 歧義、'not-a-date'）設 NULL：{parsed.isna().sum()} 列")
df["signup_at"] = parsed.dt.strftime("%Y-%m-%dT%H:%M:%SZ")

# ---- 6. LEAK_FUTURE_DEFAULT：未來資訊，保留欄位但禁止當特徵（見 decision_log）----

# ---- 7. 結果 ----
n_after = len(df)
miss = df[["ID", "PAY_0", "default"]].isna().any(axis=1).sum()
print(f"處理後總列數：{n_after}（排除 {n_before - n_after} 列）")
print(f"missing_rate（ID/PAY_0/default 任一缺值 ÷ 輸出總列數）：{miss}/{n_after} = {miss / n_after:.1%}")
print(df.isna().mean().round(3).to_string())

# 輸出檔案必須包含 ID, PAY_0, default（系統會檢查），
# 其他欄位也要留著（不要整欄刪掉）；各欄的型別與範圍要符合「欄位規格」檔。
for c in ["AGE", "PAY_0", "default", "LEAK_FUTURE_DEFAULT"]:
    df[c] = df[c].astype("Int64")
df.to_csv("credit-clean.csv", index=False)
