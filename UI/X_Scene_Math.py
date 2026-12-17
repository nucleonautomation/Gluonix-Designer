"""Camera and transform math for both renderers."""
import math
import numpy as np

def Camera(Eye, Target=(0, 0, 0), Up=(0, 1, 0)):
    Forward = np.asarray(Target, dtype=float) - Eye
    Forward /= np.linalg.norm(Forward)
    Right = np.cross(Forward, Up)
    Right /= np.linalg.norm(Right)
    Vertical = np.cross(Right, Forward)
    Matrix = np.eye(4)
    Matrix[:3, :3] = [Right, Vertical, -Forward]
    Matrix[:3, 3] = -Matrix[:3, :3] @ Eye
    return Matrix


def Transform(Translation=(0, 0, 0), Angles=(0, 0, 0), Scale=(1, 1, 1)):
    from scipy.spatial.transform import Rotation

    Matrix = np.eye(4)
    Matrix[:3, :3] = Rotation.from_euler("xyz", Angles, degrees=True).as_matrix() @ np.diag(Scale)
    Matrix[:3, 3] = Translation
    return Matrix


def Projection(Aspect, Perspective=False, Size=4.0):
    Near, Far = 0.1, 100.0
    if Perspective:
        Focal = 1 / math.tan(math.radians(45) / 2)
        return np.array(
            [
                [Focal / Aspect, 0, 0, 0],
                [0, Focal, 0, 0],
                [0, 0, -(Far + Near) / (Far - Near), -2 * Far * Near / (Far - Near)],
                [0, 0, -1, 0],
            ]
        )
    return np.array(
        [
            [1 / (Size * Aspect), 0, 0, 0],
            [0, 1 / Size, 0, 0],
            [0, 0, -2 / (Far - Near), -(Far + Near) / (Far - Near)],
            [0, 0, 0, 1],
        ]
    )
