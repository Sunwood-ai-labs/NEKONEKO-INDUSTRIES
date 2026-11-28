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

## 実物写真（お風呂での浮遊確認）

2026-11-28 に利用者から実機造形品のお風呂浮遊写真を受領。赤船体・白船首リム・濃緑屋根＆舵輪・白/緑/白煙突・後方 4 枚羽根パドル水車の造形完了と、船内に浸水せず安定して浮いている状態を確認した。

![パドル r00 実機造形品のお風呂浮遊写真](evidence/real_bath_floating_01.jpg)

## CAD レンダリング＆6断面レビュー

※以下は SolidCraft による CAD レンダリングおよび断面監査画像であり、実機造形写真ではありません。

| 前方アイソメ | 後方アイソメ（高床パドル水車） |
| --- | --- |
| ![前方アイソメ](evidence/iso.png) | ![後方アイソメ](evidence/rear_iso.png) |

| 上面図 | 側面図 | 正面図 |
| --- | --- | --- |
| ![上面図](evidence/top.png) | ![側面図](evidence/front.png) | ![正面図](evidence/right.png) |

| Y=0 中央縦断面（立体） | Y=0 中央縦断面（直交） |
| --- | --- |
| ![Y=0 中央縦断面（立体）](evidence/section_y0.png) | ![Y=0 中央縦断面（直交）](evidence/section_y0_front.png) |

| X=12 舵輪スピナー断面 | X=-18 煙突・救命浮き輪断面 | X=-48 パドル水車断面 | Z=16 ジェット流路水平断面 |
| --- | --- | --- | --- |
| ![X=12 舵輪スピナー断面](evidence/section_x12_spinner.png) | ![X=-18 煙突断面](evidence/section_x_neg18_chimney.png) | ![X=-48 パドル水車断面](evidence/section_x_neg48_wheel.png) | ![Z=16 ジェット流路水平断面](evidence/section_z16_jet.png) |

## CAE シミュレーション結果（静水力学・FieldCraft 自由表面 LBM / CFD / FEA）

| 3D 浸水フラッドフィル静水力学 | FieldCraft 自由表面 LBM 浮力・浸水解析 |
| --- | --- |
| ![3D浸水静水力学グラフ](evidence/hydrostatics_plot.png) | ![自由表面LBM浮力・浸水解析](evidence/float_sim_plot.png) |

| FieldCraft 3D 水流 CFD 流線 | 水流 CFD 断面スライス | LBM CFD 2流速比較サマリー |
| --- | --- | --- |
| ![3D水流CFD流線](evidence/cfd_3d_streamlines.png) | ![水流CFD断面スライス](evidence/cfd_flow_slice.png) | ![LBM CFDサマリー](evidence/cfd_summary_plot.png) |

| FieldCraft 静構造 FEA（von Mises 応力） | FieldCraft 静構造 FEA（変位分布） |
| --- | --- |
| ![FEA von Mises 応力](evidence/fea_von_mises.png) | ![FEA 変位分布](evidence/fea_displacement.png) |

## 設計進化の履歴（v1 → v2 → v3 → v4）

| v1 初期案 | v2 モノコック案 | v3 PIP 初期案 |
| --- | --- | --- |
| ![v1初期案](evidence/v1_initial_iso.jpg) | ![v2モノコック案](evidence/v2_monocoque_iso.jpg) | ![v3 PIP初期案](evidence/v3_pip_initial_iso.jpg) |

## Bambu Lab A1 mini スライサー＆4色最適化

| A1 mini 3D ツールパス＆プロファイル比較 | 実 G-code 4層断面＆PIP 隙間拡大 |
| --- | --- |
| ![A1 mini ツールパス比較](evidence/slicer_a1m_overview.png) | ![実G-code 4層断面](evidence/slicer_a1m_layers.png) |

