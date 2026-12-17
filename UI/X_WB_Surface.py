"""Direct WebGL geometry, camera transforms, picking and RGBA readback."""

import base64, io, hashlib, itertools
from PIL import Image
from . import X_Surface as UI

import numpy as np


from .X_Scene_Math import Camera, Projection

class GL:
    GL_POINTS, GL_LINES, GL_TRIANGLES = 0, 1, 4


class GL_Surface(UI.Panel):
    kind = "scene"

    def __init__(self, Parent):
        super().__init__(Parent)
        self._Objects = {}
        self._ids = itertools.count(1)
        self.resources = set()
        self._Size = (1, 1)
        self._Eye = np.array([0.0, 0.0, 10.0])
        self._Target = np.zeros(3)
        self._Ortho_Size = 4.0
        self._Perspective = False
        self._Closed = False
        self._Last_Pick = self._Mouse = None
        self.Bind(UI.EVT_PAINT, lambda e: self.Render())
        self.Bind(UI.EVT_MOUSEWHEEL, self._On_Wheel)
        self.Bind(UI.EVT_LEFT_DOWN, self._On_Down)
        self.Bind(UI.EVT_LEFT_UP, self._On_Up)
        self.Bind(UI.EVT_MOTION, self._On_Move)

    def Add(self, Points, Colors=(1, 1, 1, 1), Mode=GL.GL_POINTS, Matrix=None, Source_Ids=None):
        points = np.ascontiguousarray(Points, dtype=np.float32).reshape(-1, 3)
        ids = (
            np.arange(len(points), dtype=np.uint32) if Source_Ids is None else np.asarray(Source_Ids, dtype=np.uint32)
        )
        valid = np.isfinite(points).all(axis=1)
        colors = np.asarray(Colors)
        if colors.ndim > 1:
            colors = np.broadcast_to(colors, (len(points), 4))[valid]
        else:
            colors = np.broadcast_to(colors, (4,)).astype(np.float32)
        if Mode not in (0, 1, 4):
            raise ValueError("Expected points, lines or triangles")
        if Mode != 0:
            step = 2 if Mode == 1 else 3
            valid = np.repeat(valid.reshape(-1, step).all(axis=1), step)
            if colors.ndim > 1:
                colors = np.broadcast_to(np.asarray(Colors), (len(points), 4))[valid]
        obj = self._upload(points[valid], colors, Mode, ids[valid], None)
        obj.update(
            Visible=True,
            Pickable=True,
            Size=9.0,
            Line_Width=1.0,
            Matrix=np.eye(4) if Matrix is None else np.array(Matrix, copy=True),
            Mode=Mode,
            Colors=colors,
        )
        oid = next(self._ids)
        self._Objects[oid] = obj
        self.Refresh(False)
        return oid

    def Delete_Object(self, Object_Id):
        self._Objects.pop(Object_Id)
        self.Refresh(False)

    def Clear(self):
        for oid in tuple(self._Objects):
            self.Delete_Object(oid)

    def Matrix(self):
        return Projection(self._Size[0] / self._Size[1], self._Perspective, self._Ortho_Size) @ Camera(
            self._Eye, self._Target
        )

    def Render(self, Width=None, Height=None):
        w, h = self.GetClientSize()
        self._Size = (max(1, int(Width or w)), max(1, int(Height or h)))
        items = []
        self.resources.clear()
        for oid, o in self._Objects.items():
            d = o["desc"]
            self.resources.update(d[k] for k in ("points", "colors") if k in d)
            o["Clip_Matrix"] = self.Matrix() @ o["Matrix"]
            if o["Visible"]:
                items.append(
                    dict(
                        d,
                        id=oid,
                        matrix=o["Clip_Matrix"].T.ravel().tolist(),
                        size=o["Size"],
                        width=o["Line_Width"],
                        layer=0,
                        overlay=False,
                        alpha=False,
                    )
                )
        self.extra.update(scene=[[0.0, 0.0, 0.0, 1.0], items], framebuffer=self._Size)
        self.dirty()
        return True

    def Pixels(self):
        if not self.app.connected:
            raise RuntimeError("Readback requires a connected WebGL client")
        value = self.app.ask("pixels", self.handle, timeout=15)
        if not value:
            raise RuntimeError("Framebuffer unavailable")
        with Image.open(io.BytesIO(base64.b64decode(value, validate=True))) as im:
            if im.size != tuple(self._Size):
                raise ValueError("Unexpected framebuffer size")
            return np.asarray(im.convert("RGBA"), dtype=np.uint8)[::-1].copy()

    def _blob(self, raw):
        key = hashlib.blake2s(raw, digest_size=16).hexdigest()
        self.app.images[key] = raw
        return key

    def _upload(self, Points, Colors, Mode, Ids, Data):
        raw = np.ascontiguousarray(Points, dtype="<f4").tobytes()
        desc = dict(points=self._blob(raw), count=len(Points), mode=Mode)
        if Colors.ndim == 1:
            desc["solid"] = Colors.tolist()
        else:
            colors = Colors if Colors.dtype == np.uint8 else np.rint(np.clip(Colors, 0, 1) * 255).astype(np.uint8)
            desc["colors"] = self._blob(colors.tobytes())
        if hasattr(Data, "_Glyph_Pixels"):
            pixels = Data._Glyph_Pixels
            desc.update(
                uv=self._blob(Data._Glyph_UV.tobytes()), texture=self._blob(pixels.tobytes()), shape=pixels.shape[:2]
            )
        return dict(desc=desc, Points=Points, Ids=Ids)

    def Pick(self, X, Y):
        self.Render()
        best = None
        depth = float("inf")
        for oid, obj in self._Objects.items():
            if not obj["Visible"] or not obj["Pickable"]:
                continue
            pts = obj["Points"]
            matrix = obj["Clip_Matrix"]
            clip = pts @ matrix[:, :3].T + matrix[:, 3]
            with np.errstate(invalid="ignore", divide="ignore"):
                ndc = clip[:, :3] / clip[:, 3:]
                xy = (ndc[:, :2] + 1) * np.asarray(self._Size) / 2 - [X + 0.5, Y + 0.5]
                z = ndc[:, 2]
                mode = obj["desc"]["mode"]
                if mode == 4:
                    a, b, c = xy.reshape(-1, 3, 2).transpose(1, 0, 2)

                    def cross(p, q):
                        return p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]

                    denom = cross(b - a, c - a)
                    weights = np.column_stack((cross(b, c), cross(c, a), cross(a, b))) / denom[:, None]
                    valid = np.all(weights >= 0, axis=1)
                    distance = (weights * z.reshape(-1, 3)).sum(axis=1)
                    step = 3
                elif mode == 1:
                    a, b = xy[::2], xy[1::2]
                    d = b - a
                    t = np.clip(-(a * d).sum(axis=1) / np.maximum((d * d).sum(axis=1), 1e-15), 0, 1)
                    valid = np.linalg.norm(a + d * t[:, None], axis=1) <= max(1, obj["Line_Width"] / 2)
                    weights = np.column_stack((1 - t, t))
                    distance = (weights * z.reshape(-1, 2)).sum(axis=1)
                    step = 2
                else:
                    valid = np.max(np.abs(xy), axis=1) <= max(1, obj["Size"] / 2)
                    step = 1
                    distance = z
                candidates = np.flatnonzero(valid & (distance >= -1) & (distance <= 1) & (distance < depth))
                if not len(candidates):
                    continue
                idx = candidates[np.argmin(distance[candidates])]
                depth = distance[idx]
                i = idx * step
                point = pts[i] if step == 1 else weights[idx] @ pts[i : i + step]
                world = obj["Matrix"] @ np.r_[point, 1]
                best = dict(Object_Id=oid, Point_Id=int(obj["Ids"][i]), Point=world[:3].tolist())
        return best

    def Project(self, Point, Matrix=None):
        Clip = self.Matrix() @ (np.eye(4) if Matrix is None else Matrix) @ np.r_[Point, 1]
        return ((Clip[:2] / Clip[3] + 1) * np.array(self._Size) / 2).astype(int)

    def _On_Wheel(self, Event):
        self._Ortho_Size *= 0.85 if Event.GetWheelRotation() > 0 else 1 / 0.85
        self.Refresh(False)

    def _On_Down(self, Event):
        self._Mouse = (Event.GetX(), Event.GetY())
        self.CaptureMouse()

    def _On_Move(self, Event):
        from scipy.spatial.transform import Rotation

        if self._Mouse is None or not Event.Dragging():
            return
        DX, DY = Event.GetX() - self._Mouse[0], Event.GetY() - self._Mouse[1]
        if Event.ShiftDown():
            Delta = np.array([-DX, DY, 0.0]) * self._Ortho_Size * 2 / max(1, self.GetClientSize().height)
            self._Eye += Delta
            self._Target += Delta
        else:
            Turn = Rotation.from_euler("yx", [-DX * 0.4, -DY * 0.4], degrees=True)
            self._Eye = self._Target + Turn.apply(self._Eye - self._Target)
        self._Mouse = (Event.GetX(), Event.GetY())
        self.Refresh(False)

    def _On_Up(self, Event):
        if self.HasCapture():
            self.ReleaseMouse()
        self._Mouse = None
        Scale = self.GetContentScaleFactor()
        self.Render()
        self._Last_Pick = self.Pick(Event.GetX() * Scale, self._Size[1] - 1 - int(Event.GetY() * Scale))
