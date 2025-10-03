"""
カメラ制御ユーティリティ
Autodesk Fusion 360 用のカメラ制御ユーティリティ

このモジュールは、Fusion 360 の ViewCube の機能を反映するように
カメラヘルパーライブラリを最初から再構築します。
高レベルのクラス ``ViewCubeCameraController`` を公開し、呼び出し元は
任意の面、エッジ、コーナーの向きにカメラをスナップし、標準の 90° の
オービット動作をトリガーし、ビューをロールし、ビュー状態をフィットまたは復元できます。
"""

from __future__ import annotations

import math
from itertools import permutations
from typing import Callable, Dict, Iterable, List, Optional, Tuple

import adsk.core

VectorTuple = Tuple[float, float, float]
_EPS = 1e-9


class ViewCubeCameraError(RuntimeError):
    """ビューまたはカメラを制御できない場合に発生します。"""


class OrientationSpec:
    """希望するカメラの向きの定義"""

    def __init__(self, eye_direction: VectorTuple, preferred_up: VectorTuple) -> None:
        self.eye_direction = eye_direction
        self.preferred_up = preferred_up


class CameraState:
    """カメラ構成のシリアライズ可能なスナップショット"""

    def __init__(
        self,
        eye: adsk.core.Point3D,
        target: adsk.core.Point3D,
        up: adsk.core.Vector3D,
        is_perspective: bool,
        perspective_angle: float,
        orthographic_height: float,
        camera_type: Optional[int] = None,
    ) -> None:
        self.eye = eye
        self.target = target
        self.up = up
        self.is_perspective = is_perspective
        self.perspective_angle = perspective_angle
        self.orthographic_height = orthographic_height
        self.camera_type = camera_type

    @classmethod
    def capture(cls, camera: adsk.core.Camera) -> "CameraState":
        """現在のカメラパラメータをキャプチャします。"""

        camera_type = getattr(camera, "cameraType", None)
        has_is_persp = hasattr(camera, "isPerspective")
        if has_is_persp:
            is_perspective = bool(camera.isPerspective)
        elif camera_type is not None:
            perspective_enum = getattr(adsk.core.CameraTypes, "PerspectiveCameraType", None)
            is_perspective = camera_type == perspective_enum
        else:
            is_perspective = True

        return cls(
            eye=camera.eye.copy(),
            target=camera.target.copy(),
            up=camera.upVector.copy(),
            is_perspective=is_perspective,
            perspective_angle=getattr(camera, "perspectiveAngle", 0.0),
            orthographic_height=getattr(camera, "orthographicHeight", 0.0),
            camera_type=camera_type,
        )

    def apply_to(self, camera: adsk.core.Camera) -> None:
        """保存されたパラメータを *camera* に復元します。"""

        applied_mode = False
        if self.camera_type is not None and hasattr(camera, "cameraType"):
            try:
                camera.cameraType = self.camera_type
                applied_mode = True
            except RuntimeError:
                # 一部のバージョンでは cameraType の代入が許可されていない
                applied_mode = False

        if not applied_mode and hasattr(camera, "isPerspective"):
            camera.isPerspective = self.is_perspective
            applied_mode = True

        if self.is_perspective:
            if hasattr(camera, "perspectiveAngle"):
                camera.perspectiveAngle = self.perspective_angle
        else:
            if hasattr(camera, "orthographicHeight"):
                camera.orthographicHeight = self.orthographic_height

        camera.eye = self.eye.copy()
        camera.target = self.target.copy()
        up = self.up.copy()
        if not up.normalize():
            raise ViewCubeCameraError("保存された up ベクトルを正規化できませんでした。")
        camera.upVector = up


_COMPONENT_VECTORS: Dict[str, VectorTuple] = {
    "front": (0.0, 1.0, 0.0),
    "back": (0.0, -1.0, 0.0),
    "right": (1.0, 0.0, 0.0),
    "left": (-1.0, 0.0, 0.0),
    "top": (0.0, 0.0, 1.0),
    "bottom": (0.0, 0.0, -1.0),
}

_CANONICAL_ORIENTATIONS: Dict[str, OrientationSpec] = {}
_ORIENTATION_LOOKUP: Dict[str, OrientationSpec] = {}
_FACE_ORIENTATION_KEYS: List[str] = []


