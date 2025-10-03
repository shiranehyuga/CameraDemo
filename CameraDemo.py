import adsk.core
import adsk.fusion
import traceback
from typing import Callable, Dict, List


def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface

        # ライブラリのロードに必要なパスを追加
        import sys
        from os.path import abspath, dirname, join

        script_path = dirname(abspath(__file__))
        parent_path = abspath(join(script_path, ".."))
        for path in (script_path, parent_path):
            if path not in sys.path:
                sys.path.append(path)

        # 新しいカメラライブラリをインポート（Fusion の長時間セッションでも最新コードを読み込むために明示的に再ロード）
        for module_name in (
            "lib.cameraUtils",
            "lib.cameraUtils.camera_utility",
            "lib.cameraUtils.camera_rotations",
        ):
            sys.modules.pop(module_name, None)

        from lib.cameraUtils import ViewCubeCameraController, ViewCubeCameraError

        def log(message: str) -> None:
            # Fusion 360 のテキストコマンドウィンドウに出力
            print(f"[CameraDemo] {message}")

        controller = ViewCubeCameraController(logger=log, default_smooth=True)
        saved_state = {"initial": controller.capture_state()}

        demo_commands: List[Dict[str, Callable[[], None]]] = []

        def add_command(name: str, action: Callable[[], None]) -> None:
            demo_commands.append({"name": name, "action": action})

        def store_current_view() -> None:
            saved_state["initial"] = controller.capture_state()

        def restore_saved_view() -> None:
            controller.restore_state(saved_state["initial"])

        # 基本ユーティリティ
        add_command("[Utility] ホームビューへ移動", controller.go_home)
        add_command("[Utility] 現在のビューを保存", store_current_view)
        add_command("[Utility] 保存したビューに復帰", restore_saved_view)
        add_command("[Utility] 画面全体をフィット", controller.fit_view)
        add_command("[Utility] 最寄り面にスナップ", controller.snap_to_nearest_face)

        # ViewCube 面
        face_orientations = [
            ("前面 (Front)", "front"),
            ("背面 (Back)", "back"),
            ("右面 (Right)", "right"),
            ("左面 (Left)", "left"),
            ("上面 (Top)", "top"),
            ("下面 (Bottom)", "bottom"),
        ]

        for label, orientation in face_orientations:
            add_command(f"[Face] {label}", lambda o=orientation: controller.go_to(o))

        # ViewCube 稜線
        edge_orientations = [
            ("前-右 (Front-Right)", "front_right"),
            ("前-左 (Front-Left)", "front_left"),
            ("背-右 (Back-Right)", "back_right"),
            ("背-左 (Back-Left)", "back_left"),
            ("上-前 (Top-Front)", "top_front"),
            ("上-背 (Top-Back)", "top_back"),
            ("上-右 (Top-Right)", "top_right"),
            ("上-左 (Top-Left)", "top_left"),
            ("下-前 (Bottom-Front)", "bottom_front"),
            ("下-背 (Bottom-Back)", "bottom_back"),
            ("下-右 (Bottom-Right)", "bottom_right"),
            ("下-左 (Bottom-Left)", "bottom_left"),
        ]

        for label, orientation in edge_orientations:
            add_command(f"[Edge] {label}", lambda o=orientation: controller.go_to(o))

        # ViewCube コーナー
        corner_orientations = [
            ("上-前-右 (Top-Front-Right / ISO)", "top_front_right"),
            ("上-前-左 (Top-Front-Left)", "top_front_left"),
            ("上-背-右 (Top-Back-Right)", "top_back_right"),
            ("上-背-左 (Top-Back-Left)", "top_back_left"),
            ("下-前-右 (Bottom-Front-Right)", "bottom_front_right"),
            ("下-前-左 (Bottom-Front-Left)", "bottom_front_left"),
            ("下-背-右 (Bottom-Back-Right)", "bottom_back_right"),
            ("下-背-左 (Bottom-Back-Left)", "bottom_back_left"),
        ]

        for label, orientation in corner_orientations:
            add_command(f"[Corner] {label}", lambda o=orientation: controller.go_to(o))

        # 回転操作
        rotation_commands = [
            ("[Rotate] 左へ90° (世界Z+)", controller.rotate_left_90),
            ("[Rotate] 右へ90° (世界Z-)", controller.rotate_right_90),
            ("[Rotate] 上へ90° (世界X-)", controller.rotate_up_90),
            ("[Rotate] 下へ90° (世界X+)", controller.rotate_down_90),
            ("[Rotate] 画面垂直軸 +90°", lambda: controller.rotate_about_screen_vertical(90.0)),
            ("[Rotate] 画面垂直軸 -90°", lambda: controller.rotate_about_screen_vertical(-90.0)),
            ("[Rotate] 画面水平軸 +90°", lambda: controller.rotate_about_screen_horizontal(90.0)),
            ("[Rotate] 画面水平軸 -90°", lambda: controller.rotate_about_screen_horizontal(-90.0)),
            ("[Roll] 時計回り 90°", controller.roll_clockwise_90),
            ("[Roll] 反時計回り 90°", controller.roll_counter_clockwise_90),
        ]

        for label, action in rotation_commands:
            add_command(label, action)

        # 任意オリエンテーション指定
        def custom_orientation() -> None:
            available = ", ".join(controller.list_orientations())
            value, cancelled = ui.inputBox(
                "オリエンテーションキーを入力してください。\n利用可能: " + available,
                "任意ビュー",
                "front",
            )
            if not cancelled:
                controller.go_to(value)

        add_command("[Custom] 任意のビューキーを入力", custom_orientation)

        # ユーザーにコマンドを選択させる
        option_lines = [f"{idx + 1:02d}: {cmd['name']}" for idx, cmd in enumerate(demo_commands)]
        prompt = "実行する操作番号を入力してください。\n\n" + "\n".join(option_lines)

        selection, cancelled = ui.inputBox(prompt, "ViewCube Camera Demo", "1")
        if cancelled:
            return

        try:
            index = int(selection) - 1
        except ValueError:
            ui.messageBox("数値を入力してください。")
            return

        if index < 0 or index >= len(demo_commands):
            ui.messageBox("有効な番号を入力してください。")
            return

        command = demo_commands[index]
        try:
            command["action"]()
            ui.messageBox(f"「{command['name']}」を実行しました。")
        except ViewCubeCameraError as camera_error:
            ui.messageBox(f"カメラ操作エラー: {camera_error}")
        except Exception as action_error:
            ui.messageBox(
                "アクションの実行中にエラーが発生しました:\n{}".format(traceback.format_exc())
            )

    except Exception:
        if ui:
            ui.messageBox("Failed:\n{}".format(traceback.format_exc()))


def stop(context):
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        # ストップ時に特別なクリーンアップは不要
    except Exception:
        if ui:
            ui.messageBox("Failed:\n{}".format(traceback.format_exc()))