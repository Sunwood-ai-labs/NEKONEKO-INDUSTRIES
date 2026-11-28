# MakerWorld 公開パック：バンガード（NNI-S02 VANGUARD / HRX-02 AQUA-VANGUARD）

MakerWorld（Bambu Lab）へ公開するためのアップロード素材・メタデータ・説明文（コピペ用）一式です。  
**実物写真（1〜3 枚）が届き次第、そのまま下書き作成→公開へ進めます。**

---

## 1. 公開前チェックリスト

- [ ] **実物写真（必須）**：A1 mini で印刷完了した実物写真を 1〜3 枚撮影（カバー画像＋プリントプロファイル証明写真に設定。CG レンダのみでの公開は不可）
- [ ] **実物動作確認**：前方 6 本スポークレーダー＆後方 6 枚羽根タービンの回転、およびお風呂での浮遊・浸水なしを確認（未確認の場合は説明文から「実物確認済み」と誤解される表現を避ける）
- [ ] **ライセンス選択**：他サイト（Printables / SolidCraft Workshop）にも出す場合は **非 Exclusive（通常公開）** を選択（リポジトリ基準は MIT / CC BY 4.0）

---

## 2. アップロードするファイル一覧

| MakerWorld の登録欄 | 使用ファイル（リポジトリ内パス） | 備考 |
| --- | --- | --- |
| **Print Profile（`.3mf`）** | [hrx02_mk2_patternB_a1mini.gcode.3mf](../print/hrx02_mk2_patternB_a1mini.gcode.3mf) | A1 mini・0.20mm・水密壁3周・Gyroid 20%・サポートなし・Z層3色（5回交換・廃材約 5g・約 4h04m） |
| **Raw Model Files（任意・推奨）** | [bath_boat_mk2.step](../exports/bath_boat_mk2.step) / [bath_boat_mk2.stl](../exports/bath_boat_mk2.stl) / [bath_boat_mk2_ams3color_B.3mf](../exports/bath_boat_mk2_ams3color_B.3mf) / [bath_boat_mk2_ams3color_A.3mf](../exports/bath_boat_mk2_ams3color_A.3mf) | 他社スライサー利用者・リミックス向け |

### ギャラリー＆説明欄に載せる推奨画像順

1. **【待機中】実物写真 1〜3 枚**（全体斜め・後方タービン・船底刻印 or 水に浮かべたカット）※カバー＆プロファイル証明に必須
2. [mk2_iso_safe.png](../evidence/mk2_iso_safe.png) — 安全改修版 CAD アイソメ
3. [mk2_rear_iso.png](../evidence/mk2_rear_iso.png) — 6枚羽根ハイドロタービン＆後方デッキ
4. [mk2_bottom_codename.png](../evidence/mk2_bottom_codename.png) — 船底刻印 `HRX-02 AQUA-VANGUARD`
5. [mk2_section_y0.png](../evidence/mk2_section_y0.png) — 内部断面（水密スタンドパイプ＆高床タービンベイ）
6. [mk2_vtk_fluid_preview.png](../evidence/mk2_vtk_fluid_preview.png) — FieldCraft 3D 流体・浮力シミュレーション
7. [mk2_towing_wind_preview.png](../evidence/mk2_towing_wind_preview.png) — 曳航水槽＆風洞 CFD
8. [mk2_gz_stability_preview.png](../evidence/mk2_gz_stability_preview.png) — GZ 復原力曲線（65°まで正の復原てこ）
9. [mk2_pip_gcode_audit.png](../evidence/mk2_pip_gcode_audit.png) — 微視的 PIP G-code 監査（軸受 6 断面・溶着ゼロ）
10. [mk2_ams_3color_compare.png](../evidence/mk2_ams_3color_compare.png) — AMS 3色パターン A / B 配色比較

---

## 3. コピペ用メタデータ

- **Model Name**:
  `HRX-02 AQUA-VANGUARD — Watertight Print-in-Place Rescue Boat (Zero Supports, 2 Spinning Mechanisms)`
- **Print Profile Name**:
  `0.20mm Watertight PIP (3 Walls, Gyroid 20%, Zero Supports, 3-Color Z-Layer AMS)`
- **Category**:
  `Toys & Games` > `Vehicles`（または `Bath Toys`）
- **Tags**:
  `boat`, `bath toy`, `print in place`, `no supports`, `watertight`, `floating`, `rescue boat`, `tugboat`, `a1 mini`, `ams`, `turbine`, `cfd`, `nekoneko`
