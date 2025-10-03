import types
import importlib
import sys


class DummyVector:
    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0):
        self.x = x
        self.y = y
        self.z = z

    def copy(self):
        return DummyVector(self.x, self.y, self.z)

    def normalize(self):
        mag = (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5
        if mag == 0.0:
            return False
        self.x /= mag
        self.y /= mag
        self.z /= mag
        return True

    def scaleBy(self, factor: float):
        self.x *= factor
        self.y *= factor
        self.z *= factor

    def dotProduct(self, other: "DummyVector") -> float:
        return self.x * other.x + self.y * other.y + self.z * other.z

    def crossProduct(self, other: "DummyVector") -> "DummyVector":
        return DummyVector(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def transformBy(self, matrix):
        # Not required for these tests.
        pass

    @staticmethod
    def create(x=0.0, y=0.0, z=0.0):
        return DummyVector(x, y, z)

    @property
    def length(self) -> float:
        return (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5


class DummyPoint:
    def __init__(self, x: float = 0.0, y: float = 0.0, z: float = 0.0):
        self.x = x
        self.y = y
        self.z = z

    def copy(self):
        return DummyPoint(self.x, self.y, self.z)

    def distanceTo(self, other: "DummyPoint") -> float:
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2 + (self.z - other.z) ** 2) ** 0.5

    def translateBy(self, vec: DummyVector):
        self.x += vec.x
        self.y += vec.y
        self.z += vec.z

    def vectorTo(self, other: "DummyPoint") -> DummyVector:
        return DummyVector(other.x - self.x, other.y - self.y, other.z - self.z)

    def transformBy(self, matrix):
        # Not required for these tests.
        pass


class DummyMatrix:
    @staticmethod
    def create():
        return DummyMatrix()

    def setToRotateTo(self, *args, **kwargs):
        pass


class DummyCamera:
    def __init__(self):
        self.eye = DummyPoint(0.0, -100.0, 0.0)
        self.target = DummyPoint(0.0, 0.0, 0.0)
        self.upVector = DummyVector(0.0, 0.0, 1.0)
        self.isPerspective = True
        self.perspectiveAngle = 45.0
        self.orthographicHeight = 100.0
        self.isSmoothTransition = True


class DummyViewport:
    def __init__(self):
        self.camera = DummyCamera()

    def refresh(self):
        pass

class DummyApplication:
    def __init__(self):
        self.userInterface = None
        self.activeViewport = DummyViewport()
    @staticmethod
    def get():
        return DummyApplication()

core = types.SimpleNamespace(
    Matrix3D=DummyMatrix,
    Vector3D=DummyVector,
    Point3D=DummyPoint,
    Application=DummyApplication,
    Camera=DummyCamera,
    Viewport=DummyViewport,
)

adsk_module = types.ModuleType("adsk")
adsk_module.core = core

sys.modules["adsk"] = adsk_module
sys.modules["adsk.core"] = core

sys.path.insert(0, r"c:\\github\\CamerDemo\\CameraDemo")
importlib.invalidate_caches()

module = importlib.import_module("lib.cameraUtils.camera_utility")
controller = module.ViewCubeCameraController()
controller.rotate_left_90()

nearest = controller.nearest_face_orientation()
assert nearest in {"front", "back", "left", "right", "top", "bottom"}

snapped = controller.snap_to_nearest_face()
assert snapped in {"front", "back", "left", "right", "top", "bottom"}
