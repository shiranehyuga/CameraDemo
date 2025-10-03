# CameraDemo / ViewCube Camera Library

Fusion 360 の ViewCube と同等のカメラ操作をアドインやスクリプトから呼び出せる Python ライブラリです。`ViewCubeCameraController` 1 クラスで以下を網羅します。

- ViewCube の全 26 個の面 / 稜線 / コーナーオリエンテーション
- ホームビュー復帰・フィット・ビュー復元などのユーティリティ
- 世界座標／画面座標／視線方向の 90° 回転や任意角回し
- カメラ状態のキャプチャと復元（透視・平行投影を自動的に判断）

最新版では `Matrix3D` API の差異を意識する必要がなく、Fusion のバージョンによらず同じ呼び出しで動作します。

---

## セットアップ

1. このリポジトリを `Fusion 360/Scripts` または `Fusion 360/Add-Ins` 配下にコピーします。
2. Fusion スクリプトランナーで `CameraDemo.py` を開くか、別スクリプト内から `lib.cameraUtils` をインポートします。
3. 既に Fusion セッションで旧バージョンを読み込んでいる場合は、`CameraDemo.py` が `sys.modules.pop(...)` を実行して強制的に再読み込みします。必要に応じて `lib/cameraUtils/__pycache__` を削除すると確実です。

> **注意**: デモやスクリプトを動かす前に、カメラを操作したいドキュメントをアクティブにしておいてください。`ViewCubeCameraController` は常に `Application.activeViewport` に対して処理します。

---

## クイックスタート

```python
from lib.cameraUtils import ViewCubeCameraController

def run(context):
	controller = ViewCubeCameraController()
	controller.go_home(smooth=True)
	controller.go_to("top_front_right")   # ISO ビュー
	controller.rotate_left_90()
	state = controller.capture_state()     # カメラ状態の保存
	controller.snap_to_nearest_face()      # 現在向きに最も近い面へ補正
	controller.fit_view()
	controller.restore_state(state)
```

### ロギングやスムージングの制御

```python
def log(msg: str) -> None:
	print(f"[demo] {msg}")

controller = ViewCubeCameraController(logger=log, default_smooth=False)
controller.go_to("front", smooth=True)   # 呼び出し毎に個別指定も可能
```

---

## 公開 API（主要メソッド）

| 分類 | メソッド | 説明 |
| --- | --- | --- |
| ビュー遷移 | `go_to(name, smooth=None)` | 指定したオリエンテーションへスナップ。名前は大文字小文字・スペース・ハイフンを無視して認識します。 |
|  | `list_orientations()` / `available_orientations()` | 利用可能な標準キー（`front`, `top_front_right` など）をタプルで返します。 |
|  | `nearest_face_orientation()` | 現在のカメラ向きに最も近い ViewCube 面キーを返します。 |
|  | `snap_to_nearest_face(smooth=None)` | 最寄りの面にスナップし、使用されたキーを返します。 |
|  | `go_home()` | ViewCube のホームビューへ。 |
|  | `fit_view()` | 現在のモデルを画面内にフィット。 |
| カメラ状態 | `capture_state()` | eye/target/up のほか透視・平行情報を含む状態オブジェクトを取得。 |
|  | `restore_state(state, smooth=None)` | `capture_state` で得た状態を復元。Fusion のカメラ種別差も吸収します。 |
| 回転（世界軸） | `rotate_left_90()` / `rotate_right_90()` | 世界座標 Z ±90°。 |
|  | `rotate_up_90()` / `rotate_down_90()` | 世界座標 X ±90°。 |
| 任意回転 | `rotate_about_world_axis(axis, degrees)` | `axis` には `"x"`, `"-y"` などを指定。 |
|  | `rotate_about_screen_vertical(degrees)` | 画面の上下方向を中心に回転。 |
|  | `rotate_about_screen_horizontal(degrees)` | 画面の左右方向を中心に回転。 |
|  | `rotate_about_view_axis(degrees)` / `roll_clockwise_90()` / `roll_counter_clockwise_90()` | 視線方向のロール。 |

すべての回転は内部的に軸回転計算へ置き換え済みで、Fusion の `Matrix3D` の有無や仕様変更に左右されません。

### オリエンテーションキー一覧

キーは大小文字／スペース／ハイフンを柔軟に解釈します。例: `"Top Front"`, `"top-front"`, `"TOP_FRONT"` はすべて `top_front` として扱われます。

#### Faces（6 種類）

