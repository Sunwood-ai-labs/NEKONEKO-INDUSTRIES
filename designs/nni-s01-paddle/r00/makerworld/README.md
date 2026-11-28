# MakerWorld 公開パック：パドル（NNI-S01 PADDLE / おふろタグボート v4）

MakerWorld（Bambu Lab）へ公開するためのアップロード素材・メタデータ・説明文（コピペ用）一式です。  
**お風呂で実際に浮いている実物写真（`real_bath_floating_01.jpg`）が揃っているため、そのまま MakerWorld の下書き作成・公開に進めます！**

---

## 1. アップロードするファイル一覧

| MakerWorld の登録欄 | 使用ファイル（リポジトリ内パス） | 備考 |
| --- | --- | --- |
| **Cover / Print Profile Proof Photo（必須）** | [real_bath_floating_01.jpg](../evidence/real_bath_floating_01.jpg) | A1 mini 実機造形品のお風呂浮遊写真（船内浸水なし） |
| **Print Profile（`.3mf`）** | [bath_boat_a1mini_zband.gcode.3mf](../print/bath_boat_a1mini_zband.gcode.3mf) | A1 mini・0.20mm・水密壁3周・Gyroid 20%・サポートなし・Z層色替え（廃材極少） |
| **Raw Model Files（推奨）** | [bath_boat.step](../exports/bath_boat.step) / [bath_boat.stl](../exports/bath_boat.stl) / [bath_boat_pip.3mf](../exports/bath_boat_pip.3mf) | 他社スライサー・リミックス向け |

### ギャラリー＆説明欄に載せる推奨画像順

1. [real_bath_floating_01.jpg](../evidence/real_bath_floating_01.jpg) — **実物写真（お風呂浮遊）** ※カバー＆プロファイル証明
2. [iso.png](../evidence/iso.png) — CAD 前方アイソメ
3. [rear_iso.png](../evidence/rear_iso.png) — CAD 後方アイソメ（高床 4 枚羽根パドル水車）
4. [section_y0.png](../evidence/section_y0.png) — 内部断面（水密スタンドパイプ＆高床スピルウェイ）
5. [hydrostatics_plot.png](../evidence/hydrostatics_plot.png) — 3D 浸水フラッドフィル静水力学解析
6. [float_sim_plot.png](../evidence/float_sim_plot.png) — FieldCraft 自由表面 LBM 浮力・浸水ゼロ検証
7. [cfd_3d_streamlines.png](../evidence/cfd_3d_streamlines.png) — 3D 水流 CFD 流線
8. [fea_von_mises.png](../evidence/fea_von_mises.png) — 静構造 FEA 応力分布
9. [slicer_a1m_layers.png](../evidence/slicer_a1m_layers.png) — 実 G-code 4 層断面＆PIP 隙間確認
10. [slicer_a1m_4color_opt.png](../evidence/slicer_a1m_4color_opt.png) — Z 層色替え最適化（交換 415 回→4 回）

---

## 2. コピペ用メタデータ

- **Model Name**:
  `PADDLE (NNI-S01) — Watertight Print-in-Place Bath Tugboat (Zero Supports, Spinning Paddle Wheel & Helm)`
- **Print Profile Name**:
  `0.20mm Watertight PIP (3 Walls, Gyroid 20%, Zero Supports, Low-Waste Z-Layer Multicolor)`
- **Category**:
  `Toys & Games` > `Vehicles`（または `Bath Toys`）
- **Tags**:
  `boat`, `tugboat`, `bath toy`, `print in place`, `no supports`, `watertight`, `floating`, `paddle wheel`, `a1 mini`, `ams`, `cfd`, `nekoneko`
- **License**:
  `CC BY 4.0`（または Standard Digital File License — Printables / SolidCraft Workshop へ同時展開する場合は Exclusive にしない）

---

## 3. コピペ用 Model Description（英語メイン＋日本語併記）

