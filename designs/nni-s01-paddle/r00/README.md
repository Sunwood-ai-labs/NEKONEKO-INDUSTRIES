# パドル r00

- 作成日時・記録者: 2026-11-23 設計・解析（2026-11-28 ネコネコインダストリー造船部門へ統合）
- 元リビジョンと相対パス: 元版なし（`bath-toy-boat` v4 完成版を初版 `r00` として取り込み）
- 状態（採用・不採用・保留）: 採用（造船部門の初代ベースライン。後継機は [バンガード r00](../../nni-s02-vanguard/r00/README.md)）
- 関連する要求・不具合・DR記録: [造船部門ドキュメント](../../../docs/shipbuilding-division.md) / [過去の不具合と再発防止](../../../docs/過去の不具合と再発防止.md)

## 何が起きたか

お風呂で安全に浮いて遊べる 3D プリント船として、サポートなし一発造形（Print-in-Place）で回転ギミックと完全水密を両立する設計に着手した。初期検討で「喫水下に抜ける回転軸穴から浸水して沈む」リスクが判明したため、貫通スタンドパイプと高床水車ポッドで遮水しつつ、薄肉バスタブ構造で排水量を確保する v4 構成へ統合した。

## なぜ、何を変えたか

| 部位・項目 | この版（r00）の値・形状 | 採用理由 | 根拠 |
| --- | --- | --- | --- |
| 全体寸法 | 全長 `148.0 mm` × 全幅 `82.0 mm` × ハル高 `28.0 mm`（船首リム `Z=33.0 mm`） | A1 mini（`180 mm` 角）に余裕で収まり、誤飲防止サイズを満たす | [eval.json](evidence/eval.json) |
| 遮水機構 | 前方スタンドパイプ上端 `Z=17.0 mm`、後方スピルウェイ敷居 `Z=16.5 mm` | 軸受隙間（`0.424 mm`）からの船内浸水を堰き止め、浸水限界喫水 `Z=17.5 mm` を確保 | [section_y0.png](evidence/section_y0.png) |
| PIP 回転機構 | 前方4本スポーク舵輪（`Periscope_Spinner`）＋後方4枚羽根パドル水車（`Water_Wheel`） | 45°砂時計型軸受＋均一隙間 `0.424264 mm` により、サポートなしで上下抜け止めと非溶着を両立 | [iso.png](evidence/iso.png) |
| 造形・色替え | サポート無効・壁 3 周・Gyroid 20%・Z層4色切替（交換 4 回・廃材約 `4 g`） | 従来のパーツ別 4 色（交換 415 回）から廃材と時間を大幅削減しつつ水密性を確保 | [slicer_pattern4_recipe.json](print/slicer_pattern4_recipe.json) |

## この版のデータ

- **CAD・生成スクリプト・パラメータ**: [bath_boat.sc](cad/bath_boat.sc) / [bath_boat.json](source/bath_boat.json) / [slice_a1_mini.py](source/slice_a1_mini.py) / [build_and_print_a1mini.py](source/build_and_print_a1mini.py)
- **CAE 解析スクリプト**: [verify_hydrostatics.py](source/verify_hydrostatics.py) / [run_float_sim.py](source/run_float_sim.py) / [run_cfd.py](source/run_cfd.py) / [run_fea.py](source/run_fea.py)
- **書き出し・スライス設定・実 G-code 入り 3MF**: [bath_boat.step](exports/bath_boat.step) / [bath_boat.stl](exports/bath_boat.stl) / [bath_boat_pip.3mf](exports/bath_boat_pip.3mf) / [bath_boat_a1mini_zband.gcode.3mf](print/bath_boat_a1mini_zband.gcode.3mf) / [result.json](print/result.json)
- **ビジュアル・解析証拠**: [iso.png](evidence/iso.png) / [rear_iso.png](evidence/rear_iso.png) / [section_y0.png](evidence/section_y0.png) / [hydrostatics_plot.png](evidence/hydrostatics_plot.png) / [float_sim_plot.png](evidence/float_sim_plot.png) / [fea_von_mises.png](evidence/fea_von_mises.png) / [slicer_a1m_layers.png](evidence/slicer_a1m_layers.png)
- **ファイル一覧と SHA-256**: [manifest.csv](manifest.csv)

## 確認結果と残った問題

- **幾何・PIP 検査（SolidCraft）**: 全 3 ボディ閉シェル（`shells: 1`）、干渉 `0 件`、クリアランス `0.424264 mm`。[eval.json](evidence/eval.json)
- **3D 浸水静水力学解析**: 浸水限界喫水 `Z=17.5 mm`（最大排水量約 `181.0 g`）。推奨 PLA 25% インフィルで質量 `87.18 g`、平衡喫水 `8.43 mm`、横メタセンタ高さ `GM_T = +47.92 mm`。なお PLA 100% 中実（`216.20 g`）は沈没するため中空インフィル必須。[hydrostatics.json](evidence/hydrostatics.json)
- **FieldCraft 自由表面 LBM 浮力・浸水解析**: 平衡水面 `Z=10.59 mm`、上向き浮力 `1.191 N`（後半平均 `1.257 N`）、バスタブ内・船尾ベイ内液相率 `0.0`（船内完全乾燥）。[float_sim_summary.json](evidence/float_sim_summary.json)
- **FieldCraft 静構造 FEA**: 屋根 `-20.0 N` 押下で最大変位 `0.00111 mm`、最大 von Mises 応力 `0.1245 MPa`。[fea_summary.json](evidence/fea_summary.json)
- **サポート材ファイル検査（preflight）**: `bath_boat_a1mini_zband.gcode.3mf` は `status: PASS_FILE_ONLY`（`slice_support_used: false`、`positive_support_extrusion_moves: 0`）。[support-preflight.json](evidence/support-preflight.json)
- **過去の造形トラブルの反映**:
  - [バス v06 のサポート除去 NG（NNI-TR-001）と v10 の窓枠破損](../../../quality/history-review-20261113/bus-cases.md) および [LYNX r05 / ミントの窓垂れ（NNI-TR-006/007）](../../../docs/過去の不具合と再発防止.md) を踏まえ、全オーバーハングを 45° 以下に抑えた完全サポートレス設計とした。
- **未確認・未実施**: 実機印刷の完了確認、実物の回転動作、実物の水密・浮遊試験、子どもの使用可否はいずれも未確認・未承認。
