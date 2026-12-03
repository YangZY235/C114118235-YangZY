## 轉換摘要 － 對應評分：reproducibility
- 處理前總列數：219　處理後總列數：190
- 被排除／隔離的列數：29　原因：ID 空白 12 列（匯出遺失，不可自編）；ID 重複 17 列（匯出兩次，保留第一筆）
- 做了哪些轉換（逐步寫，至少三個步驟或三個欄位各自的處理）：
  1. 讀檔時把空白、NULL、n/a、na、unknown、?? 統一視為缺值
  2. ID 排除空白、去除重複；AGE 的 -1（43 列）設 NULL；PAY_0 的 late（31 列）轉成 1，並新增旗標欄位 PAY_0_IS_LATE_LABEL
  3. signup_at 統一成 ISO-8601 UTC，無法確定的 88 列設 NULL；LEAK_FUTURE_DEFAULT 保留但標明禁用
- missing_rate：0.0%（門檻 < 20%；計算方式與範圍：ID、PAY_0、default 任一欄缺值的列數 0 ÷ 輸出總列數 190；被排除的列不計入）
- random seed：42（固定值，確保重跑結果一致）