| 色分け 3 モード比較 | 1色・2色・3色パターン比較 | 4色フルカラー配色最適化（交換 415 回→4 回） | Z層 4 色プリント・レシピ |
| --- | --- | --- | --- |
| ![色分けモード比較](evidence/slicer_a1m_colors.png) | ![1〜3色パターン比較](evidence/slicer_a1m_123colors.png) | ![4色最適化比較](evidence/slicer_a1m_4color_opt.png) | ![Z層4色レシピ](evidence/slicer_a1m_pattern4_guide.png) |

## この版のデータ

- **CAD・生成スクリプト・パラメータ**: [bath_boat.sc](cad/bath_boat.sc) / [bath_boat.json](source/bath_boat.json) / [slice_a1_mini.py](source/slice_a1_mini.py) / [build_and_print_a1mini.py](source/build_and_print_a1mini.py)
- **CAE 解析スクリプト**: [verify_hydrostatics.py](source/verify_hydrostatics.py) / [run_float_sim.py](source/run_float_sim.py) / [run_cfd.py](source/run_cfd.py) / [run_fea.py](source/run_fea.py)
- **書き出し・スライス設定・実 G-code 入り 3MF**: [bath_boat.step](exports/bath_boat.step) / [bath_boat.stl](exports/bath_boat.stl) / [bath_boat_pip.3mf](exports/bath_boat_pip.3mf) / [bath_boat_a1mini_zband.gcode.3mf](print/bath_boat_a1mini_zband.gcode.3mf) / [result.json](print/result.json)
- **実物写真**: [real_bath_floating_01.jpg](evidence/real_bath_floating_01.jpg)
- **MakerWorld 公開パック**: [makerworld/README.md](makerworld/README.md)（実物写真・3MF・英語＋日本語説明文・タグ一式）
- **ファイル一覧と SHA-256**: [manifest.csv](manifest.csv)

## 確認結果と残った問題

- **幾何・PIP 検査（SolidCraft）**: 全 3 ボディ閉シェル（`shells: 1`）、干渉 `0 件`、クリアランス `0.424264 mm`。[eval.json](evidence/eval.json)
- **3D 浸水静水力学解析**: 浸水限界喫水 `Z=17.5 mm`（最大排水量約 `181.0 g`）。推奨 PLA 25% インフィルで質量 `87.18 g`、平衡喫水 `8.43 mm`、横メタセンタ高さ `GM_T = +47.92 mm`。なお PLA 100% 中実（`216.20 g`）は沈没するため中空インフィル必須。[hydrostatics.json](evidence/hydrostatics.json)
- **FieldCraft 自由表面 LBM 浮力・浸水解析**: 平衡水面 `Z=10.59 mm`、上向き浮力 `1.191 N`（後半平均 `1.257 N`）、バスタブ内・船尾ベイ内液相率 `0.0`（船内完全乾燥）。[float_sim_summary.json](evidence/float_sim_summary.json)
- **FieldCraft 静構造 FEA**: 屋根 `-20.0 N` 押下で最大変位 `0.00111 mm`、最大 von Mises 応力 `0.1245 MPa`。[fea_summary.json](evidence/fea_summary.json)
- **サポート材ファイル検査（preflight）**: `bath_boat_a1mini_zband.gcode.3mf` は `status: PASS_FILE_ONLY`（`slice_support_used: false`、`positive_support_extrusion_moves: 0`）。[support-preflight.json](evidence/support-preflight.json)
- **過去の造形トラブルの反映**:
  - [バス v06 のサポート除去 NG（NNI-TR-001）と v10 の窓枠破損](../../../quality/history-review-20261113/bus-cases.md) および [LYNX r05 / ミントの窓垂れ（NNI-TR-006/007）](../../../docs/過去の不具合と再発防止.md) を踏まえ、全オーバーハングを 45° 以下に抑えた完全サポートレス設計とした。
- **実機印刷・実物浮遊確認**: 2026-11-28 に実機造形品のお風呂浮遊写真（[real_bath_floating_01.jpg](evidence/real_bath_floating_01.jpg)）を受領し、外観造形と船内乾燥での浮遊を確認。
- **未確認・未実施**: PIP 2 機構の長期回転動作・落下/破壊耐久性・子どもの使用可否は未確認・未承認。
