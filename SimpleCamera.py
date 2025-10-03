"""
カメラ操作デモ - ビューポートへの直接アクセスバージョン
"""
import adsk.core
import adsk.fusion
import traceback
import os

def run(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
        
        ui.messageBox("カメラユーティリティデモ - 簡易バージョン")
        
        # アクティブなビューポートを取得
        viewport = app.activeViewport
        if not viewport:
            ui.messageBox("ビューポートが取得できません")
            return
            
        # 簡単なカメラ操作コマンドを提供
        commands = [
            {
                'name': 'ホームビュー',
                'description': 'カメラをホームビュー（正面図）に移動します',
                'action': lambda: viewport.goHome(True)
            },
            {
                'name': 'フィットビュー',
                'description': 'ビューをフィットさせます',
                'action': lambda: viewport.fit()
            },
            {
                'name': '前面ビュー',
                'description': '前面（フロント）ビューに移動します',
                'action': lambda: set_view_orientation(viewport, adsk.core.ViewOrientations.FrontViewOrientation)
            },
            {
                'name': '上面ビュー',
                'description': '上面（トップ）ビューに移動します',
                'action': lambda: set_view_orientation(viewport, adsk.core.ViewOrientations.TopViewOrientation)
            },
            {
                'name': '右側ビュー',
                'description': '右側ビューに移動します',
                'action': lambda: set_view_orientation(viewport, adsk.core.ViewOrientations.RightViewOrientation)
            }
        ]
        
        # コマンド一覧を作成
        command_list = []
        for i, cmd in enumerate(commands):
            command_list.append(f"{i+1}: {cmd['name']} - {cmd['description']}")
        
        # メッセージとして表示
        result = ui.messageBox(
            'テストしたいカメラ操作を選択してください:\n\n' + '\n'.join(command_list),
            'カメラ操作デモ',
            adsk.core.MessageBoxButtonTypes.YesNoButtonType,
            adsk.core.MessageBoxIconTypes.QuestionIconType
        )
        
        if result == adsk.core.DialogResults.DialogYes:
            # 入力ダイアログでコマンド番号を取得
            selection, cancelled = ui.inputBox(
                '実行するコマンドの番号を入力してください (1-' + str(len(commands)) + ')',
                '操作を選択',
                '1'
            )
            
            if not cancelled:
                try:
                    index = int(selection) - 1
                    if 0 <= index < len(commands):
                        # コマンドを実行
                        commands[index]['action']()
                        ui.messageBox(f"「{commands[index]['name']}」を実行しました")
                    else:
                        ui.messageBox(f"有効な番号を入力してください (1-{len(commands)})")
                except ValueError:
                    ui.messageBox("数値を入力してください")
                except Exception as e:
                    ui.messageBox(f"操作の実行中にエラーが発生しました: {str(e)}\n{traceback.format_exc()}")

    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))

def set_view_orientation(viewport, orientation):
    """ビューポートの向きを設定する"""
    # カメラを取得
    camera = viewport.camera
    
    # 滑らかな遷移を設定
    camera.isSmoothTransition = True
    
    # 向きを設定
    camera.viewOrientation = orientation
    
    # カメラをビューポートに適用
    viewport.camera = camera
    
    # ビューを更新
    viewport.refresh()

def stop(context):
    ui = None
    try:
        app = adsk.core.Application.get()
        ui = app.userInterface
    except:
        if ui:
            ui.messageBox('Failed:\n{}'.format(traceback.format_exc()))