| Key | 説明 | 例: 入力できる表記 |
| --- | --- | --- |
| `front` | 前面 | `"Front"`, `"front"` |
| `back` | 背面 | `"Back"`, `"back"` |
| `right` | 右面 | `"Right"`, `"right"` |
| `left` | 左面 | `"Left"`, `"left"` |
| `top` | 上面 | `"Top"`, `"top"` |
| `bottom` | 下面 | `"Bottom"`, `"bottom"` |

#### Edges（12 種類）

| Key | 説明 | 例: 入力できる表記 |
| --- | --- | --- |
| `front_right` | 前面-右面 | `"Front Right"`, `"front-right"` |
| `front_left` | 前面-左面 | `"Front Left"`, `"front left"` |
| `back_right` | 背面-右面 | `"Back Right"`, `"back-right"` |
| `back_left` | 背面-左面 | `"Back Left"`, `"back left"` |
| `top_front` | 上面-前面 | `"Top Front"`, `"top-front"` |
| `top_back` | 上面-背面 | `"Top Back"`, `"top back"` |
| `top_right` | 上面-右面 | `"Top Right"`, `"top-right"` |
| `top_left` | 上面-左面 | `"Top Left"`, `"top left"` |
| `bottom_front` | 下面-前面 | `"Bottom Front"`, `"bottom-front"` |
| `bottom_back` | 下面-背面 | `"Bottom Back"`, `"bottom back"` |
| `bottom_right` | 下面-右面 | `"Bottom Right"`, `"bottom-right"` |
| `bottom_left` | 下面-左面 | `"Bottom Left"`, `"bottom left"` |

#### Corners（8 種類）

| Key | 説明 | 例: 入力できる表記 |
| --- | --- | --- |
| `top_front_right` | 上-前-右（ISO） | `"Top Front Right"`, `"top-front-right"` |
| `top_front_left` | 上-前-左 | `"Top Front Left"`, `"top front left"` |
| `top_back_right` | 上-背-右 | `"Top Back Right"`, `"top-back-right"` |
| `top_back_left` | 上-背-左 | `"Top Back Left"`, `"top back left"` |
| `bottom_front_right` | 下-前-右 | `"Bottom Front Right"`, `"bottom-front-right"` |
| `bottom_front_left` | 下-前-左 | `"Bottom Front Left"`, `"bottom front left"` |
| `bottom_back_right` | 下-背-右 | `"Bottom Back Right"`, `"bottom-back-right"` |
| `bottom_back_left` | 下-背-左 | `"Bottom Back Left"`, `"bottom back left"` |

---

## 付属デモ `CameraDemo.py`

1. Fusion 360 のスクリプト＆アドイン ダイアログで `CameraDemo.py` を実行。
2. コンソールに表示される番号リストから実行したい操作を入力。
3. 操作が成功すると、結果がメッセージボックスとロガー（`print`) に通知されます。

このデモは実プロジェクトでの呼び出し例としても利用できます。必要に応じて `demo_commands` リストを編集し、よく使う操作だけを残すことも可能です。

---

## トラブルシューティング

| 症状 | 対策 |
| --- | --- |
| `ImportError` で `ViewCubeCameraController` が見つからない | `CameraDemo.py` を使う場合は自動でパス調整されます。単独スクリプトでは `sys.path.append(<repo root>)` を忘れずに。加えて `lib/cameraUtils/__pycache__` を削除し、再実行時に最新コードを読み込ませてください。 |
| 回転操作で `TypeError` が発生する | 現在の実装は Matrix3D を使わず軸回転で処理するため、最新のコードに更新されているか確認してください。 |
| カメラが正しく復元されない | `capture_state()` は `isPerspective` が無い環境でも `camera.cameraType` を参照します。古い Fusion で問題が出る場合は、キャプチャ直後に `print(state.is_perspective)` 等で状態を確認してください。 |

---

## 開発メモ / 貢献

- 主要ファイルは `lib/cameraUtils/camera_utility.py`, `camera_rotations.py`, `__init__.py` です。
- テスト用途に `tests/test_matrix_rotation.py`（簡易スタブ）が付属しています。`py tests/test_matrix_rotation.py` で 90° 回転コードの回帰確認ができます。
- 構文チェックは `py -m compileall CameraDemo.py lib/cameraUtils` で実行できます。
- 旧 `CameraRotations` と `Quaternion` は互換レイヤーとして残していますが、新規コードでは `ViewCubeCameraController` を直接使用してください。

改善提案や不具合報告は大歓迎です。気づいた点があれば issue や PR で教えてください！
