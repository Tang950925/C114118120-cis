## 逐項判定與依據

整體判定：**建議放行（所有客觀門檻均達標，保留查核邊界與風險說明）**。經親自讀取並重算 `raw.csv`、`cleaned.csv` 及各棒第 1 版 JSON 報告，對照系統查核預覽與題目門檻，前五棒（DE、BA、DS、ML、Visual）沒有未達成的 DoD 條件。

| 查核層面 | 查核項目 | 查到的數字／重算證據（含檔案與欄位出處） | 門檻標準 | 判定 |
|---|---|---|---|---|
| **資料層面（DE）** | 清洗後缺漏率 | **0%**（實算 `cleaned.csv` 全 10 欄及 4 個建模允許欄位缺值皆為 0；原始 `raw.csv` 2,200 列 × 10 欄，清洗後 2,197 列 × 10 欄） | 不超過 5% | 通過 |
| **資料層面（DE）** | 清洗刪掉的資料列 | **0.14%**（重算：$1 - (2,197 \div 2,200) = 0.001364 \approx 0.14\%$，共刪除 3 列；Noah 摘要寫 0.1% 為小數第一位進位） | 低於 50% | 通過 |
| **商業洞察（BA）** | 群體風險與樣本數核對 | 實算 `cleaned.csv`（`is_suspicious_claim == 'Y'`）整體詐欺率 **0.0510**（112/2,197）；依 `CLAIM_TYPE` 分群：`auto` **0.0973**（68/699，lift 1.91）、`property` **0.0614**（21/342，lift 1.20）、`health` **0.0315**（19/603，lift 0.62）、`life` **0.0136**（4/295，lift 0.27）、`travel` **0.0000**（0/258，lift 0.00）。與 `insight_report.json` 數值完全相符。 | 群別數字可回溯核對且標註樣本數 | 通過（需加註限制） |
| **模型層面（DS）** | 特徵合規性 | `model_report.json` 之 `used_features` 僅含 4 欄：`CLAIM_TYPE`、`CLAIM_AMOUNT`、`POLICY_TENURE_DAYS`、`PRIOR_CLAIMS_COUNT_12M`；`forbidden_features_detected` 為 `[]`、`compliance_passed` 為 `true`。已排除法規禁用欄位 `CLAIMANT_AGE`、`CLAIMANT_GENDER` 及事後欄位 `SIU_CONFIRMED_FRAUD_AFTER`。 | 不得使用受限或事後洩漏特徵 | 通過 |
| **模型層面（DS）** | 過度擬合診斷與切分 | 採用 `gradient_boosting`；`rows_train` 1,647 + `rows_val` 550 = 2,197（驗證比例 `0.2503`，吻合 `test_size: 0.25`）。`train_auc` **0.9127**、`val_auc` **0.9032**，重算過擬合落差 $0.9127 - 0.9032 = \mathbf{0.0095}$，`diagnosis` 為「健康」。 | 無明顯過度擬合 | 通過 |
| **部署層面（ML）** | 推論延遲（p95） | `deployment_report.json` 之 `inference_ms_p95` 為 **1.249 ms**（`p50` 1.162 ms，`inference_trials`: 50），`meets_latency_threshold` 為 `true`。 | 不超過 200 ms | 通過 |
| **部署層面（ML）** | 部署模型一致性 | 與 `model_report.json` 核對：`model_type`（`gradient_boosting`）、`features`（4 欄）、`rebuild`（`rebuild/1`、`test_size: 0.25`、`stratify: true`、`random_state: 42`、`encoding: schema_one_hot`、`imputation: train_median`、`scaling: none`）及 `model_params`（`n_estimators: 100`、`max_depth: 1`）**10 項設定完全相符**。 | 同一份資料、特徵、模型與參數 | 通過 |
| **解釋層面（Visual）** | XAI 覆蓋率與重點 | `xai_report.json` 之 `xai_coverage` 為 **0.9927**（99.3%），`meets_xai_threshold` 為 `true`。主要特徵重要度 `POLICY_TENURE_DAYS`（**0.7228**）最高，與 `model_report.json` 一致；範例案件 `predicted_risk` 0.5246、`top_driver` 為 `POLICY_TENURE_DAYS`。 | 至少 60% | 通過 |
| **解釋層面（Visual）** | 解釋模型一致性 | 與 DS 採用模型之 `model_type`、`features`、`rebuild`、`model_params` 逐欄核對**完全相符**。 | 與採用模型一致 | 通過 |