def _normalize_key(name: str) -> str:
    normalized = name.strip().lower()
    for token in ("-", "+", "|"):
        normalized = normalized.replace(token, " ")
    normalized = " ".join(filter(None, normalized.split()))
    return normalized.replace(" ", "_")


def _compose_eye_direction(components: Iterable[str]) -> VectorTuple:
    x = y = z = 0.0
    for component in components:
        try:
            cx, cy, cz = _COMPONENT_VECTORS[component]
        except KeyError as exc:  # pragma: no cover - defensive
            raise ValueError(f"Unknown component '{component}'") from exc
        x += cx
        y += cy
        z += cz
    return x, y, z


def _default_up(components: Iterable[str]) -> VectorTuple:
    comps = set(components)
    if "bottom" in comps and "top" not in comps:
        return (0.0, 0.0, -1.0)
    return (0.0, 0.0, 1.0)


def _generate_aliases(components: Tuple[str, ...]) -> Iterable[str]:
    if len(components) <= 1:
        return []
    aliases = set()
    for perm in permutations(components):
        joined = "_".join(perm)
        aliases.add(joined)
        aliases.add("-".join(perm))
        aliases.add(" ".join(perm))
    return aliases


def _register_orientation(
    components: Tuple[str, ...],
    preferred_up: Optional[VectorTuple] = None,
    extra_aliases: Optional[Iterable[str]] = None,
) -> str:
    canonical = _normalize_key("_".join(components))
    if canonical in _CANONICAL_ORIENTATIONS:
        raise ValueError(f"Orientation '{canonical}' registered twice")

    eye_direction = _compose_eye_direction(components)
    if math.isclose(sum(v * v for v in eye_direction), 0.0, abs_tol=_EPS):
        raise ValueError("Eye direction must not be zero")

    spec = OrientationSpec(
        eye_direction=eye_direction,
        preferred_up=preferred_up or _default_up(components),
    )

    _CANONICAL_ORIENTATIONS[canonical] = spec

    aliases = {_normalize_key(canonical)}
    aliases.update(_normalize_key(alias) for alias in _generate_aliases(components))
    if extra_aliases:
        aliases.update(_normalize_key(alias) for alias in extra_aliases)

    for alias in aliases:
        _ORIENTATION_LOOKUP[alias] = spec

    return canonical


# Faces
_FACE_ORIENTATION_KEYS.append(_register_orientation(("front",)))
_FACE_ORIENTATION_KEYS.append(_register_orientation(("back",)))
_FACE_ORIENTATION_KEYS.append(_register_orientation(("right",)))
_FACE_ORIENTATION_KEYS.append(_register_orientation(("left",)))
_FACE_ORIENTATION_KEYS.append(
    _register_orientation(("top",), preferred_up=(0.0, 1.0, 0.0))
)
_FACE_ORIENTATION_KEYS.append(
    _register_orientation(("bottom",), preferred_up=(0.0, -1.0, 0.0))
)

# Edges
for components in (
    ("front", "right"),
    ("front", "left"),
    ("back", "right"),
    ("back", "left"),
    ("top", "front"),
    ("top", "back"),
    ("top", "right"),
    ("top", "left"),
    ("bottom", "front"),
    ("bottom", "back"),
    ("bottom", "right"),
    ("bottom", "left"),
):
    _register_orientation(components)

# Corners
for comp in (
    ("top", "front", "right"),
    ("top", "front", "left"),
    ("top", "back", "right"),
    ("top", "back", "left"),
    ("bottom", "front", "right"),
    ("bottom", "front", "left"),
    ("bottom", "back", "right"),
    ("bottom", "back", "left"),
):
    _register_orientation(comp)


_WORLD_AXES: Dict[str, VectorTuple] = {
    "x": (1.0, 0.0, 0.0),
    "y": (0.0, 1.0, 0.0),
    "z": (0.0, 0.0, 1.0),
}


def _vector(values: VectorTuple) -> adsk.core.Vector3D:
    return adsk.core.Vector3D.create(*values)


