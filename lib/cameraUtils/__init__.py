"""Fusion 360 camera utilities package."""

try:
    from .camera_utility import (
        CameraState,
        OrientationSpec,
        ViewCubeCameraController,
        ViewCubeCameraError,
    )
except Exception as exc:  # pragma: no cover - defensive import hook for Fusion runtime
    raise ImportError(
        "camera_utility モジュールの初期化に失敗しました。"
        "詳細は例外チェーンを参照してください。"
    ) from exc
from .camera_rotations import CameraRotations

__all__ = [
    "ViewCubeCameraController",
    "CameraState",
    "ViewCubeCameraError",
    "OrientationSpec",
    "CameraRotations",
]