# バンガード r00

- 作成日時・記録者: 2026-11-25 設計・解析・A1 mini 送信（2026-11-28 ネコネコインダストリー造船部門へ統合）
- 元リビジョンと相対パス: 前作 [パドル r00](../../nni-s01-paddle/r00/README.md) の進化型（`bath-toy-boat-mk2` を `NNI-S02` 初版 `r00` として取り込み）
- 状態（採用・不採用・保留）: 採用（造船部門の現行主力試作。実物検証待ち）
- 関連する要求・不具合・DR記録: [造船部門ドキュメント](../../../docs/shipbuilding-division.md) / [過去の不具合と再発防止](../../../docs/過去の不具合と再発防止.md)

## 何が起きたか

前作 [パドル r00](../../nni-s01-paddle/r00/README.md) の水密・サポートレス PIP 構造をベースに、「見た目をさらにカッコよく進化させた新型」「船底に SF 機体風の開発コードネーム刻印」「ボタン上の尖り除去による安全性向上」「造船工学に準じた GZ 復原力曲線・曳航水槽・風洞・流体/構造の 3D シミュレーション」「スライサー実 G-code による PIP 非溶着の微視的監査」を求める要望を受け、全面刷新した。

## なぜ、何を変えたか

| 部位・項目 | 前作（NNI-S01 パドル r00） | この版（NNI-S02 バンガード r00） | 変更理由 | 比較画像・根拠 |
| --- | --- | --- | --- | --- |
| 船体シルエット | 小判型・垂直壁（`148.0 × 82.0 mm`） | 多段ロフト V字バウ＆フレア船体＋サイドバンパー（`163.5 × 87.6 mm`） | レスキュー艇らしい精悍な外観と造波抵抗の低減 | [mk2_iso.png](evidence/mk2_iso.png) |
| 操舵室・船尾 | 円柱キャビン＋4枚パドル | 後傾ステルスブリッジ＋45°バイザー屋根＋6本スポークレーダー＋6枚羽根ハイドロタービン | 回転ギミックと外観の進化を 45° 以下のサポートレス条件内で両立 | [mk2_rear_iso.png](evidence/mk2_rear_iso.png) |
| 安全性・刻印 | 刻印なし | 突起（尖り）を除去し、船底に `HRX-02 AQUA-VANGUARD` を凹刻印 | 子ども玩具としての接触安全性向上と SF 機体コードネーム要求への対応 | [mk2_bottom_codename.png](evidence/mk2_bottom_codename.png) |
| 水密・浸水余裕 | 浸水限界喫水 `Z=17.5 mm` | 浸水限界喫水 `Z=18.5 mm`（`+1.0 mm` 拡大）、ノズル中心 `jet_z=21.5 mm` で天板肉厚 `1.0 mm` 確保 | 非多様体 0 件と浸水余裕の拡大 | [mk2_section_y0.png](evidence/mk2_section_y0.png) |
| 造形・AMS 配色 | Z層 4 色（4 回交換） | パターン B（濃緑ハル＋赤バンパー帯＋白ブリッジ、Z層 3 色・5 回交換・廃材約 `5 g`） | 手持ちフィラメント色制約と時短・廃材最小化の両立 | [mk2_ams_3color_compare.png](evidence/mk2_ams_3color_compare.png) |

## この版のデータ