**憑什麼可以放行：**
1. **資料完整性與合規紅線守住**：刪除比例僅 0.14%（保留 2,197/2,200 列），允許特徵缺漏率 0%；模型僅採用理賠送件當下可得之 4 項特徵，排除法規敏感與事後欄位。
2. **數值可獨立重算且跨棒一致**：經以 `raw.csv` 與 `cleaned.csv` 實算，BA 分群事件率、DS 切分筆數與過擬合落差（0.0095）皆與各 JSON 報告吻合，且 DS、ML、Visual 三份報告的 `rebuild` 與 `model_params` 規格完全對齊。
3. **效能與可解釋性遠超門檻**：p95 延遲 1.249 ms（門檻 200 ms）、XAI 覆蓋率 99.27%（門檻 60%）。

## 不同意系統判定之處

系統查核預覽判定全部「通過」，我在客觀門檻數值上**同意系統判定**，但經人工讀取完整 CSV 與 JSON 檔後，對**查核證據邊界、替代模型取捨與隱含風險**補充以下 4 點保留意見：

1. **「數值與規則一致性」不等於「獨立重新量測」**：系統明確說明，推論延遲（1.249 ms）與 XAI 覆蓋率（0.9927）係由交件 notebook 在平台沙箱算出，系統未另外重測；特徵合規亦以 `model_report.json` 清單為準，是否真的只用這些欄位仍須以實際 notebook 程式碼內容為準。
2. **替代模型權衡未在系統查核中呈現**：`deployment_report.json` 的 `candidates` 中，比較模型 `logistic_regression` 的驗證 AUC 為 **0.9168**（高於採用模型 `gradient_boosting` 的 **0.9032**），且其 p95 延遲 **2.915 ms** 同樣遠低於 200 ms 門檻。雖然採用 `gradient_boosting` 合法且達標，但建議 PM 在期末報告說明為何犧牲約 `0.0136` AUC 而選用速度較快的模型。
3. **受限欄位已被 DE 補值，但 BA 未做公平性檢查**：`raw.csv` 中 `CLAIMANT_AGE` 原缺 65 筆、`CLAIMANT_GENDER` 原缺 44 筆，但在 `cleaned.csv` 中缺值已降為 0（有進行補值），且 `insight_report.json` 註明 `restricted_fairness_check.performed = false`。雖未用於建模，仍建議於交付報告交代此資料處理事實與限制。
4. **小數進位差異與小樣本零風險解讀**：Noah 摘要顯示刪列 0.1%，實算為 **0.14%**（3 / 2,200 = 0.1364%）；此外 `travel` 群體詐欺率為 **0%（n=258）**，不代表未來「零風險」，PM 報告應明確標註樣本數。

## 退件要求

**無**（前五棒成果之各項客觀門檻均已達標，沒有需要退件的項目，所有屬於 DE、BA、DS、ML、Visual 的 DoD 條件皆已達成）。

**為什麼可以交付與交付後的風險：**
- **交付依據**：缺漏率 0%（≤5%）、刪列率 0.14%（<50%）、驗證 AUC 0.9032（過擬合落差 0.0095）、p95 延遲 1.249 ms（≤200 ms）、XAI 覆蓋率 99.27%（≥60%），且 DS／ML／Visual 之模型規格一致。
- **交付後仍存在的具體風險**：(1) 系統未獨立重測延遲、XAI 覆蓋率及實際 notebook 程式碼；(2) 未進行受限欄位（年齡、性別）之公平性檢查；(3) `travel` 群體詐欺率 0% 僅基於 258 筆樣本；(4) 放棄了驗證 AUC 較高的 `logistic_regression`（0.9168 vs 0.9032）。
- 請專案經理 **Alex(PM)** 在撰寫期末報告時，將上述 4 項限制與權衡納入風險說明，並補齊「人機分工」與「DoD 驗收檢核」兩個章節。

## 假設退件案例（選做練習，不計分，不是真的退件）

（選做練習，不計分：不寫也能交件，分數不受影響。要練習的話，寫在下面幾個小標底下，小標保留三個「#」；這一段要寫什麼，見平台上的撰寫說明。不練習的話，這一段可以原樣留著，或整段刪掉。選做區從這個標題開始，到「選做練習到這裡結束」那一行為止：這中間的內容都當成練習，不算評分證據。）

### 假設的數字與門檻

（選做：要練習就把這一行換成你寫的內容。）

### 未達標的原因

（選做：要練習就把這一行換成你寫的內容。）

### 負責角色與改法

（選做：要練習就把這一行換成你寫的內容。）

### 改完後怎麼重新驗證

（選做：要練習就把這一行換成你寫的內容。）

（選做練習到這裡結束：這一行不要刪。這一行以下，或另起一個「#」「##」開頭的新標題，寫的都是正式的查核內容，會列入評分。）
