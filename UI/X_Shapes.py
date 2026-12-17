"""Standalone path sampling for Scene.Add_Shape."""

import math
from copy import deepcopy
import numpy as np


def _unit(v):
    a = np.asarray(v, float)
    n = np.linalg.norm(a)
    if n < 1e-12:
        raise ValueError("A nonzero direction is required")
    return a / n


class Region:
    @classmethod
    def From_Dict(cls, data):
        return cls(data)

    def __init__(self, data):
        self.data = deepcopy(data)
        self._Type = data.get("Type", data.get("Shape", data.get("Kind", "Polyline_3D")))
        self.Closed = bool(data.get("Closed", False))
        self.kind = str(self._Type).upper()
        if self.kind == "ARC_3D":
            self.center = np.asarray(data.get("Center", [data.get(k, 0) for k in "XYZ"]), float)
            normal = _unit(data.get("Normal", [0, 0, 1]))
            self.y = _unit(np.cross(normal, data.get("Axis_X", [1, 0, 0])))
            self.x = _unit(np.cross(self.y, normal))
            self.radius = float(data.get("Radius", 1))
            self.start = math.radians(float(data.get("Start_Angle", 0)))
            self.sweep = math.radians(float(data.get("Sweep_Angle", 90)))
        elif self.kind == "PATH_3D":
            self.segments = [Region(s) for s in data["Segments"]]
        elif self.kind == "LINE_3D":
            self.Points = [data.get("Point_A", data.get("Start")), data.get("Point_B", data.get("End"))]
        else:
            self.Points = np.asarray(data["Points"], float).reshape(-1, 3).tolist()

    def Length(self):
        if self.kind == "ARC_3D":
            return abs(self.radius * self.sweep)
        if self.kind == "PATH_3D":
            return sum(s.Length() for s in self.segments)
        p = self.Points + (self.Points[:1] if self.Closed else [])
        return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())

    def Sample(self, Step, Numpy=False):
        if Step <= 0:
            raise ValueError("Step must be positive")
        if self.kind == "ARC_3D":
            angles = np.linspace(
                self.start, self.start + self.sweep, max(2, math.ceil(self.Length() / Step) + 1)
            )[:, None]
            points = self.center + self.radius * (np.cos(angles) * self.x + np.sin(angles) * self.y)
        elif self.kind == "PATH_3D":
            points = []
            for s in self.segments:
                p = s.Sample(Step)
                points.extend(p[1:] if points and np.allclose(points[-1], p[0]) else p)
            if self.Closed and points and not np.allclose(points[0], points[-1]):
                points.append(points[0])
        else:
            points = self.Points + (self.Points[:1] if self.Closed else [])
        return np.asarray(points) if Numpy else np.asarray(points).tolist()

    def To_Dict(self, Numpy=False):
        return deepcopy(self.data)
