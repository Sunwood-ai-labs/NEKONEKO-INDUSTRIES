# ネコネコインダストリー 造船部門（Shipbuilding Division）

ネコネコインダストリーの「わくわくを、どこへでも。（Wonder to Go.）」および採用ロゴ「ねこ船長」を体現する水上玩具・船舶設計部門です。  
従来の FreeCAD によるベンチマーク船舶系（3DBenchy・英国ナローボート・トロール漁船）の知見を引き継ぎつつ、独自設計のおふろ船シリーズでは **SolidCraft（コード駆動 3D CAD）× FieldCraft（3D 流体・構造 CAE）× Bambu Studio CLI** を統合した造船ワークフローを運用しています。

---

## 1. 造船部門の設計・検証フロー

造船部門の独自設計モデル（`NNI-S` 系列）は、以下の 5 段階で設計・検証し、**データ検証の合格・印刷開始・実物品質合格を明確に分離して記録**します。

1. **コード駆動 B-rep CAD 設計（SolidCraft）**
   - パラメトリック JSON（`.json`）から閉じたソリッド（`.sc` / `.step` / `.stl` / `.3mf`）を生成。
   - **完全サポートレス（オーバーハング ≤ 45°）** と **Print-in-Place（PIP）回転機構（45°砂時計軸受・均一隙間 `0.424 mm`）** を基本とし、過去のサポート除去トラブル（`NNI-TR-001`）や窓垂れ（`NNI-TR-006/007`）を構造レベルで回避する。
   - 干渉 `0 件`・非多様体 `0 件`・ビルドプレート `Z=0.0 mm` 完全接地を `eval.json` で機械検査する。
2. **3D 浸水フラッドフィル静水力学・GZ 復原力解析**
   - 実 STL ボクセル（`0.4 mm`）による 26 近傍フラッドフィルで、回転軸隙間からの浸水経路を含めた浸水限界喫水・排水量・平衡喫水・横メタセンタ高さ（`GM_T`）・傾斜角ごとの復原てこ（GZ 曲線）を算出する。
   - PLA 100% 中実では沈没する条件を明示し、水密壁 3 周＋中空インフィル（Gyroid 15〜25%）を必須条件とする。
3. **3D 流体・構造シミュレーション（FieldCraft 0.8.1）**
   - **自由表面 LBM 浮力・浸水解析**：お湯の水面と重力場のもとで、船内バスタブおよび後部水車ベイの液相率が `0.0`（浸水ゼロ）であることを直接計算で確認する。
   - **造船流体・静構造 FEA**：曳航水槽・風洞・ジェット噴流および屋根押下荷重（`20 N`）に対する最大変位・von Mises 応力を確認する。
4. **スライス・微視的 PIP G-code 監査・サポート preflight（Bambu Studio CLI）**
   - Bambu Lab A1 mini（`0.4 mm` ノズル・水密壁 3 周・サポート無効）で実スライスし、Z 層色替えにより AMS 交換回数・廃材を最小化する。
   - 軸受各高さの実 G-code を実吐出幅（`0.42 mm`）で可視化監査し、PIP 隙間の非溶着を確認する。
   - 全スライス済み `.3mf` に対し `python quality/support-removal-preflight.py <file>` を実行し、`PASS_FILE_ONLY`（サポート経路 0 件）と SHA-256 を保存する。
5. **実機造形・実物検証（DR データ審査とは別枠）**
   - 印刷開始（`PREPARE` / `RUNNING`）、印刷完了（`FINISH`）、実物写真による外観・PIP 回転動作・実物浮遊試験・子ども使用可否はそれぞれ独立して記録する。

---

## 2. ビジュアルハイライト（CAD・CAE シミュレーション・G-code 監査）

※以下は CAD レンダリング・FieldCraft シミュレーション・Bambu Studio 実 G-code 監査画像であり、実機造形写真ではありません。