def _set_vector_components(vector: adsk.core.Vector3D, x: float, y: float, z: float) -> None:
    if hasattr(vector, "setWithArray"):
        vector.setWithArray([x, y, z])
    else:  # pragma: no cover - fallback for alternate APIs
        vector.x = x
        vector.y = y
        vector.z = z


def _apply_axis_angle(
    vector: adsk.core.Vector3D,
    axis: adsk.core.Vector3D,
    angle_radians: float,
) -> None:
    if abs(angle_radians) <= _EPS:
        return

    unit_axis = axis.copy()
    if not unit_axis.normalize():
        raise ViewCubeCameraError("Rotation axis cannot be normalized.")

    cos_angle = math.cos(angle_radians)
    sin_angle = math.sin(angle_radians)

    vx, vy, vz = vector.x, vector.y, vector.z
    ax, ay, az = unit_axis.x, unit_axis.y, unit_axis.z

    dot = vx * ax + vy * ay + vz * az
    cross_x = ay * vz - az * vy
    cross_y = az * vx - ax * vz
    cross_z = ax * vy - ay * vx

    new_x = vx * cos_angle + cross_x * sin_angle + ax * dot * (1 - cos_angle)
    new_y = vy * cos_angle + cross_y * sin_angle + ay * dot * (1 - cos_angle)
    new_z = vz * cos_angle + cross_z * sin_angle + az * dot * (1 - cos_angle)

    _set_vector_components(vector, new_x, new_y, new_z)