```markdown
## PADDLE (NNI-S01) — Watertight Print-in-Place Bath Tugboat

**Prints in one piece with ZERO supports, ZERO assembly, and TWO Print-in-Place spinning mechanisms — actually floats dry in the bathtub!**

Designed by **NEKONEKO INDUSTRIES (Shipbuilding Division)** with code-driven B-rep CAD (**SolidCraft**) and verified with 3D free-surface fluid / structural simulation (**FieldCraft 0.8.1**).

### Key Features
- **100% Zero Supports & Print-in-Place (PIP)**: Every overhang is `<= 45°`. Both the **4-spoke roof helm spinner** and the **4-blade stern paddle wheel** print in place with a `0.424 mm` hourglass bearing clearance — no removable small parts.
- **Pour Water to Spin the Paddle Wheel**: Pour bath water into the funnel on the deck and watch it flow through the internal elbow nozzle to spin the rear paddle wheel!
- **Engineered Watertight Hull**: A central standpipe (`Z = 17.0 mm`) and an elevated stern spillway (`Z = 16.5 mm`) keep water from entering through the spinning bearing gaps up to `Z = 17.5 mm` draft.
- **CAE Verified & Bath-Tested**:
  - **3D Hydrostatics**: Transverse metacentric height `GM_T = +47.92 mm` (very stable in water).
  - **3D Free-Surface LBM Fluid Sim**: Confirmed `0.00%` interior flooding.
  - **Static Structural FEA**: Max displacement `0.00111 mm` under `20 N` roof load.
- **Low-Waste Z-Layer Multicolor**: Uses height-based Z-layer color swaps (just a few grams of flush waste) instead of hundreds of AMS swaps — and also prints great in a single color!

### Important Print Settings (Please Read!)
- **DO NOT print at 100% infill!** Solid PLA (`1.24 g/cm³`) is denser than water and will sink.
- **Recommended Settings (included in the `.3mf` profile)**:
  - Layer height: `0.20 mm` (or `0.24 mm` draft)
  - Wall loops: **`3` walls** (essential for watertightness)
  - Sparse infill: **`15%–25% Gyroid`**
  - Supports: **OFF (None)**
  - Dimensions: `148.0 × 82.0 × 60.0 mm` (fits Bambu Lab A1 mini `180 mm` bed)

### Open-Source CAD, CAE & Documentation
- **Repository**: [Sunwood-ai-labs/NEKONEKO-INDUSTRIES](https://github.com/Sunwood-ai-labs/NEKONEKO-INDUSTRIES)
- **Full Design & CAE Verification Report (NNI-S01 PADDLE r00)**: [designs/nni-s01-paddle/r00/README.md](https://github.com/Sunwood-ai-labs/NEKONEKO-INDUSTRIES/blob/main/designs/nni-s01-paddle/r00/README.md)
- **Shipbuilding Division Workflow (SolidCraft × FieldCraft)**: [docs/shipbuilding-division.md](https://github.com/Sunwood-ai-labs/NEKONEKO-INDUSTRIES/blob/main/docs/shipbuilding-division.md)

### Safety Note
Intended for supervised bath play / hobby display. Check print quality and smooth any rough edges after printing before letting young children handle it.

---

### 日本語概要（NEKONEKO INDUSTRIES 造船部門）
サポートなし・組み立て不要の一発造形（Print-in-Place）で作れる、水密おふろタグボート **パドル（NNI-S01 PADDLE）** です。
- 煙突から水を注ぐと内部のエルボ流路を通って船尾の 4 枚羽根パドル水車が回ります。
- **注意**：PLA 100% 中実で印刷すると水より重くなり沈みます。必ず **壁 3 周＋Gyroid 15〜25% インフィル・サポートなし** で印刷してください。
- 設計データ・CAE 解析・開発経緯：[NEKONEKO-INDUSTRIES (GitHub)](https://github.com/Sunwood-ai-labs/NEKONEKO-INDUSTRIES/blob/main/designs/nni-s01-paddle/r00/README.md)
```
