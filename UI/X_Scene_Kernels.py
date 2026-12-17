"""Array operations for direct OpenGL rendering."""

import os
import numpy as np
from threading import Lock

_usage = {}
_usage_lock = Lock()


def _record(name, count):
    with _usage_lock:
        calls, rows = _usage.get(name, (0, 0))
        _usage[name] = (calls + 1, rows + count)


def Configure(Threads):
    if not 1 <= int(Threads) <= (os.cpu_count() or 1):
        raise ValueError("Thread count must be within the available logical processors")
    # This Python implementation uses NumPy's own threading policy.


def Info():
    return dict(
        Compiled=False, OpenMP=0, Threads=1, Available_Processors=os.cpu_count(), Floating_Point="NumPy"
    )


def Usage():
    with _usage_lock:
        return dict(_usage)


def Thread_Probe():
    return [1]


def Finite_Points(Points):
    points = np.asarray(Points)
    if points.ndim != 2 or points.shape[1] != 3:
        raise ValueError("Expected N x 3 points")
    mask = np.isfinite(points).all(1)
    _record("Finite_Points", len(points))
    return (None if mask.all() else mask), int(mask.sum())


def RGB_RGBA(Colors):
    if Colors.shape[1] < 3:
        raise ValueError("RGB input requires three channels")
    _record("RGB_RGBA", len(Colors))
    rgba = np.full((len(Colors), 4), 255, np.uint8)
    rgba[:, :3] = Colors[:, :3]
    return rgba


def Scalar_RGBA(Values, Table, Missing, Low, High):
    if Table.shape != (256, 4) or len(Missing) != 4 or High <= Low:
        raise ValueError("Invalid scalar lookup table or range")
    _record("Scalar_RGBA", len(Values))
    ok = np.isfinite(Values)
    result = np.empty((len(Values), 4), np.uint8)
    result[~ok] = Missing
    result[ok] = Table[np.clip((Values[ok] - Low) / (High - Low) * 256, 0, 255).astype(np.uint8)]
    return result


def Pack_RGBA(Colors):
    if Colors.shape[1] != 4:
        raise ValueError("Colors require four channels")
    _record("Pack_RGBA", len(Colors))
    return np.nan_to_num(np.rint(np.clip(Colors, 0, 1) * 255)).astype(np.uint8)


def Pick_Points(Points, Start, Ray, Length, Tolerance, Point_Ids=None):
    if Points.shape[1] != 3 or len(Start) != 3 or len(Ray) != 3 or not np.isfinite(Length) or Length <= 0:
        raise ValueError("Invalid point picking ray")
    n = len(Points) if Point_Ids is None else len(Point_Ids)
    if Point_Ids is not None and n and (min(Point_Ids) < 0 or max(Point_Ids) >= len(Points)):
        raise ValueError("Point ID is outside the source array")
    _record("Dense_Pick" if Point_Ids is None else "Indexed_Pick", n)
    best = None
    depth = dist = float("inf")
    for base in range(0, n, 65536):
        rows = slice(base, base + 65536)
        delta = Points[rows if Point_Ids is None else Point_Ids[rows]] - np.asarray(Start, dtype=float)
        with np.errstate(invalid="ignore"):
            d = (delta[:, 0] * Ray[0] + delta[:, 1] * Ray[1] + delta[:, 2] * Ray[2]) / Length
            e = np.abs(delta - d[:, None] * Ray).max(axis=1)
        ids = np.flatnonzero((d >= 0) & (d <= 1) & (e <= Tolerance) & (e < dist))
        if Tolerance >= 1 and len(ids):
            ids = [ids[e[ids].argmin()]]
        for i in ids:
            if d[i] <= depth + Tolerance and e[i] < dist:
                best = int(base + i if Point_Ids is None else Point_Ids[base + i])
                depth, dist = float(d[i]), float(e[i])
    return best, depth, dist


def Cloud_Layout(Points, Native):
    mask, n = Finite_Points(Points)
    _record("Cloud_Layout", n)
    ids = np.arange(n, dtype=np.int64) if mask is None else np.flatnonzero(mask)
    p = Points if mask is None else Points[mask]
    low = p.min(0) if n else np.zeros(3, dtype=p.dtype)
    high = p.max(0) if n else low.copy()
    divisions = 1024 if Native else 64
    fine = np.minimum(((p - low) / np.maximum(high - low, 1e-6) * divisions).astype(np.int32), divisions - 1)
    cells = fine >> 5 if Native else fine
    width = 32 if Native else 64
    keys = cells @ np.array([1, width, width**2], np.int32)
    combined = keys.astype(np.uint32)
    if Native:
        combined <<= 15
        for axis in range(3):
            for bit in range(5):
                combined |= ((fine[:, axis].astype(np.uint32) >> bit) & 1) << (3 * bit + axis)
    return ids, low, high, cells, keys, combined


def Leaf_Bounds(Points, Ids, Starts, Ends):
    if (
        len(Starts) != len(Ends)
        or (len(Starts) and (np.min(Starts) < 0 or np.max(Ends) > len(Ids)))
        or (len(Ids) and (np.min(Ids) < 0 or np.max(Ids) >= len(Points)))
    ):
        raise ValueError("Invalid leaf ranges")
    _record("Leaf_Bounds", len(Ids))
    low = np.empty((len(Starts), 3), Points.dtype)
    high = np.empty_like(low)
    for i, (a, b) in enumerate(zip(Starts, Ends)):
        points = Points[Ids[a:b]]
        low[i] = np.fmin.reduce(points, axis=0, initial=np.inf)
        high[i] = np.fmax.reduce(points, axis=0, initial=-np.inf)
    return (low + high) * 0.5, (high - low) * 0.5


def Point_Bounds(Points):
    p = np.asarray(Points)
    if p.ndim != 2 or p.shape[1] != 3:
        raise ValueError("Points require three coordinates")
    _record("Point_Bounds", len(p))
    if not len(p):
        return (1.0, -1.0) * 3
    return tuple(np.column_stack((np.nanmin(p, 0), np.nanmax(p, 0))).ravel())


def Scalar_Stats(Values):
    _record("Scalar_Stats", len(Values))
    v = np.asarray(Values)
    a = v[np.isfinite(v)]
    return (
        float(a.min()) if a.size else np.inf,
        float(a.max()) if a.size else -np.inf,
        a.size,
        int(np.isinf(v).sum()),
    )


def Color_Translucent(Colors):
    if Colors.shape[1] != 4:
        raise ValueError("Colors require four channels")
    _record("Color_Translucent", len(Colors))
    return bool((Colors[:, 3] < 0.999).any())
