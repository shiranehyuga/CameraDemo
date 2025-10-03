import sys
import types
import importlib

adsk = types.ModuleType("adsk")
core = types.ModuleType("adsk.core")

class Vector3D:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = x
        self.y = y
        self.z = z
        self.length = (x ** 2 + y ** 2 + z ** 2) ** 0.5 or 1.0

    def copy(self):
        return Vector3D(self.x, self.y, self.z)

    def normalize(self):
        mag = (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5
        if mag == 0:
            return False
        self.x /= mag
        self.y /= mag
        self.z /= mag
        self.length = 1.0
        return True

    def scaleBy(self, factor: float):
        self.x *= factor
        self.y *= factor
        self.z *= factor
        self.length = (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5

    def crossProduct(self, other: "Vector3D") -> "Vector3D":
        return Vector3D(
            self.y * other.z - self.z * other.y,
            self.z * other.x - self.x * other.z,
            self.x * other.y - self.y * other.x,
        )

    def transformBy(self, matrix):
        pass


class Point3D:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x = x
        self.y = y
        self.z = z

    def copy(self):
        return Point3D(self.x, self.y, self.z)

    def distanceTo(self, other: "Point3D") -> float:
        return 100.0

    def translateBy(self, vec: Vector3D):
        self.x += vec.x
        self.y += vec.y
        self.z += vec.z

    def vectorTo(self, other: "Point3D") -> Vector3D:
        return Vector3D(other.x - self.x, other.y - self.y, other.z - self.z)


class Matrix3D:
    @staticmethod
    def create():
        return Matrix3D()

    def setToRotate(self, angle_radians, axis: Vector3D, target: Point3D):
        pass


class Camera:
    def __init__(self):
        self.eye = Point3D(0, -100, 0)
        self.target = Point3D(0, 0, 0)
        self.upVector = Vector3D(0, 0, 1)
        self.isPerspective = True
        self.perspectiveAngle = 0.0
        self.orthographicHeight = 0.0
        self.isSmoothTransition = True


class Viewport:
    def __init__(self):
        self.camera = Camera()

    def refresh(self):
        pass

    def goHome(self, transition):
        pass

    def fit(self):
        pass


class Application:
    def __init__(self):
        self.userInterface = None
        self.activeViewport = Viewport()

    @staticmethod
    def get():
        return Application()


core.Vector3D = Vector3D
core.Point3D = Point3D
core.Matrix3D = Matrix3D
core.Camera = Camera
core.Viewport = Viewport
core.Application = Application

adsk.core = core

sys.modules["adsk"] = adsk
sys.modules["adsk.core"] = core

sys.path.insert(0, r"c:\\github\\CamerDemo\\CameraDemo")
importlib.invalidate_caches()

try:
    mod = importlib.import_module("lib.cameraUtils")
except Exception as exc:
    print("import failed", repr(exc))
    raise
else:
    print("exported", [name for name in dir(mod) if name.startswith("ViewCube")])
    controller = mod.ViewCubeCameraController()
    print("orientation count", len(controller.list_orientations()))
