"""Deprecated: Quaternion math is no longer required for the rebuilt camera library."""

from __future__ import annotations

import warnings

__all__ = ["Quaternion"]


class Quaternion:  # pragma: no cover - compatibility shim
    def __init__(self, *_, **__) -> None:
        warnings.warn(
            "The Quaternion helper is deprecated. The new ViewCubeCameraController "
            "does not require explicit quaternion usage.",
            DeprecationWarning,
            stacklevel=2,
        )
        raise NotImplementedError(
            "Quaternion operations are no longer provided. Use the high-level "
            "ViewCubeCameraController instead."
        )