class ViewCubeCameraController:
    """Fusion 360 の ViewCube に一致する高レベルのカメラヘルパー"""

    def __init__(
        self,
        logger: Optional[Callable[[str], None]] = None,
        default_smooth: bool = True,
    ) -> None:
        self.app = adsk.core.Application.get()
        self.ui = self.app.userInterface
        self._logger = logger
        self._default_smooth = default_smooth

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def list_orientations(self) -> Tuple[str, ...]:
        """標準的な向きのキーを返します。"""

        return tuple(sorted(_CANONICAL_ORIENTATIONS.keys()))

    @classmethod
    def canonical_orientation_names(cls) -> Tuple[str, ...]:
        return tuple(sorted(_CANONICAL_ORIENTATIONS.keys()))

    def available_orientations(self) -> Tuple[str, ...]:
        """便利な :meth:`list_orientations` のエイリアス"""

        return self.list_orientations()

    def nearest_face_orientation(self) -> str:
        """現在のカメラ向きに最も近い ViewCube の面キーを返します。"""

        viewport = self._get_viewport()
        camera = viewport.camera
        target_to_eye = camera.target.vectorTo(camera.eye)
        if not target_to_eye.normalize():
            raise ViewCubeCameraError(
                "Camera eye coincides with target; cannot determine nearest face."
            )

        best_name: Optional[str] = None
        best_score = float("-inf")
        for name in _FACE_ORIENTATION_KEYS:
            spec = _CANONICAL_ORIENTATIONS[name]
            ideal = _vector(spec.eye_direction)
            if not ideal.normalize():
                continue
            score = target_to_eye.dotProduct(ideal)
            if score > best_score:
                best_score = score
                best_name = name

        if best_name is None:
            raise ViewCubeCameraError("No face orientations are registered.")
        return best_name

    def snap_to_nearest_face(self, smooth: Optional[bool] = None) -> str:
        """最も近い ViewCube 面にスナップします。使用したキーを返します。"""

        orientation = self.nearest_face_orientation()
        self.set_orientation(orientation, smooth)
        self._log(f"Snap nearest face -> {orientation}")
        return orientation

    def go_to(self, orientation: str, smooth: Optional[bool] = None) -> None:
        """カメラを *orientation* にスナップします。"""

        self.set_orientation(orientation, smooth)

    def set_orientation(self, orientation: str, smooth: Optional[bool] = None) -> None:
        spec = _ORIENTATION_LOOKUP.get(_normalize_key(orientation))
        if spec is None:
            raise ValueError(
                f"Unknown orientation '{orientation}'. "
                f"Available values: {', '.join(self.list_orientations())}"
            )
        self._apply_orientation(spec, smooth)
        self._log(f"Orientation -> {orientation}")

    def go_home(self, smooth: Optional[bool] = None) -> None:
        viewport = self._get_viewport()
        transition = self._resolve_smooth(smooth)
        viewport.goHome(transition)
        viewport.refresh()
        self._log("Go home")

    def fit_view(self) -> None:
        viewport = self._get_viewport()
        viewport.fit()
        viewport.refresh()
        self._log("Fit view")

    def capture_state(self) -> CameraState:
        viewport = self._get_viewport()
        return CameraState.capture(viewport.camera)

    def restore_state(self, state: CameraState, smooth: Optional[bool] = None) -> None:
        viewport = self._get_viewport()
        camera = viewport.camera
        state.apply_to(camera)
        camera.isSmoothTransition = self._resolve_smooth(smooth)
        viewport.camera = camera
        viewport.refresh()
        self._log("Restore state")

    def rotate_about_world_axis(
        self,
        axis: str,
        angle_degrees: float,
        smooth: Optional[bool] = None,
    ) -> None:
        axis_vector = self._parse_axis(axis)
        self._rotate_camera(axis_vector, math.radians(angle_degrees), smooth)
        self._log(f"Rotate world axis {axis} by {angle_degrees}°")

    def rotate_left_90(self, smooth: Optional[bool] = None) -> None:
        self.rotate_about_world_axis("z", 90.0, smooth)

    def rotate_right_90(self, smooth: Optional[bool] = None) -> None:
        self.rotate_about_world_axis("z", -90.0, smooth)

    def rotate_up_90(self, smooth: Optional[bool] = None) -> None:
        self.rotate_about_world_axis("x", -90.0, smooth)

    def rotate_down_90(self, smooth: Optional[bool] = None) -> None:
        self.rotate_about_world_axis("x", 90.0, smooth)

    def roll_clockwise_90(self, smooth: Optional[bool] = None) -> None:
        self.rotate_about_view_axis(-90.0, smooth)

    def roll_counter_clockwise_90(self, smooth: Optional[bool] = None) -> None:
        self.rotate_about_view_axis(90.0, smooth)

    def rotate_about_screen_vertical(
        self, angle_degrees: float, smooth: Optional[bool] = None
    ) -> None:
        viewport = self._get_viewport()
        axis = viewport.camera.upVector.copy()
        if not axis.normalize():
            raise ViewCubeCameraError("Camera up vector is zero; cannot rotate.")
        self._rotate_camera(axis, math.radians(angle_degrees), smooth)
        self._log(f"Rotate screen vertical by {angle_degrees}°")

    def rotate_about_screen_horizontal(
        self, angle_degrees: float, smooth: Optional[bool] = None
    ) -> None:
        viewport = self._get_viewport()
        camera = viewport.camera
        forward = camera.eye.vectorTo(camera.target)
        forward.normalize()
        right = forward.crossProduct(camera.upVector)
        if right.length <= _EPS:
            raise ViewCubeCameraError("Cannot derive screen horizontal axis.")
        right.normalize()
        self._rotate_camera(right, math.radians(angle_degrees), smooth)
        self._log(f"Rotate screen horizontal by {angle_degrees}°")

    def rotate_about_view_axis(
        self, angle_degrees: float, smooth: Optional[bool] = None
    ) -> None:
        viewport = self._get_viewport()
        camera = viewport.camera
        axis = camera.eye.vectorTo(camera.target)
        if not axis.normalize():
            raise ViewCubeCameraError("Camera forward vector is zero; cannot roll.")
        self._rotate_camera(axis, math.radians(angle_degrees), smooth)
        self._log(f"Roll by {angle_degrees}°")

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _log(self, message: str) -> None:
        if self._logger:
            try:
                self._logger(message)
            except Exception:  # pragma: no cover - logging should never break flow
                pass

    def _resolve_smooth(self, smooth: Optional[bool]) -> bool:
        return self._default_smooth if smooth is None else bool(smooth)

    def _get_viewport(self) -> adsk.core.Viewport:
        viewport = self.app.activeViewport
        if viewport is None:
            raise ViewCubeCameraError("No active viewport is available.")
        return viewport

    def _apply_orientation(self, spec: OrientationSpec, smooth: Optional[bool]) -> None:
        viewport = self._get_viewport()
        camera = viewport.camera
        target = camera.target.copy()
        distance = camera.eye.distanceTo(target)
        if distance <= _EPS:
            distance = 100.0

        eye_direction = _vector(spec.eye_direction)
        if not eye_direction.normalize():
            raise ViewCubeCameraError("Orientation eye direction cannot be normalized.")
        eye_offset = eye_direction.copy()
        eye_offset.scaleBy(distance)
        new_eye = target.copy()
        new_eye.translateBy(eye_offset)

        forward = new_eye.vectorTo(target)
        forward.normalize()
        _, _, up = self._orthogonal_basis(forward, _vector(spec.preferred_up))

        camera.eye = new_eye
        camera.target = target
        camera.upVector = up
        camera.isSmoothTransition = self._resolve_smooth(smooth)
        viewport.camera = camera
        viewport.refresh()

    def _orthogonal_basis(
        self,
        forward: adsk.core.Vector3D,
        preferred_up: adsk.core.Vector3D,
    ) -> Tuple[adsk.core.Vector3D, adsk.core.Vector3D, adsk.core.Vector3D]:
        fwd = forward.copy()
        if not fwd.normalize():
            raise ViewCubeCameraError("Cannot normalise forward vector.")

        up_candidate = preferred_up.copy()
        if up_candidate.length <= _EPS:
            up_candidate = adsk.core.Vector3D.create(0.0, 0.0, 1.0)

        right = fwd.crossProduct(up_candidate)
        if right.length <= _EPS:
            if abs(fwd.z) < 0.99:
                fallback = adsk.core.Vector3D.create(0.0, 0.0, 1.0)
            else:
                fallback = adsk.core.Vector3D.create(0.0, 1.0, 0.0)
            right = fwd.crossProduct(fallback)
        if right.length <= _EPS:
            right = fwd.crossProduct(adsk.core.Vector3D.create(1.0, 0.0, 0.0))
        right.normalize()
        up = right.crossProduct(fwd)
        up.normalize()
        return fwd, right, up

    def _rotate_camera(
        self,
        axis: adsk.core.Vector3D,
        angle_radians: float,
        smooth: Optional[bool],
    ) -> None:
        viewport = self._get_viewport()
        camera = viewport.camera
        rot_axis = axis.copy()
        if not rot_axis.normalize():
            raise ViewCubeCameraError("Rotation axis cannot be normalized.")
        target = camera.target.copy()
        offset = target.vectorTo(camera.eye)
        _apply_axis_angle(offset, rot_axis, angle_radians)
        new_eye = target.copy()
        new_eye.translateBy(offset)

        new_up = camera.upVector.copy()
        _apply_axis_angle(new_up, rot_axis, angle_radians)
        if not new_up.normalize():
            raise ViewCubeCameraError("Resulting up vector is degenerate.")

        camera.eye = new_eye
        camera.target = target
        camera.upVector = new_up
        camera.isSmoothTransition = self._resolve_smooth(smooth)
        viewport.camera = camera
        viewport.refresh()

    def _parse_axis(self, axis: str) -> adsk.core.Vector3D:
        cleaned = axis.strip().lower()
        sign = 1.0
        if cleaned.startswith("-"):
            sign = -1.0
            cleaned = cleaned[1:]
        cleaned = cleaned.strip()
        if cleaned not in _WORLD_AXES:
            raise ValueError("Axis must be one of ±x, ±y, ±z")
        vec = _vector(_WORLD_AXES[cleaned])
        vec.scaleBy(sign)
        return vec


def _create_orientation_method(name: str):
    def _method(self: ViewCubeCameraController, smooth: Optional[bool] = None) -> None:
        self.set_orientation(name, smooth)

    readable = name.replace("_", " ")
    _method.__name__ = name
    _method.__doc__ = f"カメラを '{readable}' 向きにスナップします。"
    return _method


for _orientation_name in ViewCubeCameraController.canonical_orientation_names():
    if hasattr(ViewCubeCameraController, _orientation_name):
        continue
    setattr(ViewCubeCameraController, _orientation_name, _create_orientation_method(_orientation_name))


__all__ = [
    "ViewCubeCameraController",
    "CameraState",
    "ViewCubeCameraError",
    "OrientationSpec",
]