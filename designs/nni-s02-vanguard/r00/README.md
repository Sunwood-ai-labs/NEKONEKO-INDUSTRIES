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

## CAD レンダリング・船底刻印＆6断面レビュー

※以下は SolidCraft による CAD レンダリングおよび断面監査画像であり、実機造形写真ではありません。

| 前方アイソメ（初期形状） | 前方アイソメ（突起除去・安全改修版） | 後方アイソメ（6枚羽根ハイドロタービン） |
| --- | --- | --- |
| ![前方アイソメ](evidence/mk2_iso.png) | ![安全改修版前方アイソメ](evidence/mk2_iso_safe.png) | ![後方アイソメ](evidence/mk2_rear_iso.png) |

| 上面図 | 側面図 | 正面図 | 船底刻印（`HRX-02 AQUA-VANGUARD`） |
| --- | --- | --- | --- |
| ![上面図](evidence/mk2_top.png) | ![側面図](evidence/mk2_front.png) | ![正面図](evidence/mk2_right.png) | ![船底刻印](evidence/mk2_bottom_codename.png) |

| Y=0 中央縦断面（立体） | Y=0 中央縦断面（直交） |
| --- | --- |
| ![Y=0 中央縦断面（立体）](evidence/mk2_section_y0.png) | ![Y=0 中央縦断面（直交）](evidence/mk2_section_y0_front.png) |

| X=14 レーダーターレット断面 | X=-18 エアロファネル断面 | X=-50 ハイドロタービン断面 | Z=22 ジェット流路水平断面 |
| --- | --- | --- | --- |
| ![X=14 レーダー断面](evidence/mk2_section_x14_spinner.png) | ![X=-18 ファネル断面](evidence/mk2_section_x_neg18_chimney.png) | ![X=-50 タービン断面](evidence/mk2_section_x_neg50_turbine.png) | ![Z=22 ジェット流路断面](evidence/mk2_section_z22_jet.png) |

## 造船 CAE 3D シミュレーション結果（FieldCraft 0.8.1）

| 3D VTK 流体・浮力シミュレーション | 3D 復原力＆静構造 FEA プレビュー | 自由表面 LBM 3D シミュレーション |
| --- | --- | --- |
| ![3D VTK流体シミュレーション](evidence/mk2_vtk_fluid_preview.png) | ![3D復原力＆FEA](evidence/mk2_vtk_stability_fea_preview.png) | ![自由表面3Dシミュレーション](evidence/mk2_3d_sim_preview.png) |

- **3D シミュレーション動画（MP4・全 6 本収録）**: [3D VTK 流体](evidence/mk2_vtk_fluid_3d.mp4) / [3D 復原力＆FEA](evidence/mk2_vtk_stability_fea_3d.mp4) / [自由表面 3D 浮遊](evidence/mk2_float_3d_sim.mp4) / [曳航水槽＆風洞](evidence/mk2_towing_and_wind_3d.mp4) / [GZ 復原力](evidence/mk2_gz_stability_3d.mp4) / [ジェット噴流＆FEA](evidence/mk2_jet_and_fea_3d.mp4)

| 曳航水槽＆風洞テスト | GZ 復原力曲線（65°まで正の復原てこ） | ジェット噴流＆FEA |
| --- | --- | --- |
| ![曳航水槽＆風洞テスト](evidence/mk2_towing_wind_preview.png) | ![GZ復原力曲線](evidence/mk2_gz_stability_preview.png) | ![ジェット噴流＆FEA](evidence/mk2_jet_fea_preview.png) |

| 3D 浸水フラッドフィル静水力学 | 自由表面 LBM 浸水ゼロ検証 | FEA von Mises 応力 | FEA 変位分布 |
| --- | --- | --- | --- |
| ![3D浸水静水力学](evidence/hydrostatics_plot.png) | ![自由表面LBM](evidence/float_sim_plot.png) | ![FEA von Mises 応力](evidence/fea_von_mises.png) | ![FEA 変位分布](evidence/fea_displacement.png) |

## Bambu Lab A1 mini スライサー＆微視的 PIP G-code 監査

| 微視的 PIP G-code 監査（軸受 6 断面・実吐出幅 0.42 mm） | 実 G-code 4層断面レビュー |
| --- | --- |
| ![微視的PIP G-code監査](evidence/mk2_pip_gcode_audit.png) | ![実G-code 4層断面](evidence/mk2_slicer_layers.png) |

| AMS 3色パターン A / B 配色比較 | パターン A / B スライス・印刷時間比較 |
| --- | --- |
| ![AMS 3色比較](evidence/mk2_ams_3color_compare.png) | ![A/B印刷比較](evidence/mk2_ab_print_compare.png) |

## この版のデータ

- **CAD・生成スクリプト・パラメータ**: [bath_boat_mk2.sc](cad/bath_boat_mk2.sc) / [bath_boat_mk2.json](source/bath_boat_mk2.json) / [build_mk2_b_a1mini.py](source/build_mk2_b_a1mini.py) / [slice_mk2_a1_mini.py](source/slice_mk2_a1_mini.py) / [audit_pip_gcode.py](source/audit_pip_gcode.py)
- **CAE 解析スクリプト**: [verify_hydrostatics.py](source/verify_hydrostatics.py) / [run_float_sim.py](source/run_float_sim.py) / [run_marine_suite.py](source/run_marine_suite.py) / [run_fea.py](source/run_fea.py)
- **書き出し・スライス設定・実 G-code 入り 3MF**: [bath_boat_mk2.step](exports/bath_boat_mk2.step) / [bath_boat_mk2.stl](exports/bath_boat_mk2.stl) / [bath_boat_mk2_ams3color_B.3mf](exports/bath_boat_mk2_ams3color_B.3mf) / [bath_boat_mk2_ams3color_A.3mf](exports/bath_boat_mk2_ams3color_A.3mf) / [hrx02_mk2_patternB_a1mini.gcode.3mf](print/hrx02_mk2_patternB_a1mini.gcode.3mf)
- **MakerWorld 公開パック**: [makerworld/README.md](makerworld/README.md)（英語＋日本語説明文・タグ・アップロード対応表・実物写真待ち）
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