- **License**:
  `CC BY 4.0`（または Standard Digital File License — Printables / SolidCraft Workshop へも同時展開する場合は Exclusive にしない）

---

## 4. コピペ用 Model Description（英語メイン＋日本語併記）

```markdown
## HRX-02 AQUA-VANGUARD — Watertight Print-in-Place Bath Rescue Boat

**Prints in one piece with ZERO supports, ZERO assembly, and TWO Print-in-Place spinning mechanisms!**

Designed by **NEKONEKO INDUSTRIES (Shipbuilding Division)** using code-driven B-rep CAD (**SolidCraft**) and verified with 3D free-surface fluid / structural simulation (**FieldCraft 0.8.1**).

### Key Features
- **100% Zero Supports & Print-in-Place (PIP)**: All overhangs are kept at `<= 45°` (hull flare `26.6°`). Both the **6-spoke radar spinner** and the **6-blade stern hydro turbine** print in place with a uniform `0.424 mm` hourglass bearing clearance — no removable small parts.
- **Pour Water to Spin the Turbine**: Pour bath water into the funnel on the bridge and watch it jet through the internal elbow channel to spin the 6-blade stern turbine!
- **Engineered Watertight Hull**: A central standpipe (`Z = 18.0 mm`) and an elevated spillway turbine bay (`Z = 17.0 mm`) seal the spinning shafts against flooding up to `Z = 18.5 mm` draft.
- **Naval-Style CAE Verified**:
  - **3D Hydrostatics & GZ Stability**: Transverse metacentric height `GM_T = +30.12 mm`, positive righting arm up to **65° heel** (simulation).
  - **3D Free-Surface LBM Fluid Sim (132k cells)**: Verified `0.00%` interior hull flooding.
  - **Static Structural FEA (163k tet4 elements)**: Max displacement `0.00126 mm` under `20 N` cabin roof load.
  - **Microscopic G-code Audit**: Audited 6 critical bearing heights at `0.42 mm` extrusion width to confirm clean air-gap separation.
- **Low-Waste 3-Color Z-Layer AMS**: Uses only **5 filament swaps (~5 g waste)** on A1 mini for a crisp 3-color rescue livery (also prints great in a single color!).

### Important Print Settings (Please Read!)
- **DO NOT print at 100% infill!** Solid PLA (`1.24 g/cm³`) is heavier than water and will sink.
- **Recommended Settings (included in the `.3mf` profile)**:
  - Layer height: `0.20 mm` (for best PIP bearing clearance)
  - Wall loops: **`3` walls** (essential for watertightness)
  - Sparse infill: **`15%–20% Gyroid`**
  - Supports: **OFF (None)**
  - Bed: Textured PEI Plate `65°C`, PLA Basic
  - Dimensions: `163.5 × 87.6 × 60.0 mm` (fits Bambu Lab A1 mini `180 mm` bed)

### AMS Color Swap Layers (Pattern B, 0.20 mm / 300 layers)
- `Layers 1–107` (`0.0–21.4 mm`): **Dark Green** (V-flare hull & `HRX-02 AQUA-VANGUARD` bottom engraving)
- `Layers 108–134` (`21.6–26.8 mm`): **Red** (Side bumper stripe)
- `Layers 135–202` (`27.0–40.4 mm`): **White** (Stealth bridge & visor roof)
- `Layers 203–262` (`40.6–52.4 mm`): **Red** (6-spoke radar & funnel body)
- `Layers 263–300` (`52.6–60.0 mm`): **White** (Funnel crown)

### Safety Note
Intended for supervised bath play / hobby display. Check print quality and smooth any rough edges after printing before letting young children handle it.

---

### 日本語概要（NEKONEKO INDUSTRIES 造船部門）
サポートなし・組み立て不要の一発造形（Print-in-Place）で作れる、水密おふろレスキュー艇 **バンガード（NNI-S02 / 船底刻印 `HRX-02 AQUA-VANGUARD`）** です。
- 煙突から水を注ぐと内部流路を通って船尾の 6 枚羽根ハイドロタービンが回転します。
- **注意**：PLA 100% 中実で印刷すると水より重くなり沈みます。必ず **壁 3 周＋Gyroid 15〜20% インフィル・サポートなし** で印刷してください。
- 設計データ・CAE 解析・開発経緯：[NEKONEKO-INDUSTRIES (GitHub)](https://github.com/Sunwood-ai-labs/NEKONEKO-INDUSTRIES/blob/main/designs/nni-s02-vanguard/r00/README.md)
```