- **CAD・生成スクリプト・パラメータ**: [bath_boat_mk2.sc](cad/bath_boat_mk2.sc) / [bath_boat_mk2.json](source/bath_boat_mk2.json) / [build_mk2_b_a1mini.py](source/build_mk2_b_a1mini.py) / [slice_mk2_a1_mini.py](source/slice_mk2_a1_mini.py) / [audit_pip_gcode.py](source/audit_pip_gcode.py)
- **CAE 解析スクリプト**: [verify_hydrostatics.py](source/verify_hydrostatics.py) / [run_float_sim.py](source/run_float_sim.py) / [run_marine_suite.py](source/run_marine_suite.py) / [run_fea.py](source/run_fea.py)
- **書き出し・スライス設定・実 G-code 入り 3MF**: [bath_boat_mk2.step](exports/bath_boat_mk2.step) / [bath_boat_mk2.stl](exports/bath_boat_mk2.stl) / [bath_boat_mk2_ams3color_B.3mf](exports/bath_boat_mk2_ams3color_B.3mf) / [bath_boat_mk2_ams3color_A.3mf](exports/bath_boat_mk2_ams3color_A.3mf) / [hrx02_mk2_patternB_a1mini.gcode.3mf](print/hrx02_mk2_patternB_a1mini.gcode.3mf)
- **ビジュアル・解析証拠**: [mk2_iso.png](evidence/mk2_iso.png) / [mk2_rear_iso.png](evidence/mk2_rear_iso.png) / [mk2_section_y0.png](evidence/mk2_section_y0.png) / [mk2_bottom_codename.png](evidence/mk2_bottom_codename.png) / [mk2_ams_3color_compare.png](evidence/mk2_ams_3color_compare.png) / [mk2_pip_gcode_audit.png](evidence/mk2_pip_gcode_audit.png) / [mk2_slicer_layers.png](evidence/mk2_slicer_layers.png) / [hydrostatics_plot.png](evidence/hydrostatics_plot.png) / [float_sim_plot.png](evidence/float_sim_plot.png) / [fea_von_mises.png](evidence/fea_von_mises.png)
- **ファイル一覧と SHA-256**: [manifest.csv](manifest.csv)

## 確認結果と残った問題

- **幾何・PIP 検査（SolidCraft）**: 全 3 ボディ閉シェル（`Hull`・`Radar_Spinner`・`Hydro_Turbine`）、干渉 `0 件`、クリアランス `0.424264 mm`、非多様体 `0 件`。[eval.json](evidence/eval.json)
- **3D 浸水静水力学・GZ 復原力解析**: 浸水限界喫水 `Z=18.5 mm`（最大排水量 `168.1 g`）。PLA 25% インフィルで平衡喫水 `11.04 mm`、横メタセンタ高さ `GM_T = +30.12 mm`、最大傾斜角 `65°` まで正の復原てこを確認。[hydrostatics.json](evidence/hydrostatics.json)
- **FieldCraft 自由表面 LBM・造船 CFD スイート・静構造 FEA**: 自由表面 LBM（132,704 セル）で船内液相率 `0.0`（完全乾燥）、静構造 FEA（163,569 tet4 要素・屋根 `20 N` 荷重）で最大変位 `0.00126 mm`・最大 von Mises 応力 `0.2075 MPa`。[float_sim_summary.json](evidence/float_sim_summary.json) / [marine_cfd_suite_summary.json](evidence/marine_cfd_suite_summary.json) / [fea_summary.json](evidence/fea_summary.json)
- **微視的 PIP G-code 監査＆サポート preflight**: 軸受 6 断面を実吐出幅 `0.42 mm` で監査し溶着なしを確認（[mk2_pip_gcode_audit.png](evidence/mk2_pip_gcode_audit.png)）。`hrx02_mk2_patternB_a1mini.gcode.3mf` は `quality/support-removal-preflight.py` で `status: PASS_FILE_ONLY`（`slice_support_used: false`、`positive_support_extrusion_moves: 0`）。[support-preflight.json](evidence/support-preflight.json)
- **実機印刷の記録**: 2026-11-25、Bambu Lab A1 mini（`192.168.11.13`）へ `hrx02_mk2_patternB_a1mini.gcode.3mf`（0.20mm Standard・水密壁 3 周・Gyroid 20%・Textured PEI 65℃・サポートなし・推定約 4 時間 04 分）を送信し、`PREPARE`（予熱・印刷準備開始）まで確認済み。
- **過去の造形トラブルの反映**:
  - [バス v06 のサポート除去 NG（NNI-TR-001）](../../../quality/history-review-20261113/bus-cases.md) および [LYNX r05 / ミントの窓垂れ（NNI-TR-006/007）](../../../docs/過去の不具合と再発防止.md) を踏まえ、チャイン＆フレア張り出しを最大 `26.6° ≤ 45°` に抑え、サポート経路ゼロで設計した。
- **未確認・未実施**: A1 mini 印刷完了後の実物写真・外観品質・PIP 2 機構の実物回転確認・お風呂での実物浮遊/水密確認・子どもの使用可否は未確認・未承認。