| 初代：パドル（NNI-S01 PADDLE r00） | 第2世代：バンガード（NNI-S02 VANGUARD r00） |
| --- | --- |
| ![パドル r00 CAD レンダ](../designs/nni-s01-paddle/r00/evidence/iso.png) | ![バンガード r00 CAD レンダ](../designs/nni-s02-vanguard/r00/evidence/mk2_iso.png) |
| 小判型おふろタグボート（水密スタンドパイプ＋4枚羽根パドル水車） | V字フレアおふろレスキュー艇（船底刻印 `HRX-02 AQUA-VANGUARD`＋6枚羽根タービン） |

| 3D VTK 流体・浮力シミュレーション（NNI-S02） | 曳航水槽＆風洞テスト（NNI-S02） |
| --- | --- |
| ![3D VTK 流体シミュレーション](../designs/nni-s02-vanguard/r00/evidence/mk2_vtk_fluid_preview.png) | ![曳航水槽＆風洞テスト](../designs/nni-s02-vanguard/r00/evidence/mk2_towing_wind_preview.png) |

| 3D 復原力＆静構造 FEA（NNI-S02） | 微視的 PIP G-code 監査（軸受 6 断面・実吐出幅 0.42 mm） |
| --- | --- |
| ![3D 復原力＆FEA](../designs/nni-s02-vanguard/r00/evidence/mk2_vtk_stability_fea_preview.png) | ![微視的 PIP G-code 監査](../designs/nni-s02-vanguard/r00/evidence/mk2_pip_gcode_audit.png) |

---

## 3. 造船部門モデル一覧

### 独自設計（SolidCraft × FieldCraft / `NNI-S` 系列）

| 型式・コードネーム | 世代・元プロジェクト | 主要特徴 | 確認済みの段階 | 未確認部分 |
| --- | --- | --- | --- | --- |
| **[パドル（NNI-S01 PADDLE）](../designs/nni-s01-paddle/README.md)** | 初代（`bath-toy-boat` v4） | `148.0 × 82.0 mm`、水密スタンドパイプ（`Z=17.0 mm`）、4本舵輪＋4枚羽根パドル水車、浸水限界 `Z=17.5 mm` | CAD・静水力学・自由表面 LBM・FEA・`PASS_FILE_ONLY`・**実機印刷完了＆お風呂浮遊写真確認済み** | PIP 長期回転動作、耐久性、子ども使用可否 |
| **[バンガード（NNI-S02 VANGUARD）](../designs/nni-s02-vanguard/README.md)**<br>*(船底刻印：`HRX-02 AQUA-VANGUARD`)* | 第2世代（`bath-toy-boat-mk2`） | `163.5 × 87.6 mm`、V字フレア船体・ステルスブリッジ、6本レーダー＋6枚羽根ハイドロタービン、浸水限界 `Z=18.5 mm`、`65°` まで正の復原力 | CAD・GZ復原力・自由表面 LBM・FEA・微視的 PIP G-code 監査・`PASS_FILE_ONLY` 済み。2026-11-25 に A1 mini へパターン B 印刷開始（`PREPARE`）まで確認済み | 印刷完了後の実物写真、外観品質、PIP 回転動作、実物浮力、子ども使用可否 |

### 従来の船舶ベンチマーク・試作系（FreeCAD / 外部基準モデル）

従来の船舶検証記録（`BEN・船舶系統`）は [3Dモデル・試作開発台帳（models-inventory.md）](models-inventory.md) および [船・BEN・Pick-Up Bench・ローバーの調査記録](../quality/history-review-20261113/boat-rover-cases.md) に保持しています。

- **BEN・クリスマス3色**: 2026-11-12 にサポートなし 250/250 層完了（屋根ブリッジ知見の基準）。[設計への知見](../quality/print-knowledge/ben-roof-bridge-20261112/README.md)
- **Benchy Boat 80 r01 / 英国ナローボート r01 / トロール漁船 r05**: 開始・検証片・ファイル検査段階の記録として保持。

---

## 4. MakerWorld 等 3D プリントプラットフォーム公開時の確認事項

造船部門モデルを MakerWorld 等の外部プラットフォームへ公開する場合は、各機体の `r00/exports/`（`.step` / `.stl` / `.3mf`）と `r00/print/`（A1 mini 用 `.gcode.3mf`）をベースに、**実機で印刷完了した実物写真**を必ず撮影・照合したうえで公開します（CG レンダリング画像のみでのプリントプロファイル公開は不可）。
