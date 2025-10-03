"""
非推奨の薄いラッパーは、後方互換性のために保持されています。

新しい :class:`ViewCubeCameraController` は :mod:`camera_utility` にあり、すべての
回転機能を実装しています。このモジュールは、古いインポートがランタイムで壊れることなく
動作し続けるように、その実装を単にエイリアスします。
"""

from __future__ import annotations

import warnings
from typing import Any

from .camera_utility import ViewCubeCameraController

__all__ = ["CameraRotations"]


class CameraRotations(ViewCubeCameraController):
    def __init__(self, *args: Any, **kwargs: Any) -> None:  # pragma: no cover - 薄いラッパー
        warnings.warn(
            "CameraRotations is deprecated. Use ViewCubeCameraController instead.",
            DeprecationWarning,
            stacklevel=2,
        )
        super().__init__(*args, **kwargs)