from copy import deepcopy
from types import SimpleNamespace
import math
import os
import platform
import subprocess
from .X_Platform import Toolkit as UI, Base as _Base
from PIL import Image as PIL_Image, ImageDraw
from .X_Dynamic import Dynamic
from .X_Base import _Color
from .X_Editor_Overlay import Editor_Overlay_Mixin

class Editor(Editor_Overlay_Mixin, Dynamic):

    _Config_Default = dict(Dynamic._Config_Default, **{
        'Draw_Enabled': False,
        'Shape_Mode': 'Rectangle',
        'Polygon_Draw_Mode': 'Drag',
        'Shape_Color': '#ef4444',
        'Shape_Fill_Color': '#ef4444',
        'Shape_Fill_Alpha': 0.0,
        'Shape_Thickness': 3,
        'Active_Border_Color': '#38bdf8',
        'Default_Angle': 0,
        'Default_Text': 'Text',
        'Default_Text_Size': 20,
        'Default_Text_Anchor': 'CENTER',
        'Default_Text_Background': '',
        'Default_Text_Border_Color': 'Black',
        'Default_Text_Border_Thickness': 0,
        'Default_Text_Vertical': False,
        'Default_Annulus_Inner_Ratio': 0.5,
        'Default_Annulus_Start': 0.0,
        'Default_Annulus_End': 360.0,
        'Default_Rectangle_Annulus_Inner_Ratio': 0.5,
        'Default_Slot_Radius': None,
        'Min_Draw_Size': 8,
        'Pan_View_Enabled': False,
        'Clamp_Pan': False,
        'History_Limit': 100,
        'Handle_Size': 8,
        'Rotate_Handle_Distance': 34,
    })

    def __init__(self, Main, *args, **kwargs):
        super().__init__(Main, *args, **kwargs)
        self._Shapes = []
        self._Active_Shape_Index = -1
        self._Selected = -1
        self._Undo_Stack = []
        self._Redo_Stack = []
        self._Clipboard_Shape = None
        self._Drag_Mode = ''
        self._Resize_Handle = ''
        self._Drag_Start_X = 0.0
        self._Drag_Start_Y = 0.0
        self._Pan_Start_X = 0.0
        self._Pan_Start_Y = 0.0
        self._Pan_Select_Index = None
        self._Middle_Pan = False
        self._Touch_View = None
        self._Edit_Origin = None
        self._Pan_Cursor = None
        self._Draft_Shape = None
        self._Polygon_Preview_Point = None
        self._Original_Shape = None
        self._Before_Action = None
        self._Rotate_Center = [0.0, 0.0]
        self._On_Copy = False
        self._On_Cut = False
        self._On_Paste = False
        self._On_Undo = False
        self._On_Redo = False
        self._On_Import = False
        self._On_Export = False
        self._On_Select = False
        self._On_Draw = False
        self._On_Move = False
        self._On_Delete = False
        self._On_Delete_Request = False

    def _Create_Widget(self, Parent):
        Widget = super()._Create_Widget(Parent)
        for Event_Type in [UI.EVT_LEFT_DOWN, UI.EVT_MOTION, UI.EVT_LEFT_UP, UI.EVT_LEFT_DCLICK, UI.EVT_KEY_DOWN, UI.EVT_MOUSE_CAPTURE_LOST]:
            try:
                Widget.Unbind(Event_Type)
            except Exception:
                pass
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Handle_Editor_Down)
        Widget.Bind(UI.EVT_MOTION, self._Handle_Editor_Move)
        Widget.Bind(UI.EVT_LEFT_UP, self._Handle_Editor_Up)
        Widget.Bind(UI.EVT_LEFT_DCLICK, self._Handle_Editor_Double)
        Widget.Bind(UI.EVT_KEY_DOWN, self._Handle_Key)
        Widget.Bind(UI.EVT_KEY_UP, self._Handle_Editor_Pan_Key_End)
        Widget.Bind(UI.EVT_KILL_FOCUS, self._Handle_Editor_Pan_Key_End)
        Widget.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._Handle_Editor_Capture_Lost)
        Widget.Bind(UI.EVT_MIDDLE_DOWN, self._Handle_Editor_Down)
        Widget.Bind(UI.EVT_MIDDLE_UP, self._Handle_Editor_Up)
        Gestures = UI.TOUCH_ZOOM_GESTURE
        if UI.Platform == 'win32':
            Gestures |= UI.TOUCH_PAN_GESTURES
        if Widget.EnableTouchEvents(Gestures):
            Widget.Bind(UI.EVT_GESTURE_ZOOM, self._Handle_Editor_Touch_View)
            if UI.Platform == 'win32':
                Widget.Bind(UI.EVT_GESTURE_PAN, self._Handle_Editor_Touch_View)
        Widget.SetFocus()
        return Widget

    def _Make_Event(self, Name='', Value=None, Data=None):
        try:
            return SimpleNamespace(name=Name, value=Value, data=Data, sender=self, index=self._Active_Shape_Index, shape=self.Selected())
        except Exception:
            return SimpleNamespace(name=Name, value=Value, data=Data, sender=self)

    def _Fire(self, Name, Value=None, Data=None):
        try:
            Event = self._Make_Event(Name, Value, Data)
            Map = {'copy': self._On_Copy, 'cut': self._On_Cut, 'paste': self._On_Paste, 'undo': self._On_Undo, 'redo': self._On_Redo, 'import': self._On_Import, 'export': self._On_Export, 'select': self._On_Select, 'draw': self._On_Draw, 'move': self._On_Move, 'delete': self._On_Delete, 'change': self._On_Change}
            Callback = Map.get(Name, False)
            if Callback:
                Callback(Event)
            if Name not in ['copy', 'undo', 'redo', 'export', 'select'] and self._On_Change:
                self._On_Change(Event)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire -> {E}')
            return False

    def _Snapshot(self):
        try:
            return deepcopy(self._Shapes)
        except Exception:
            return []

    def _Push_Undo(self, State=None):
        try:
            self._Undo_Stack.append(deepcopy(State) if State is not None else self._Snapshot())
            Limit = int(self._History_Limit) if self._History_Limit else 100
            if len(self._Undo_Stack) > Limit:
                self._Undo_Stack.pop(0)
            self._Redo_Stack = []
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Push_Undo -> {E}')
            return False

    def _Default_Shape(self, Type, Points):
        try:
            Shape = {'Type': Type, 'Name': f'{Type} {len(self._Shapes) + 1}', 'Points': Points, 'Color': self._Shape_Color, 'Fill_Color': self._Shape_Fill_Color, 'Fill_Alpha': self._Shape_Fill_Alpha, 'Thickness': self._Shape_Thickness, 'Visible': True, 'Locked': False, 'Angle': float(self._Default_Angle)}
            if Type == 'Circle':
                Shape['Angle'] = 0
            if Type == 'Slot':
                Shape['Radius'] = self._Default_Slot_Radius
            if Type == 'Text':
                Shape['Text'] = str(self._Default_Text if self._Default_Text not in [None, False] else 'Text')
                Shape['Size'] = self._Default_Text_Size
                Shape['Anchor'] = self._Default_Text_Anchor
                Shape['Background'] = self._Default_Text_Background
                Shape['Border_Color'] = self._Default_Text_Border_Color
                Shape['Border_Thickness'] = self._Default_Text_Border_Thickness
                Shape['Vertical'] = self._Default_Text_Vertical
            if Type == 'Annulus':
                X1 = min(float(Points[0][0]), float(Points[1][0])) if len(Points) >= 2 else 0.0
                Y1 = min(float(Points[0][1]), float(Points[1][1])) if len(Points) >= 2 else 0.0
                X2 = max(float(Points[0][0]), float(Points[1][0])) if len(Points) >= 2 else float(self._Min_Draw_Size)
                Y2 = max(float(Points[0][1]), float(Points[1][1])) if len(Points) >= 2 else float(self._Min_Draw_Size)
                Size = max(abs(X2 - X1), abs(Y2 - Y1), float(self._Min_Draw_Size))
                Radius = Size / 2.0
                Ratio = max(0.0, min(1.0, float(self._Default_Annulus_Inner_Ratio if self._Default_Annulus_Inner_Ratio not in [None, False, ''] else 0.5)))
                Shape['CX'] = X1 + Radius
                Shape['CY'] = Y1 + Radius
                Shape['Radius1'] = Radius * Ratio
                Shape['Radius2'] = Radius
                Shape['Start'] = float(self._Default_Annulus_Start if self._Default_Annulus_Start not in [None, False, ''] else 0.0)
                Shape['End'] = float(self._Default_Annulus_End if self._Default_Annulus_End not in [None, False, ''] else 360.0)
                Shape.pop('Points', None)
            if Type == 'Rectangle_Annulus':
                X1 = min(float(Points[0][0]), float(Points[1][0])) if len(Points) >= 2 else 0.0
                Y1 = min(float(Points[0][1]), float(Points[1][1])) if len(Points) >= 2 else 0.0
                X2 = max(float(Points[0][0]), float(Points[1][0])) if len(Points) >= 2 else float(self._Min_Draw_Size)
                Y2 = max(float(Points[0][1]), float(Points[1][1])) if len(Points) >= 2 else float(self._Min_Draw_Size)
                W = max(abs(X2 - X1), float(self._Min_Draw_Size))
                H = max(abs(Y2 - Y1), float(self._Min_Draw_Size))
                Ratio = max(0.0, min(1.0, float(self._Default_Rectangle_Annulus_Inner_Ratio if self._Default_Rectangle_Annulus_Inner_Ratio not in [None, False, ''] else 0.5)))
                Margin = (1.0 - Ratio) * min(W, H) / 2.0
                Shape['CX'] = X1 + W / 2.0
                Shape['CY'] = Y1 + H / 2.0
                Shape['Width1'] = max(0.0, W - 2.0 * Margin)
                Shape['Height1'] = max(0.0, H - 2.0 * Margin)
                Shape['Width2'] = W
                Shape['Height2'] = H
                Shape.pop('Points', None)
            return Shape
        except Exception:
            return {'Type': Type, 'Points': Points}

    def _Shape_Points(self, Shape):
        try:
            Points = Shape.get('Points', None)
            if Points:
                return [[float(Point[0]), float(Point[1])] for Point in Points]
            Type = str(Shape.get('Type', 'Rectangle'))
            if Type in ['Text', 'text']:
                return [[float(Shape.get('X', Shape.get('CX', 0))), float(Shape.get('Y', Shape.get('CY', 0)))]]
            if Type in ['Rectangle', 'Rotated_Rectangle', 'rectangle', 'rect', 'Slot', 'slot']:
                CX = float(Shape.get('CX', Shape.get('X', 0)))
                CY = float(Shape.get('CY', Shape.get('Y', 0)))
                W = float(Shape.get('W', Shape.get('Width', 0)))
                H = float(Shape.get('H', Shape.get('Height', 0)))
                if W > 0 and H > 0:
                    return [[CX - W / 2, CY - H / 2], [CX + W / 2, CY + H / 2]]
            if Type in ['Ellipse', 'ellipse']:
                CX = float(Shape.get('CX', Shape.get('X', 0)))
                CY = float(Shape.get('CY', Shape.get('Y', 0)))
                RX = float(Shape.get('RX', Shape.get('Radius_X', Shape.get('W', 0) / 2)))
                RY = float(Shape.get('RY', Shape.get('Radius_Y', Shape.get('H', 0) / 2)))
                return [[CX - RX, CY - RY], [CX + RX, CY + RY]]
            if Type in ['Circle', 'circle']:
                CX = float(Shape.get('CX', Shape.get('X', 0)))
                CY = float(Shape.get('CY', Shape.get('Y', 0)))
                R = float(Shape.get('R', Shape.get('Radius', Shape.get('RX', 20))))
                return [[CX - R, CY - R], [CX + R, CY + R]]
            if Type in ['Rectangle_Annulus', 'rectangle_annulus']:
                return self._Rectangle_Annulus_Corners(Shape, True)
            if Type in ['Annulus', 'annulus']:
                Data = self._Annulus_Data(Shape)
                R = Data['Outer']
                return [[Data['CX'] - R, Data['CY'] - R], [Data['CX'] + R, Data['CY'] + R]]
            if Type in ['Line', 'line', 'Arrow', 'arrow']:
                return [[float(Shape.get('X1', 0)), float(Shape.get('Y1', 0))], [float(Shape.get('X2', 0)), float(Shape.get('Y2', 0))]]
            if Type in ['Point', 'point']:
                return [[float(Shape.get('X', Shape.get('CX', 0))), float(Shape.get('Y', Shape.get('CY', 0)))]]
            return []
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Shape_Points -> {E}')
            return []

    def _Shape_Visible(self, Shape):
        try:
            return bool(Shape.get('Visible', True))
        except Exception:
            return True

    def _Get_Shape_Color(self, Shape, Active=False):
        try:
            if Active:
                return self._Active_Border_Color
            return Shape.get('Color', self._Shape_Color)
        except Exception:
            return '#ef4444'

    def _Get_Shape_Thickness(self, Shape):
        try:
            return max(1, int(float(Shape.get('Thickness', self._Shape_Thickness))))
        except Exception:
            return 3

    def _Get_Shape_Fill(self, Shape):
        try:
            if float(Shape.get('Fill_Alpha', self._Shape_Fill_Alpha) or 0) <= 0:
                return ''
            return Shape.get('Fill_Color', self._Shape_Fill_Color)
        except Exception:
            return Shape.get('Fill_Color', self._Shape_Fill_Color)

    def _Shape_Angle(self, Shape):
        try:
            return float(Shape.get('Angle', 0.0))
        except Exception:
            return 0.0

    def _Rectangle_Annulus_Data(self, Shape):
        try:
            CX = float(Shape.get('CX', Shape.get('X', 0.0)))
            CY = float(Shape.get('CY', Shape.get('Y', 0.0)))
            Width1 = abs(float(Shape.get('Width1', Shape.get('Inner_Width', 0.0)) or 0.0))
            Height1 = abs(float(Shape.get('Height1', Shape.get('Inner_Height', 0.0)) or 0.0))
            Width2 = abs(float(Shape.get('Width2', Shape.get('Outer_Width', Shape.get('Width', Width1))) or 0.0))
            Height2 = abs(float(Shape.get('Height2', Shape.get('Outer_Height', Shape.get('Height', Height1))) or 0.0))
            Outer_W = max(Width1, Width2)
            Outer_H = max(Height1, Height2)
            Inner_W = min(Width1, Width2)
            Inner_H = min(Height1, Height2)
            Width2 = Outer_W
            Height2 = Outer_H
            if Width2 <= 0.0 or Height2 <= 0.0:
                Margin = 0.0
                Ratio = 0.0
            else:
                Margin = max(0.0, min((Width2 - Inner_W) / 2.0, (Height2 - Inner_H) / 2.0, Width2 / 2.0, Height2 / 2.0))
                Ratio = 0.0 if min(Width2, Height2) <= 0.0 else max(0.0, min(1.0, 1.0 - 2.0 * Margin / min(Width2, Height2)))
            Width1 = max(0.0, Width2 - 2.0 * Margin)
            Height1 = max(0.0, Height2 - 2.0 * Margin)
            Angle = float(Shape.get('Angle', 0.0) or 0.0)
            return {'CX':CX, 'CY':CY, 'Width1':Width1, 'Height1':Height1, 'Width2':Width2, 'Height2':Height2, 'Angle':Angle, 'Ratio':Ratio, 'Margin':Margin}
        except Exception:
            return {'CX':0.0, 'CY':0.0, 'Width1':0.0, 'Height1':0.0, 'Width2':0.0, 'Height2':0.0, 'Angle':0.0, 'Ratio':0.0, 'Margin':0.0}

    def _Rectangle_Annulus_Corners(self, Shape, Outer=True):
        try:
            Data = self._Rectangle_Annulus_Data(Shape)
            W = Data['Width2'] if bool(Outer) else Data['Width1']
            H = Data['Height2'] if bool(Outer) else Data['Height1']
            CX = Data['CX']
            CY = Data['CY']
            X1 = CX - W / 2.0
            X2 = CX + W / 2.0
            Y1 = CY - H / 2.0
            Y2 = CY + H / 2.0
            Points = [[X1, Y1], [X2, Y1], [X2, Y2], [X1, Y2]]
            return [self._Rotate_Point(Point[0], Point[1], CX, CY, Data['Angle']) for Point in Points]
        except Exception:
            return []

    def _Resize_Rectangle_Annulus_To_Point(self, Shape, Handle, X, Y):
        try:
            Data = self._Rectangle_Annulus_Data(Shape)
            C = math.cos(math.radians(Data['Angle']))
            S = math.sin(math.radians(Data['Angle']))
            DX = float(X) - Data['CX']
            DY = float(Y) - Data['CY']
            Local_X = DX * C + DY * S
            Local_Y = -DX * S + DY * C
            if Handle in ['outer', 'outer_corner']:
                Width2 = max(float(self._Min_Draw_Size), abs(Local_X) * 2.0)
                Height2 = max(float(self._Min_Draw_Size), abs(Local_Y) * 2.0)
                Margin = max(0.0, min(Data['Margin'], Width2 / 2.0, Height2 / 2.0))
                Shape['Width2'] = Width2
                Shape['Height2'] = Height2
                Shape['Width1'] = max(0.0, Width2 - 2.0 * Margin)
                Shape['Height1'] = max(0.0, Height2 - 2.0 * Margin)
                return Shape
            if Handle in ['outer_w', 'width']:
                Width2 = max(float(self._Min_Draw_Size), abs(Local_X) * 2.0)
                Height2 = max(float(self._Min_Draw_Size), Data['Height2'])
                Margin = max(0.0, min(Data['Margin'], Width2 / 2.0, Height2 / 2.0))
                Shape['Width2'] = Width2
                Shape['Height2'] = Height2
                Shape['Width1'] = max(0.0, Width2 - 2.0 * Margin)
                Shape['Height1'] = max(0.0, Height2 - 2.0 * Margin)
                return Shape
            if Handle in ['outer_h', 'height']:
                Width2 = max(float(self._Min_Draw_Size), Data['Width2'])
                Height2 = max(float(self._Min_Draw_Size), abs(Local_Y) * 2.0)
                Margin = max(0.0, min(Data['Margin'], Width2 / 2.0, Height2 / 2.0))
                Shape['Width2'] = Width2
                Shape['Height2'] = Height2
                Shape['Width1'] = max(0.0, Width2 - 2.0 * Margin)
                Shape['Height1'] = max(0.0, Height2 - 2.0 * Margin)
                return Shape
            if Handle == 'inner':
                Margin = max(0.0, min(Data['Width2'] / 2.0 - abs(Local_X), Data['Height2'] / 2.0 - abs(Local_Y), Data['Width2'] / 2.0, Data['Height2'] / 2.0))
                Shape['Width1'] = max(0.0, Data['Width2'] - 2.0 * Margin)
                Shape['Height1'] = max(0.0, Data['Height2'] - 2.0 * Margin)
                Shape['Width2'] = Data['Width2']
                Shape['Height2'] = Data['Height2']
                return Shape
            return Shape
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resize_Rectangle_Annulus_To_Point -> {E}')
            return Shape

    def _Annulus_Data(self, Shape):
        try:
            CX = float(Shape.get('CX', Shape.get('X', 0.0)))
            CY = float(Shape.get('CY', Shape.get('Y', 0.0)))
            Radius1 = abs(float(Shape.get('Radius1', Shape.get('R1', Shape.get('Inner_Radius', 0.0))) or 0.0))
            Radius2 = abs(float(Shape.get('Radius2', Shape.get('R2', Shape.get('Outer_Radius', Radius1))) or 0.0))
            Start = float(Shape.get('Start', Shape.get('Start_Angle', 0.0)) or 0.0)
            End = float(Shape.get('End', Shape.get('End_Angle', 360.0)) or 0.0)
            Sweep = (End - Start) % 360.0
            if abs(Sweep) < 1e-12:
                Sweep = 360.0
            return {'CX':CX, 'CY':CY, 'Radius1':Radius1, 'Radius2':Radius2, 'Inner':min(Radius1, Radius2), 'Outer':max(Radius1, Radius2), 'Start':Start % 360.0, 'End':End % 360.0, 'Sweep':Sweep}
        except Exception:
            return {'CX':0.0, 'CY':0.0, 'Radius1':0.0, 'Radius2':0.0, 'Inner':0.0, 'Outer':0.0, 'Start':0.0, 'End':0.0, 'Sweep':360.0}

    def _Annulus_Point(self, CX, CY, Radius, Angle):
        try:
            Theta = math.radians((90.0 - float(Angle)) % 360.0)
            return [float(CX) + float(Radius) * math.cos(Theta), float(CY) - float(Radius) * math.sin(Theta)]
        except Exception:
            return [float(CX), float(CY)]

    def _Annulus_Arc_Points(self, Shape, Radius):
        try:
            Data = self._Annulus_Data(Shape)
            Segments = max(8, min(256, int(round((Data['Sweep'] / 360.0) * (32.0 + 0.75 * max(1.0, Data['Outer']))))))
            Points = []
            for Index in range(Segments + 1):
                Angle = Data['Start'] + Data['Sweep'] * (Index / float(Segments))
                Points.append(self._Annulus_Point(Data['CX'], Data['CY'], Radius, Angle))
            return Points
        except Exception:
            return []

    def _Annulus_Polygon(self, Shape):
        try:
            Data = self._Annulus_Data(Shape)
            Outer = self._Annulus_Arc_Points(Shape, Data['Outer'])
            Inner = self._Annulus_Arc_Points(Shape, Data['Inner'])[::-1] if Data['Inner'] > 0.0 else [[Data['CX'], Data['CY']]]
            return Outer + Inner
        except Exception:
            return []

    def _Annulus_Point_Angle(self, CX, CY, X, Y):
        try:
            return math.degrees(math.atan2(float(X) - float(CX), float(CY) - float(Y))) % 360.0
        except Exception:
            return 0.0

    def _Annulus_Save_End_Angle(self, Shape, Data, Angle):
        try:
            Start = float(Shape.get('Start', Shape.get('Start_Angle', Data.get('Start', 0.0))) or 0.0)
            Angle = float(Angle) % 360.0
            Delta = abs((Angle - (Start % 360.0)) % 360.0)
            Delta = min(Delta, 360.0 - Delta)
            if Delta < 1e-6:
                return Start + 360.0
            return Angle
        except Exception:
            return Angle

    def _Set_Annulus_Radius(self, Shape, Radius, Outer=True):
        try:
            Radius = max(0.0, float(Radius))
            Radius1 = abs(float(Shape.get('Radius1', Shape.get('R1', 0.0)) or 0.0))
            Radius2 = abs(float(Shape.get('Radius2', Shape.get('R2', Radius1)) or 0.0))
            if bool(Outer):
                if Radius1 > Radius2:
                    Shape['Radius1'] = Radius
                else:
                    Shape['Radius2'] = Radius
            else:
                if Radius2 < Radius1:
                    Shape['Radius2'] = Radius
                else:
                    Shape['Radius1'] = Radius
            return Shape
        except Exception:
            return Shape

    def _Resize_Annulus_To_Point(self, Shape, Handle, X, Y):
        try:
            Data = self._Annulus_Data(Shape)
            Radius = math.hypot(float(X) - Data['CX'], float(Y) - Data['CY'])
            if Handle == 'outer':
                return self._Set_Annulus_Radius(Shape, max(Radius, float(self._Min_Draw_Size)), True)
            if Handle == 'inner':
                return self._Set_Annulus_Radius(Shape, Radius, False)
            if Handle == 'start':
                Shape['Start'] = self._Annulus_Point_Angle(Data['CX'], Data['CY'], X, Y)
                return Shape
            if Handle == 'end':
                Angle = self._Annulus_Point_Angle(Data['CX'], Data['CY'], X, Y)
                Shape['End'] = self._Annulus_Save_End_Angle(Shape, Data, Angle)
                return Shape
            return Shape
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resize_Annulus_To_Point -> {E}')
            return Shape

    def _Shape_Bounds(self, Shape):
        try:
            Points = self._Shape_Points(Shape)
            if not Points:
                return [0, 0, 0, 0]
            Xs = [float(Point[0]) for Point in Points]
            Ys = [float(Point[1]) for Point in Points]
            return [min(Xs), min(Ys), max(Xs), max(Ys)]
        except Exception:
            return [0, 0, 0, 0]

    def _Shape_Center(self, Shape):
        try:
            X1, Y1, X2, Y2 = self._Shape_Bounds(Shape)
            return [(X1 + X2) / 2.0, (Y1 + Y2) / 2.0]
        except Exception:
            return [0.0, 0.0]

    def _Rotate_Point(self, X, Y, CX, CY, Angle):
        try:
            Radian = math.radians(float(Angle))
            Cos = math.cos(Radian)
            Sin = math.sin(Radian)
            DX = float(X) - float(CX)
            DY = float(Y) - float(CY)
            return [float(CX) + DX * Cos - DY * Sin, float(CY) + DX * Sin + DY * Cos]
        except Exception:
            return [X, Y]

    def _World_To_Local(self, X, Y, Shape):
        try:
            CX, CY = self._Shape_Center(Shape)
            return self._Rotate_Point(X, Y, CX, CY, -self._Shape_Angle(Shape))
        except Exception:
            return [X, Y]

    def _Local_To_World(self, X, Y, Shape):
        try:
            CX, CY = self._Shape_Center(Shape)
            return self._Rotate_Point(X, Y, CX, CY, self._Shape_Angle(Shape))
        except Exception:
            return [X, Y]

    def _Rect_Corners(self, Shape):
        try:
            X1, Y1, X2, Y2 = self._Shape_Bounds(Shape)
            CX, CY = self._Shape_Center(Shape)
            Angle = self._Shape_Angle(Shape)
            Points = [[X1, Y1], [X2, Y1], [X2, Y2], [X1, Y2]]
            return [self._Rotate_Point(Point[0], Point[1], CX, CY, Angle) for Point in Points]
        except Exception:
            return []

    def _Rotated_Line_Points(self, Shape):
        try:
            Points = self._Shape_Points(Shape)
            if len(Points) < 2:
                return Points
            CX = (Points[0][0] + Points[1][0]) / 2.0
            CY = (Points[0][1] + Points[1][1]) / 2.0
            Angle = self._Shape_Angle(Shape)
            return [self._Rotate_Point(Points[0][0], Points[0][1], CX, CY, Angle), self._Rotate_Point(Points[1][0], Points[1][1], CX, CY, Angle)]
        except Exception:
            return []

    def _Ellipse_Polygon(self, Shape, Count=72):
        try:
            X1, Y1, X2, Y2 = self._Shape_Bounds(Shape)
            CX, CY = self._Shape_Center(Shape)
            RX = abs(X2 - X1) / 2.0
            RY = abs(Y2 - Y1) / 2.0
            Angle = self._Shape_Angle(Shape)
            Points = []
            for Index in range(int(Count)):
                Theta = (math.pi * 2.0 * Index) / float(Count)
                PX = CX + math.cos(Theta) * RX
                PY = CY + math.sin(Theta) * RY
                Points.append(self._Rotate_Point(PX, PY, CX, CY, Angle))
            return Points
        except Exception:
            return []

    def _Slot_Polygon(self, Shape, Count=24):
        # Rounded bounds share the same center, angle and resize handles as a rectangle.
        X1, Y1, X2, Y2 = self._Shape_Bounds(Shape)
        CX, CY = (X1 + X2) / 2.0, (Y1 + Y2) / 2.0
        Limit = min(X2 - X1, Y2 - Y1) / 2.0
        Raw = Shape.get('Radius')
        Radius = Limit if Raw is None else max(0.0, min(Limit, float(Raw)))
        if Radius <= 1e-12:
            return self._Rect_Corners(Shape)
        Points = []
        for X, Y, Start in [(X2 - Radius, Y2 - Radius, 0), (X1 + Radius, Y2 - Radius, 90), (X1 + Radius, Y1 + Radius, 180), (X2 - Radius, Y1 + Radius, 270)]:
            for Index in range(Count + 1):
                Angle = math.radians(Start + 90.0 * Index / Count)
                Points.append(self._Rotate_Point(X + Radius * math.cos(Angle), Y + Radius * math.sin(Angle), CX, CY, self._Shape_Angle(Shape)))
        return Points

    def _Shape_Draw_Points(self, Shape):
        try:
            Type = str(Shape.get('Type', 'Rectangle'))
            Points = self._Shape_Points(Shape)
            if Type in ['Slot', 'slot']:
                return self._Slot_Polygon(Shape)
            if Type in ['Rectangle', 'Rotated_Rectangle', 'rectangle', 'rect'] and len(Points) >= 2:
                return self._Rect_Corners(Shape)
            if Type in ['Ellipse', 'Circle', 'ellipse', 'circle'] and len(Points) >= 2:
                return self._Ellipse_Polygon(Shape)
            if Type in ['Annulus', 'annulus']:
                return self._Annulus_Polygon(Shape)
            if Type in ['Line', 'line', 'Arrow', 'arrow']:
                return self._Rotated_Line_Points(Shape)
            return Points
        except Exception:
            return []

    def _Normalize_Rect_Points(self, P1, P2):
        try:
            return [[min(P1[0], P2[0]), min(P1[1], P2[1])], [max(P1[0], P2[0]), max(P1[1], P2[1])]]
        except Exception:
            return [P1, P2]

    def _Build_Shape_From_Drag(self, X1, Y1, X2, Y2):
        try:
            Mode = str(self._Shape_Mode)
            P1 = [X1, Y1]
            P2 = [X2, Y2]
            if Mode in ['Rectangle', 'Ellipse', 'Circle', 'Rotated_Rectangle', 'Annulus', 'Rectangle_Annulus', 'Slot']:
                Points = self._Normalize_Rect_Points(P1, P2)
                if Mode in ['Circle', 'Annulus']:
                    W = abs(Points[1][0] - Points[0][0])
                    H = abs(Points[1][1] - Points[0][1])
                    Size = max(W, H)
                    Points[1][0] = Points[0][0] + Size
                    Points[1][1] = Points[0][1] + Size
                return self._Default_Shape(Mode, Points)
            if Mode == 'Point':
                return self._Default_Shape('Point', [P2])
            if Mode == 'Text':
                return self._Default_Shape('Text', [P2])
            if Mode == 'Line':
                return self._Default_Shape('Line', [P1, P2])
            if Mode == 'Arrow':
                return self._Default_Shape('Arrow', [P1, P2])
            if Mode == 'Polyline':
                return self._Default_Shape('Polyline', [P1, P2])
            if Mode == 'Polygon':
                Points = self._Normalize_Rect_Points(P1, P2)
                return self._Default_Shape('Polygon', [[Points[0][0], Points[0][1]], [Points[1][0], Points[0][1]], [Points[1][0], Points[1][1]], [Points[0][0], Points[1][1]]])
            return self._Default_Shape('Rectangle', self._Normalize_Rect_Points(P1, P2))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Build_Shape_From_Drag -> {E}')
            return None

    def _Move_Shape(self, Shape, DX, DY):
        try:
            DX = float(DX)
            DY = float(DY)
            Points = Shape.get('Points', None)
            if Points:
                Shape['Points'] = [[float(Point[0]) + DX, float(Point[1]) + DY] for Point in Points]
                return Shape
            for X_Key, Y_Key in [('CX', 'CY'), ('X', 'Y'), ('X1', 'Y1'), ('X2', 'Y2')]:
                if X_Key in Shape or Y_Key in Shape:
                    Shape[X_Key] = float(Shape.get(X_Key, 0)) + DX
                    Shape[Y_Key] = float(Shape.get(Y_Key, 0)) + DY
            return Shape
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Move_Shape -> {E}')
            return Shape

    def _Resize_Shape_To_Point(self, Shape, Handle, X, Y):
        try:
            Type = str(Shape.get('Type', 'Rectangle'))
            if Type in ['Annulus', 'annulus']:
                return self._Resize_Annulus_To_Point(Shape, Handle, X, Y)
            if Type in ['Rectangle_Annulus', 'rectangle_annulus']:
                return self._Resize_Rectangle_Annulus_To_Point(Shape, Handle, X, Y)
            if Type in ['Line', 'line', 'Polyline', 'polyline', 'Polygon', 'polygon', 'Quadrilateral', 'quadrilateral'] and str(Handle).startswith('p'):
                Points = self._Shape_Points(Shape)
                try:
                    Index = int(str(Handle)[1:])
                except Exception:
                    Index = -1
                if 0 <= Index < len(Points):
                    Points[Index] = [X, Y]
                    Shape['Points'] = Points
                return Shape
            if Type in ['Line', 'line', 'Arrow', 'arrow']:
                Points = self._Shape_Points(Shape)
                if len(Points) >= 2:
                    if Handle == 'start':
                        Points[0] = [X, Y]
                    elif Handle == 'end':
                        Points[1] = [X, Y]
                    Shape['Points'] = Points
                return Shape
            Original = deepcopy(self._Original_Shape) if self._Original_Shape is not None else deepcopy(Shape)
            X1, Y1, X2, Y2 = self._Shape_Bounds(Original)
            CX, CY = self._Shape_Center(Original)
            Angle = self._Shape_Angle(Original)
            Local = self._Rotate_Point(X, Y, CX, CY, -Angle)
            if Type in ['Circle', 'circle']:
                # Resize the circular bounds about their original center, including corner handles.
                if Handle not in ['nw', 'n', 'ne', 'e', 'se', 's', 'sw', 'w']:
                    return Shape
                Radius_X = abs(Local[0] - CX) if 'w' in Handle or 'e' in Handle else 0.0
                Radius_Y = abs(Local[1] - CY) if 'n' in Handle or 's' in Handle else 0.0
                Radius = max(Radius_X, Radius_Y, float(self._Min_Draw_Size) / 2.0)
                Shape['Points'] = [[CX - Radius, CY - Radius], [CX + Radius, CY + Radius]]
                for Key in ['R', 'Radius', 'RX']:
                    if Key in Shape:
                        Shape[Key] = Radius
                return Shape
            Min_X = X1
            Max_X = X2
            Min_Y = Y1
            Max_Y = Y2
            if 'w' in Handle:
                Min_X = Local[0]
            if 'e' in Handle:
                Max_X = Local[0]
            if 'n' in Handle:
                Min_Y = Local[1]
            if 's' in Handle:
                Max_Y = Local[1]
            if Handle == 'w':
                Min_X = Local[0]
            if Handle == 'e':
                Max_X = Local[0]
            if Handle == 'n':
                Min_Y = Local[1]
            if Handle == 's':
                Max_Y = Local[1]
            if Max_X < Min_X:
                Min_X, Max_X = Max_X, Min_X
            if Max_Y < Min_Y:
                Min_Y, Max_Y = Max_Y, Min_Y
            if abs(Max_X - Min_X) < float(self._Min_Draw_Size):
                Max_X = Min_X + float(self._Min_Draw_Size)
            if abs(Max_Y - Min_Y) < float(self._Min_Draw_Size):
                Max_Y = Min_Y + float(self._Min_Draw_Size)
            Local_Center = [(Min_X + Max_X) / 2.0, (Min_Y + Max_Y) / 2.0]
            New_Center = self._Rotate_Point(Local_Center[0], Local_Center[1], CX, CY, Angle)
            W = Max_X - Min_X
            H = Max_Y - Min_Y
            Shape['Points'] = [[New_Center[0] - W / 2.0, New_Center[1] - H / 2.0], [New_Center[0] + W / 2.0, New_Center[1] + H / 2.0]]
            Shape['Angle'] = Angle
            return Shape
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resize_Shape_To_Point -> {E}')
            return Shape

    def _Rotate_Shape_To_Point(self, Shape, X, Y):
        try:
            CX, CY = self._Rotate_Center
            Angle = math.degrees(math.atan2(float(Y) - CY, float(X) - CX)) + 90.0
            Shape['Angle'] = Angle
            return Shape
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Rotate_Shape_To_Point -> {E}')
            return Shape

    def _Point_In_Shape(self, Shape, X, Y):
        try:
            Type = str(Shape.get('Type', 'Rectangle'))
            Points = self._Shape_Draw_Points(Shape)
            Tolerance = max(6.0 / max(0.001, self._Image_Scale_X()), float(self._Get_Shape_Thickness(Shape)) * 2)
            if Type in ['Text', 'text'] and len(Points) >= 1:
                X1, Y1, X2, Y2 = self._Text_Image_Bounds(Shape, Points[0])
                return (X >= X1 - Tolerance and X <= X2 + Tolerance and Y >= Y1 - Tolerance and Y <= Y2 + Tolerance) or math.hypot(X - Points[0][0], Y - Points[0][1]) <= Tolerance * 2
            if Type in ['Line', 'line', 'Arrow', 'arrow'] and len(Points) >= 2:
                return self._Distance_To_Segment(X, Y, Points[0][0], Points[0][1], Points[1][0], Points[1][1]) <= Tolerance
            if Type in ['Polyline', 'polyline'] and len(Points) >= 2:
                for Index in range(len(Points) - 1):
                    if self._Distance_To_Segment(X, Y, Points[Index][0], Points[Index][1], Points[Index + 1][0], Points[Index + 1][1]) <= Tolerance:
                        return True
                return False
            if Type in ['Ellipse', 'Circle', 'ellipse', 'circle']:
                Local_X, Local_Y = self._World_To_Local(X, Y, Shape)
                X1, Y1, X2, Y2 = self._Shape_Bounds(Shape)
                CX = (X1 + X2) / 2.0
                CY = (Y1 + Y2) / 2.0
                RX = max(0.001, abs(X2 - X1) / 2.0)
                RY = max(0.001, abs(Y2 - Y1) / 2.0)
                return (((Local_X - CX) / RX) ** 2 + ((Local_Y - CY) / RY) ** 2) <= 1.0
            if Type in ['Annulus', 'annulus']:
                Data = self._Annulus_Data(Shape)
                Radius = math.hypot(float(X) - Data['CX'], float(Y) - Data['CY'])
                if Radius < max(0.0, Data['Inner'] - Tolerance) or Radius > Data['Outer'] + Tolerance:
                    return False
                if Data['Sweep'] >= 360.0 - 1e-9:
                    return True
                Angle = self._Annulus_Point_Angle(Data['CX'], Data['CY'], X, Y)
                return ((Angle - Data['Start']) % 360.0) <= Data['Sweep']
            if Type in ['Rectangle_Annulus', 'rectangle_annulus']:
                Data = self._Rectangle_Annulus_Data(Shape)
                C = math.cos(math.radians(Data['Angle']))
                S = math.sin(math.radians(Data['Angle']))
                DX = float(X) - Data['CX']
                DY = float(Y) - Data['CY']
                Local_X = DX * C + DY * S
                Local_Y = -DX * S + DY * C
                Outer = abs(Local_X) <= Data['Width2'] / 2.0 + Tolerance and abs(Local_Y) <= Data['Height2'] / 2.0 + Tolerance
                Inner = abs(Local_X) < max(0.0, Data['Width1'] / 2.0 - Tolerance) and abs(Local_Y) < max(0.0, Data['Height1'] / 2.0 - Tolerance)
                return Outer and not Inner
            if len(Points) >= 3:
                return self._Point_In_Polygon(X, Y, Points)
            X1, Y1, X2, Y2 = self._Shape_Bounds(Shape)
            return X >= X1 - Tolerance and X <= X2 + Tolerance and Y >= Y1 - Tolerance and Y <= Y2 + Tolerance
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_In_Shape -> {E}')
            return False

    def _Distance_To_Segment(self, PX, PY, AX, AY, BX, BY):
        try:
            DX = BX - AX
            DY = BY - AY
            Length = DX * DX + DY * DY
            if Length <= 0:
                return math.hypot(PX - AX, PY - AY)
            T = max(0.0, min(1.0, ((PX - AX) * DX + (PY - AY) * DY) / Length))
            X = AX + T * DX
            Y = AY + T * DY
            return math.hypot(PX - X, PY - Y)
        except Exception:
            return 999999.0

    def _Point_In_Polygon(self, X, Y, Points):
        try:
            Inside = False
            J = len(Points) - 1
            for I in range(len(Points)):
                XI, YI = Points[I]
                XJ, YJ = Points[J]
                if ((YI > Y) != (YJ > Y)) and (X < (XJ - XI) * (Y - YI) / ((YJ - YI) or 0.000001) + XI):
                    Inside = not Inside
                J = I
            return Inside
        except Exception:
            return False

    def _Find_Shape(self, View_X, View_Y):
        try:
            IX, IY = self._View_To_Image(View_X, View_Y)
            for Index in range(len(self._Shapes) - 1, -1, -1):
                Shape = self._Shapes[Index]
                if self._Shape_Visible(Shape) and self._Point_In_Shape(Shape, IX, IY):
                    return Index
            return -1
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Find_Shape -> {E}')
            return -1

    def _Nearest_Segment(self, Shape, X, Y):
        try:
            Points = self._Shape_Points(Shape)
            if len(Points) < 2:
                return [-1, 999999.0]
            Type = str(Shape.get('Type', ''))
            Last = len(Points) if Type in ['Polygon', 'polygon', 'Quadrilateral', 'quadrilateral'] and len(Points) > 2 else len(Points) - 1
            Best_Index = -1
            Best_Distance = 999999.0
            for Index in range(Last):
                A = Points[Index]
                B = Points[(Index + 1) % len(Points)]
                Distance = self._Distance_To_Segment(X, Y, A[0], A[1], B[0], B[1])
                if Distance < Best_Distance:
                    Best_Index = Index
                    Best_Distance = Distance
            return [Best_Index, Best_Distance]
        except Exception:
            return [-1, 999999.0]

    def _Insert_Point_On_Shape(self, View_X, View_Y):
        try:
            IX, IY = self._View_To_Image(View_X, View_Y)
            Index = self._Find_Shape(View_X, View_Y)
            if Index < 0:
                return False
            Shape = self._Shapes[Index]
            if Shape.get('Locked', False):
                return False
            Type = str(Shape.get('Type', ''))
            if Type not in ['Line', 'line', 'Polyline', 'polyline', 'Polygon', 'polygon', 'Quadrilateral', 'quadrilateral']:
                return False
            Segment, Distance = self._Nearest_Segment(Shape, IX, IY)
            Tolerance = max(8.0 / max(0.001, self._Image_Scale_X()), float(self._Get_Shape_Thickness(Shape)) * 3)
            if Segment < 0 or Distance > Tolerance:
                return False
            Points = self._Shape_Points(Shape)
            self._Push_Undo()
            if Type in ['Line', 'line']:
                Shape['Type'] = 'Polyline'
            Points.insert(Segment + 1, [IX, IY])
            Shape['Points'] = Points
            self._Active_Shape_Index = Index
            self._Selected = Index
            self.Refresh()
            self._Fire('change', Value=self.Selected())
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Insert_Point_On_Shape -> {E}')
            return False

    def _Handle_Image_Positions(self, Shape):
        try:
            Type = str(Shape.get('Type', 'Rectangle'))
            if Type in ['Text', 'text']:
                return {}
            if Type in ['Annulus', 'annulus']:
                Data = self._Annulus_Data(Shape)
                Mid = Data['Start'] + Data['Sweep'] / 2.0
                return {'inner': self._Annulus_Point(Data['CX'], Data['CY'], Data['Inner'], Mid), 'outer': self._Annulus_Point(Data['CX'], Data['CY'], Data['Outer'], Mid), 'start': self._Annulus_Point(Data['CX'], Data['CY'], Data['Outer'], Data['Start']), 'end': self._Annulus_Point(Data['CX'], Data['CY'], Data['Outer'], Data['End'])}
            if Type in ['Rectangle_Annulus', 'rectangle_annulus']:
                Data = self._Rectangle_Annulus_Data(Shape)
                Outer_W = self._Rotate_Point(Data['CX'] + Data['Width2'] / 2.0, Data['CY'], Data['CX'], Data['CY'], Data['Angle'])
                Outer_H = self._Rotate_Point(Data['CX'], Data['CY'] + Data['Height2'] / 2.0, Data['CX'], Data['CY'], Data['Angle'])
                Inner = self._Rotate_Point(Data['CX'] + Data['Width1'] / 2.0, Data['CY'] - Data['Height1'] / 2.0, Data['CX'], Data['CY'], Data['Angle'])
                Distance = float(self._Rotate_Handle_Distance) / max(0.001, self._Image_Scale_Y())
                Rotate = self._Rotate_Point(Data['CX'], Data['CY'] - Data['Height2'] / 2.0 - Distance, Data['CX'], Data['CY'], Data['Angle'])
                return {'inner':Inner, 'outer_w':Outer_W, 'outer_h':Outer_H, 'rotate':Rotate}
            if Type in ['Line', 'line', 'Arrow', 'arrow']:
                Points = self._Rotated_Line_Points(Shape)
                if len(Points) >= 2:
                    return {'start': Points[0], 'end': Points[1], 'rotate': self._Line_Rotate_Handle(Points)}
            if Type in ['Polyline', 'polyline', 'Polygon', 'polygon', 'Quadrilateral', 'quadrilateral']:
                Points = self._Shape_Points(Shape)
                return {'p' + str(Index): Points[Index] for Index in range(len(Points))}
            X1, Y1, X2, Y2 = self._Shape_Bounds(Shape)
            CX, CY = self._Shape_Center(Shape)
            Angle = self._Shape_Angle(Shape)
            Local = {'nw': [X1, Y1], 'n': [CX, Y1], 'ne': [X2, Y1], 'e': [X2, CY], 'se': [X2, Y2], 's': [CX, Y2], 'sw': [X1, Y2], 'w': [X1, CY]}
            Handles = {}
            for Key, Point in Local.items():
                Handles[Key] = self._Rotate_Point(Point[0], Point[1], CX, CY, Angle)
            Distance = float(self._Rotate_Handle_Distance) / max(0.001, self._Image_Scale_Y())
            Handles['rotate'] = self._Rotate_Point(CX, Y1 - Distance, CX, CY, Angle)
            return Handles
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Image_Positions -> {E}')
            return {}

    def _Line_Rotate_Handle(self, Points):
        try:
            X1, Y1 = Points[0]
            X2, Y2 = Points[1]
            CX = (X1 + X2) / 2.0
            CY = (Y1 + Y2) / 2.0
            DX = X2 - X1
            DY = Y2 - Y1
            Length = max(1.0, math.hypot(DX, DY))
            NX = -DY / Length
            NY = DX / Length
            Distance = float(self._Rotate_Handle_Distance) / max(0.001, self._Image_Scale_Y())
            return [CX + NX * Distance, CY + NY * Distance]
        except Exception:
            return [0.0, 0.0]

    def _Hit_Handle(self, View_X, View_Y):
        try:
            if not (0 <= self._Active_Shape_Index < len(self._Shapes)):
                return ['', '']
            Shape = self._Shapes[self._Active_Shape_Index]
            Handles = self._Handle_Image_Positions(Shape)
            Limit = max(8.0, float(self._Handle_Size) + 4.0)
            for Key, Point in Handles.items():
                X, Y = self._Image_To_View(Point[0], Point[1])
                if math.hypot(float(View_X) - X, float(View_Y) - Y) <= Limit:
                    if Key == 'rotate':
                        return ['rotate', Key]
                    return ['resize', Key]
            return ['', '']
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Hit_Handle -> {E}')
            return ['', '']

    def _Color_RGBA(self, Value, Alpha=1.0):
        try:
            Color = _Color(Value, '#ef4444')
            return (Color.Red(), Color.Green(), Color.Blue(), max(0, min(255, int(round(255 * float(Alpha))))))
        except Exception:
            return (239, 68, 68, max(0, min(255, int(round(255 * float(Alpha))))))

    def _Draw_Shape_Overlay(self, DC, Points, Type, Color, Fill, Alpha, Thickness):
        try:
            if self._Widget is None:
                return False
            Size = self._Widget.GetClientSize()
            Width = max(1, int(Size.width))
            Height = max(1, int(Size.height))
            Overlay = PIL_Image.new('RGBA', (Width, Height), (0, 0, 0, 0))
            Draw = ImageDraw.Draw(Overlay, 'RGBA')
            View = [(float(Point[0]), float(Point[1])) for Point in Points]
            Outline = self._Color_RGBA(Color, 1.0)
            Fill_RGBA = self._Color_RGBA(Fill, Alpha)
            # Match Windows bitmap premultiplication before Tk composites a translucent ROI.
            if os.name == 'nt' and 0 < Fill_RGBA[3] < 255:
                A = Fill_RGBA[3]
                Fill_RGBA = tuple(round((C * A // 255) * 255 / A) for C in Fill_RGBA[:3]) + (A,)
            Line_Width = max(1, int(Thickness))
            if Type in ['Polygon', 'polygon', 'Quadrilateral', 'quadrilateral', 'Rectangle', 'Rotated_Rectangle', 'rectangle', 'rect', 'Ellipse', 'Circle', 'ellipse', 'circle', 'Slot', 'slot'] and len(View) >= 3:
                Draw.polygon(View, fill=Fill_RGBA)
                Draw.line(View + [View[0]], fill=Outline, width=Line_Width, joint='curve')
            else:
                return False
            Bitmap = UI.Bitmap.FromBufferRGBA(Width, Height, Overlay.tobytes())
            DC.DrawBitmap(Bitmap, 0, 0, True)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Shape_Overlay -> {E}')
            return False

    def _Text_Bool(self, Value):
        try:
            if isinstance(Value, str):
                return Value.strip().lower() in ['1', 'true', 'yes', 'on']
            return bool(Value)
        except Exception:
            return False

    def _Text_Lines(self, Shape):
        try:
            Text = str(Shape.get('Text', self._Default_Text) if Shape.get('Text', self._Default_Text) not in [None, False] else '')
            if Text == '':
                Text = 'Text'
            if self._Text_Bool(Shape.get('Vertical', self._Default_Text_Vertical)):
                return [Char for Char in Text if Char not in ['\r', '\n']] or ['']
            Lines = Text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
            return Lines if len(Lines) > 0 else ['']
        except Exception:
            return ['Text']

    def _Text_Size(self, Shape):
        try:
            return max(1.0, float(Shape.get('Size', Shape.get('Text_Size', self._Default_Text_Size)) or self._Default_Text_Size))
        except Exception:
            return 20.0

    def _Text_Anchor_Offset(self, Anchor, Width, Height):
        try:
            Anchor = str(Anchor if Anchor not in [None, False] else 'CENTER').strip().upper()
            if Anchor in ['CENTER', 'C']:
                return [-float(Width) / 2.0, -float(Height) / 2.0]
            if Anchor == 'LINE':
                return [0.0, -float(Height)]
            if Anchor == 'N':
                return [-float(Width) / 2.0, 0.0]
            if Anchor == 'S':
                return [-float(Width) / 2.0, -float(Height)]
            if Anchor == 'E':
                return [-float(Width), -float(Height) / 2.0]
            if Anchor == 'W':
                return [0.0, -float(Height) / 2.0]
            if Anchor == 'NE':
                return [-float(Width), 0.0]
            if Anchor == 'NW':
                return [0.0, 0.0]
            if Anchor == 'SE':
                return [-float(Width), -float(Height)]
            if Anchor == 'SW':
                return [0.0, -float(Height)]
            return [-float(Width) / 2.0, -float(Height) / 2.0]
        except Exception:
            return [0.0, 0.0]

    def _Text_Image_Bounds(self, Shape, Point):
        try:
            Lines = self._Text_Lines(Shape)
            Size = self._Text_Size(Shape)
            Width = max([len(Line) for Line in Lines] + [1]) * Size * 0.65
            Height = max(1, len(Lines)) * Size * 1.2
            Offset = self._Text_Anchor_Offset(Shape.get('Anchor', self._Default_Text_Anchor), Width, Height)
            X1 = float(Point[0]) + Offset[0]
            Y1 = float(Point[1]) + Offset[1]
            return [X1, Y1, X1 + Width, Y1 + Height]
        except Exception:
            return [float(Point[0]), float(Point[1]), float(Point[0]), float(Point[1])]

    def _Text_Optional_Color(self, Value):
        try:
            Text = str(Value if Value not in [None, False] else '').strip()
            if Text.lower() in ['', 'none', 'null', 'false', 'transparent', 'transparency']:
                return None
            return _Color(Text, '#000000')
        except Exception:
            return None

    def _Draw_Text_Shape(self, DC, Shape, Active=False, Draft=False):
        try:
            Points = self._Shape_Points(Shape)
            if not Points:
                return False
            X, Y = self._Image_To_View(Points[0][0], Points[0][1])
            Scale = max(0.1, min(float(self._Image_Scale_X()), float(self._Image_Scale_Y())))
            Size = max(6, int(round(self._Text_Size(Shape) * Scale)))
            Font = UI.Font(Size, UI.FONTFAMILY_DEFAULT, UI.FONTSTYLE_NORMAL, UI.FONTWEIGHT_NORMAL)
            DC.SetFont(Font)
            Lines = self._Text_Lines(Shape)
            Extents = [DC.GetTextExtent(Line if Line != '' else ' ') for Line in Lines]
            Width = max([Item[0] for Item in Extents] + [1])
            Line_Height = max([DC.GetTextExtent('Ag')[1]] + [Item[1] for Item in Extents] + [1])
            Height = Line_Height * max(1, len(Lines))
            Offset = self._Text_Anchor_Offset(Shape.get('Anchor', self._Default_Text_Anchor), Width, Height)
            Draw_X = X + Offset[0]
            Draw_Y = Y + Offset[1]
            Background = self._Text_Optional_Color(Shape.get('Background', self._Default_Text_Background))
            Border_Thickness = max(0, int(round(float(Shape.get('Border_Thickness', self._Default_Text_Border_Thickness) or 0) * Scale)))
            Border_Color = self._Text_Optional_Color(Shape.get('Border_Color', self._Default_Text_Border_Color)) if Border_Thickness > 0 else None
            if Background is not None:
                DC.SetPen(UI.TRANSPARENT_PEN)
                DC.SetBrush(UI.Brush(Background))
                DC.DrawRectangle(int(round(Draw_X)), int(round(Draw_Y)), int(round(Width)), int(round(Height)))
            if Border_Color is not None:
                DC.SetPen(UI.Pen(Border_Color, max(1, Border_Thickness)))
                DC.SetBrush(UI.TRANSPARENT_BRUSH)
                DC.DrawRectangle(int(round(Draw_X)), int(round(Draw_Y)), int(round(Width)), int(round(Height)))
            Text_Color = Shape.get('Text_Color', Shape.get('Color', self._Shape_Color))
            DC.SetTextForeground(_Color(Text_Color, '#ef4444'))
            Angle = float(Shape.get('Angle', 0) or 0)
            Vertical = self._Text_Bool(Shape.get('Vertical', self._Default_Text_Vertical))
            for Index, Line in enumerate(Lines):
                Text_X = int(round(Draw_X))
                Text_Y = int(round(Draw_Y + Index * Line_Height))
                if Angle != 0 and not Vertical and hasattr(DC, 'DrawRotatedText'):
                    DC.DrawRotatedText(Line, Text_X, Text_Y, Angle)
                else:
                    DC.DrawText(Line, Text_X, Text_Y)
            Marker_Color = self._Active_Border_Color if Active or Draft else Text_Color
            Marker_Size = max(4, int(float(self._Handle_Size) * 0.75))
            DC.SetPen(UI.Pen(_Color(Marker_Color, '#38bdf8'), 1, UI.PENSTYLE_DOT if Draft else UI.PENSTYLE_SOLID))
            DC.SetBrush(UI.TRANSPARENT_BRUSH)
            DC.DrawEllipse(int(round(X - Marker_Size / 2)), int(round(Y - Marker_Size / 2)), Marker_Size, Marker_Size)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Text_Shape -> {E}')
            return False

    def _Draw_Rectangle_Annulus_Shape(self, DC, Shape, Active=False, Draft=False):
        try:
            Data = self._Rectangle_Annulus_Data(Shape)
            if Data['Width2'] <= 0.0 or Data['Height2'] <= 0.0:
                return False
            Color = self._Get_Shape_Color(Shape, Active)
            Thickness = self._Get_Shape_Thickness(Shape) + (1 if Active else 0)
            DC.SetPen(UI.Pen(_Color(Color, '#ef4444'), Thickness, UI.PENSTYLE_DOT if Draft else UI.PENSTYLE_SOLID))
            DC.SetBrush(UI.TRANSPARENT_BRUSH)
            Outer = [self._Image_To_View(Point[0], Point[1]) for Point in self._Rectangle_Annulus_Corners(Shape, True)]
            Inner = [self._Image_To_View(Point[0], Point[1]) for Point in self._Rectangle_Annulus_Corners(Shape, False)] if Data['Width1'] > 0.0 and Data['Height1'] > 0.0 else []
            if len(Outer) >= 4:
                DC.DrawLines([UI.Point(int(round(Point[0])), int(round(Point[1]))) for Point in Outer + [Outer[0]]])
            if len(Inner) >= 4:
                DC.DrawLines([UI.Point(int(round(Point[0])), int(round(Point[1]))) for Point in Inner + [Inner[0]]])
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Rectangle_Annulus_Shape -> {E}')
            return False

    def _Draw_Annulus_Shape(self, DC, Shape, Active=False, Draft=False):
        try:
            Data = self._Annulus_Data(Shape)
            if Data['Outer'] <= 0.0:
                return False
            Color = self._Get_Shape_Color(Shape, Active)
            Thickness = self._Get_Shape_Thickness(Shape) + (1 if Active else 0)
            Draw_DC = DC
            Draw_DC.SetPen(UI.Pen(_Color(Color, '#ef4444'), Thickness, UI.PENSTYLE_DOT if Draft else UI.PENSTYLE_SOLID))
            Draw_DC.SetBrush(UI.TRANSPARENT_BRUSH)
            Outer = [self._Image_To_View(Point[0], Point[1]) for Point in self._Annulus_Arc_Points(Shape, Data['Outer'])]
            Inner = [self._Image_To_View(Point[0], Point[1]) for Point in self._Annulus_Arc_Points(Shape, Data['Inner'])] if Data['Inner'] > 0.0 else []
            if len(Outer) >= 2:
                Draw_DC.DrawLines([UI.Point(int(round(Point[0])), int(round(Point[1]))) for Point in Outer])
            if len(Inner) >= 2:
                Draw_DC.DrawLines([UI.Point(int(round(Point[0])), int(round(Point[1]))) for Point in Inner])
            if Data['Sweep'] < 360.0 - 1e-9:
                Start_Outer = self._Image_To_View(*self._Annulus_Point(Data['CX'], Data['CY'], Data['Outer'], Data['Start']))
                End_Outer = self._Image_To_View(*self._Annulus_Point(Data['CX'], Data['CY'], Data['Outer'], Data['End']))
                Start_Inner = self._Image_To_View(*self._Annulus_Point(Data['CX'], Data['CY'], Data['Inner'], Data['Start'])) if Data['Inner'] > 0.0 else self._Image_To_View(Data['CX'], Data['CY'])
                End_Inner = self._Image_To_View(*self._Annulus_Point(Data['CX'], Data['CY'], Data['Inner'], Data['End'])) if Data['Inner'] > 0.0 else self._Image_To_View(Data['CX'], Data['CY'])
                Draw_DC.DrawLine(int(round(Start_Inner[0])), int(round(Start_Inner[1])), int(round(Start_Outer[0])), int(round(Start_Outer[1])))
                Draw_DC.DrawLine(int(round(End_Inner[0])), int(round(End_Inner[1])), int(round(End_Outer[0])), int(round(End_Outer[1])))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Annulus_Shape -> {E}')
            return False

    def _Draw_Rectangle_Direction_Arrow(self, DC, A, B, Color, Thickness):
        try:
            AX, AY = float(A[0]), float(A[1])
            BX, BY = float(B[0]), float(B[1])
            DX = BX - AX
            DY = BY - AY
            Length = math.hypot(DX, DY)
            if Length < 8.0:
                return False
            UX = DX / Length
            UY = DY / Length
            NX = -UY
            NY = UX
            Arrow_Length = min(Length * 0.45, max(16.0, min(48.0, float(self._Handle_Size) * 4.0)))
            Head_Length = max(6.0, min(12.0, Arrow_Length * 0.35))
            Head_Width = Head_Length * 0.55
            MX = (AX + BX) / 2.0
            MY = (AY + BY) / 2.0
            X1 = MX - UX * Arrow_Length / 2.0
            Y1 = MY - UY * Arrow_Length / 2.0
            X2 = MX + UX * Arrow_Length / 2.0
            Y2 = MY + UY * Arrow_Length / 2.0
            Draw_Color = _Color(Color, '#ef4444')
            DC.SetPen(UI.Pen(Draw_Color, max(1, int(round(float(Thickness))))))
            DC.SetBrush(UI.Brush(Draw_Color))
            DC.DrawLine(int(round(X1)), int(round(Y1)), int(round(X2)), int(round(Y2)))
            Points = [UI.Point(int(round(X2)), int(round(Y2))), UI.Point(int(round(X2 - UX * Head_Length + NX * Head_Width)), int(round(Y2 - UY * Head_Length + NY * Head_Width))), UI.Point(int(round(X2 - UX * Head_Length - NX * Head_Width)), int(round(Y2 - UY * Head_Length - NY * Head_Width)))]
            DC.DrawPolygon(Points)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Rectangle_Direction_Arrow -> {E}')
            return False

    def _Draw_Arrow_Line(self, DC, A, B, Color, Thickness, Size=None, Draft=False):
        try:
            AX, AY = float(A[0]), float(A[1])
            BX, BY = float(B[0]), float(B[1])
            DX = BX - AX
            DY = BY - AY
            Length = math.hypot(DX, DY)
            if Length < 1.0:
                return False
            UX = DX / Length
            UY = DY / Length
            NX = -UY
            NY = UX
            Arrow_Size = float(Size) if Size not in [None, False, ''] else max(18.0, float(self._Handle_Size) * 3.0)
            Head_Length = max(9.0, min(Length * 0.45, Arrow_Size))
            Head_Width = max(float(Thickness) * 2.0, Head_Length * 0.48)
            Base_X = BX - UX * Head_Length
            Base_Y = BY - UY * Head_Length
            Draw_Color = _Color(Color, '#ef4444')
            DC.SetPen(UI.Pen(Draw_Color, max(1, int(round(float(Thickness)))), UI.PENSTYLE_DOT if Draft else UI.PENSTYLE_SOLID))
            DC.SetBrush(UI.Brush(Draw_Color))
            DC.DrawLine(int(round(AX)), int(round(AY)), int(round(BX)), int(round(BY)))
            Points = [UI.Point(int(round(BX)), int(round(BY))), UI.Point(int(round(Base_X + NX * Head_Width)), int(round(Base_Y + NY * Head_Width))), UI.Point(int(round(Base_X - NX * Head_Width)), int(round(Base_Y - NY * Head_Width)))]
            DC.DrawPolygon(Points)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Arrow_Line -> {E}')
            return False

    def _Draw_Rectangle_Direction_Arrows(self, DC, Type, View, Color, Thickness, Active=False):
        try:
            if Type not in ['Rectangle', 'Rotated_Rectangle', 'rectangle', 'rect'] or len(View) < 4:
                return False
            A = [float(View[0][0]), float(View[0][1])]
            B = [float(View[1][0]), float(View[1][1])]
            if Active:
                Top_X = (float(View[0][0]) + float(View[1][0])) / 2.0
                Top_Y = (float(View[0][1]) + float(View[1][1])) / 2.0
                Bottom_X = (float(View[2][0]) + float(View[3][0])) / 2.0
                Bottom_Y = (float(View[2][1]) + float(View[3][1])) / 2.0
                DX = Bottom_X - Top_X
                DY = Bottom_Y - Top_Y
                Length = math.hypot(DX, DY)
                if Length > 1e-6:
                    Offset = min(Length * 0.28, max(10.0, float(self._Handle_Size) * 1.8))
                    A[0] += DX / Length * Offset
                    A[1] += DY / Length * Offset
                    B[0] += DX / Length * Offset
                    B[1] += DY / Length * Offset
            self._Draw_Rectangle_Direction_Arrow(DC, A, B, Color, Thickness)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Rectangle_Direction_Arrows -> {E}')
            return False

    def _Draw_Shape(self, DC, Shape, Active=False, Draft=False):
        try:
            if not self._Shape_Visible(Shape):
                return False
            Type = str(Shape.get('Type', 'Rectangle'))
            if Type in ['Text', 'text']:
                return self._Draw_Text_Shape(DC, Shape, Active, Draft)
            if Type in ['Annulus', 'annulus']:
                return self._Draw_Annulus_Shape(DC, Shape, Active, Draft)
            if Type in ['Rectangle_Annulus', 'rectangle_annulus']:
                return self._Draw_Rectangle_Annulus_Shape(DC, Shape, Active, Draft)
            Points = self._Shape_Draw_Points(Shape)
            if not Points:
                return False
            Color = self._Get_Shape_Color(Shape, Active)
            Fill = self._Get_Shape_Fill(Shape)
            Alpha = float(Shape.get('Fill_Alpha', self._Shape_Fill_Alpha) or 0)
            Thickness = self._Get_Shape_Thickness(Shape) + (1 if Active else 0)
            View = [self._Image_To_View(Point[0], Point[1]) for Point in Points]
            if not Draft and Fill not in [None, False, ''] and Alpha > 0 and Type not in ['Line', 'line', 'Arrow', 'arrow', 'Polyline', 'polyline', 'Point', 'point']:
                if self._Draw_Shape_Overlay(DC, View, Type, Color, Fill, Alpha, Thickness):
                    self._Draw_Rectangle_Direction_Arrows(DC, Type, View, Color, Thickness, Active)
                    return True
            Draw_DC = DC
            if Fill not in [None, False, ''] and 0 < Alpha < 1 and Type not in ['Line', 'line', 'Arrow', 'arrow', 'Polyline', 'polyline', 'Point', 'point']:
                try:
                    Draw_DC = UI.GCDC(DC)
                except Exception:
                    Draw_DC = DC
            Draw_DC.SetPen(UI.Pen(_Color(Color, '#ef4444'), Thickness, UI.PENSTYLE_DOT if Draft else UI.PENSTYLE_SOLID))
            if Fill in [None, False, ''] or Alpha <= 0 or Type in ['Line', 'line', 'Arrow', 'arrow', 'Polyline', 'polyline', 'Point', 'point']:
                Draw_DC.SetBrush(UI.TRANSPARENT_BRUSH)
            else:
                Fill_Color = _Color(Fill, '#ef4444')
                try:
                    Fill_Color.Set(Fill_Color.Red(), Fill_Color.Green(), Fill_Color.Blue(), max(0, min(255, int(round(255 * Alpha)))))
                except Exception:
                    pass
                Draw_DC.SetBrush(UI.Brush(Fill_Color))
            if Type in ['Rectangle', 'Rotated_Rectangle', 'rectangle', 'rect', 'Ellipse', 'Circle', 'ellipse', 'circle', 'Polygon', 'polygon', 'Quadrilateral', 'quadrilateral', 'Slot', 'slot'] and len(View) >= 3:
                Wx_Points = [UI.Point(int(round(Point[0])), int(round(Point[1]))) for Point in View]
                Draw_DC.DrawPolygon(Wx_Points)
                self._Draw_Rectangle_Direction_Arrows(Draw_DC, Type, View, Color, Thickness, Active)
            elif Type in ['Line', 'line'] and len(View) >= 2:
                Draw_DC.DrawLine(int(View[0][0]), int(View[0][1]), int(View[1][0]), int(View[1][1]))
            elif Type in ['Arrow', 'arrow'] and len(View) >= 2:
                self._Draw_Arrow_Line(Draw_DC, View[0], View[1], Color, Thickness, Shape.get('Size', None), Draft)
            elif Type in ['Polyline', 'polyline'] and len(View) >= 2:
                Wx_Points = [UI.Point(int(round(Point[0])), int(round(Point[1]))) for Point in View]
                Draw_DC.DrawLines(Wx_Points)
            elif Type in ['Point', 'point']:
                Size = max(3, int(float(self._Handle_Size)))
                X, Y = View[0]
                Draw_DC.DrawEllipse(int(X - Size / 2), int(Y - Size / 2), Size, Size)
            elif len(View) >= 2:
                Wx_Points = [UI.Point(int(Point[0]), int(Point[1])) for Point in View]
                if Type in ['Polygon', 'polygon', 'Quadrilateral', 'quadrilateral']:
                    Draw_DC.DrawPolygon(Wx_Points)
                else:
                    Draw_DC.DrawLines(Wx_Points)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Shape -> {E}')
            return False

    def _Draw_Handles(self, DC, Shape):
        try:
            Handles = self._Handle_Image_Positions(Shape)
            Size = max(5, int(float(self._Handle_Size)))
            Rotate_Point = Handles.get('rotate', None)
            Center = self._Shape_Center(Shape)
            DC.SetPen(UI.Pen(_Color(self._Active_Border_Color, '#38bdf8'), 1, UI.PENSTYLE_SHORT_DASH))
            if Rotate_Point is not None:
                CX, CY = self._Image_To_View(Center[0], Center[1])
                RX, RY = self._Image_To_View(Rotate_Point[0], Rotate_Point[1])
                DC.DrawLine(int(round(CX)), int(round(CY)), int(round(RX)), int(round(RY)))
            for Key, Point in Handles.items():
                X, Y = self._Image_To_View(Point[0], Point[1])
                DC.SetPen(UI.Pen(_Color(self._Active_Border_Color, '#38bdf8'), 2))
                DC.SetBrush(UI.Brush(_Color('#ffffff', '#ffffff')))
                if Key == 'rotate':
                    DC.DrawEllipse(int(round(X - Size)), int(round(Y - Size)), Size * 2, Size * 2)
                else:
                    DC.DrawRectangle(int(round(X - Size)), int(round(Y - Size)), Size * 2, Size * 2)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Handles -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        try:
            super()._Draw_Content(DC, Size)
            for Index, Shape in enumerate(self._Shapes):
                if not self._Shape_Visible(Shape):
                    continue
                self._Draw_Shape(DC, Shape, Active=(Index == self._Active_Shape_Index))
            if self._Draft_Shape is not None:
                self._Draw_Shape(DC, self._Draft_Shape, Draft=True)
                if self._Drag_Mode == 'polygon':
                    Points = [self._Image_To_View(*Point) for Point in self._Draft_Shape['Points']]
                    DC.SetPen(UI.Pen(_Color(self._Shape_Color, '#ef4444'), 1, UI.PENSTYLE_DOT))
                    DC.SetBrush(UI.Brush(_Color(self._Shape_Color, '#ef4444')))
                    for X, Y in Points:
                        DC.DrawCircle(round(X), round(Y), 3)
                    if Points and self._Polygon_Preview_Point is not None:
                        X, Y = self._Image_To_View(*self._Polygon_Preview_Point)
                        DC.DrawLine(round(Points[-1][0]), round(Points[-1][1]), round(X), round(Y))
            self._Draw_Overlays(DC)
            if 0 <= self._Active_Shape_Index < len(self._Shapes):
                self._Draw_Handles(DC, self._Shapes[self._Active_Shape_Index])
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Event_Position(self, Event):
        try:
            Position = Event.GetPosition()
            return float(Position.x), float(Position.y)
        except Exception:
            return 0.0, 0.0

    def _Editor_Can_Pan(self):
        return self._Pan_View_Enabled or (self._Pan_Zoom and self._Pan_Enabled)

    def _Editor_Is_Tap(self, View_X, View_Y):
        return math.hypot(View_X - self._Drag_Start_X, View_Y - self._Drag_Start_Y) < self._Widget.FromDIP(4)

    def _Begin_Editor_Pan(self, View_X, View_Y, Index=None, Middle=False):
        self._Drag_Mode = 'pan' if self._Editor_Can_Pan() else 'select'
        self._Pan_Select_Index = Index
        self._Middle_Pan = Middle
        self._Pan_Start_X, self._Pan_Start_Y = self._Pan_X, self._Pan_Y
        self._Drag_Start_X, self._Drag_Start_Y = View_X, View_Y
        if not self._Widget.HasCapture():
            self._Widget.CaptureMouse()

    def _Update_Editor_Pan(self, View_X, View_Y):
        if not self._Pan_Preview_Active:
            if self._Pan_Select_Index is not None and self._Editor_Is_Tap(View_X, View_Y):
                return
            self._Pan_Select_Index = None
            self._Begin_Pan_Preview()
        self._Pan_X = self._Pan_Start_X + View_X - self._Drag_Start_X
        self._Pan_Y = self._Pan_Start_Y + View_Y - self._Drag_Start_Y
        self._Update_Pan_Preview()
        self.Refresh()

    def _Handle_Editor_Pan_Key_End(self, Event):
        if self._Pan_Cursor is not None and (isinstance(Event, UI.FocusEvent) or Event.GetKeyCode() == UI.WXK_SPACE):
            self._Widget.SetCursor(self._Pan_Cursor)
            self._Pan_Cursor = None
        Event.Skip()

    def _Handle_Editor_Touch_View(self, Event):
        # GTK's zoom event tracks the center of both touches even at constant scale.
        if not self._Editor_Can_Pan():
            Event.Skip()
            return
        View_X, View_Y = self._Event_Position(Event)
        Is_Zoom = isinstance(Event, UI.ZoomGestureEvent)
        if Event.IsGestureStart() or self._Touch_View is None:
            if self._Drag_Mode != 'polygon':
                self._Handle_Editor_Capture_Lost()
                self._Drag_Mode = 'pan'
            self._Touch_View = (View_X, View_Y, self._Zoom)
        if Is_Zoom:
            Start_X, Start_Y, Start_Zoom = self._Touch_View
            Factor = Event.GetZoomFactor()
            if Factor > 0:
                Old_Pan_X, Old_Pan_Y = self._Pan_X, self._Pan_Y
                self._Pan_X += View_X - Start_X
                self._Pan_Y += View_Y - Start_Y
                if (self._Pan_X, self._Pan_Y) != (Old_Pan_X, Old_Pan_Y) or Start_Zoom * Factor != self._Zoom:
                    self._Zoom_At_View(View_X, View_Y, Start_Zoom * Factor)
            self._Touch_View = (View_X, View_Y, Start_Zoom)
        else:
            Delta = Event.GetDelta()
            if Delta.x or Delta.y:
                if not self._Pan_Preview_Active:
                    self._Begin_Pan_Preview()
                self._Pan_X += Delta.x
                self._Pan_Y += Delta.y
                self._Update_Pan_Preview()
                self.Refresh()
        if Event.IsGestureEnd():
            self._Touch_View = None
            self._End_Pan_Preview()
            if self._Drag_Mode == 'pan':
                self._Drag_Mode = ''
            self.Refresh()

    def _Handle_Editor_Down(self, Event):
        try:
            if self._Touch_View is not None or self._Drag_Mode not in ['', 'polygon']:
                return
            self.Focus()
            View_X, View_Y = self._Event_Position(Event)
            Middle = Event.MiddleDown()
            if Middle or (self._Editor_Can_Pan() and UI.GetKeyState(UI.WXK_SPACE)):
                if self._Editor_Can_Pan() and self._Drag_Mode != 'polygon':
                    self._Begin_Editor_Pan(View_X, View_Y, Middle=Middle)
                return
            IX, IY = self._View_To_Image(View_X, View_Y)
            if self._Draw_Enabled and self._Shape_Mode == 'Polygon' and self._Polygon_Draw_Mode == 'Click':
                if self._Draft_Shape is None:
                    self._Before_Action = self._Snapshot()
                    self._Draft_Shape = self._Default_Shape('Polygon', [])
                Points = self._Draft_Shape['Points']
                if not Points or math.hypot(IX - Points[-1][0], IY - Points[-1][1]) * self._Image_Scale_X() > 2:
                    Points.append([IX, IY])
                self._Drag_Mode = 'polygon'
                self.Refresh()
                return
            self._Drag_Start_X = IX
            self._Drag_Start_Y = IY
            if self._Draw_Enabled:
                self._Before_Action = self._Snapshot()
                self._Drag_Mode = 'draw'
                self._Draft_Shape = self._Build_Shape_From_Drag(IX, IY, IX, IY)
                self._Set_Interaction_Paint(True)
                if self._Widget is not None and not self._Widget.HasCapture():
                    self._Widget.CaptureMouse()
                self.Refresh()
                return
            Mode, Handle = self._Hit_Handle(View_X, View_Y)
            Index = self._Active_Shape_Index if Mode else self._Find_Shape(View_X, View_Y)
            if Index >= 0 and Index == self._Active_Shape_Index and not self._Shapes[Index].get('Locked', False):
                self._Before_Action = self._Snapshot()
                self._Drag_Mode = Mode or 'move'
                self._Resize_Handle = Handle
                self._Original_Shape = deepcopy(self._Shapes[Index])
                self._Edit_Origin = (View_X, View_Y)
                self._Rotate_Center = self._Shape_Center(self._Original_Shape)
                self._Set_Interaction_Paint(True)
                if self._Widget is not None and not self._Widget.HasCapture():
                    self._Widget.CaptureMouse()
                self._Fire('select', Value=self.Selected(), Data={'Physical':True})
                return
            self._Begin_Editor_Pan(View_X, View_Y, Index=Index)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Editor_Down -> {E}')

    def _Handle_Editor_Double(self, Event):
        try:
            if self._Touch_View is not None or UI.GetKeyState(UI.WXK_SPACE):
                return
            if self._Drag_Mode == 'polygon':
                self.Drawing_Finish()
                return
            View_X, View_Y = self._Event_Position(Event)
            if self._Insert_Point_On_Shape(View_X, View_Y):
                self._Drag_Mode = ''
                return
            try:
                Event.Skip()
            except Exception:
                pass
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Editor_Double -> {E}')

    def _Handle_Editor_Move(self, Event):
        try:
            if self._Touch_View is not None:
                return
            if self._Drag_Mode == 'polygon':
                self._Polygon_Preview_Point = self._View_To_Image(*self._Event_Position(Event))
                self.Refresh()
                return
            if self._Drag_Mode in ['', 'select'] or not (Event.MiddleIsDown() if self._Middle_Pan else Event.LeftIsDown()):
                return
            View_X, View_Y = self._Event_Position(Event)
            if self._Drag_Mode == 'pan':
                self._Update_Editor_Pan(View_X, View_Y)
                return
            if self._Edit_Origin is not None:
                if math.hypot(View_X - self._Edit_Origin[0], View_Y - self._Edit_Origin[1]) < self._Widget.FromDIP(4):
                    return
                self._Edit_Origin = None
            IX, IY = self._View_To_Image(View_X, View_Y)
            if self._Drag_Mode == 'draw' and self._Draft_Shape is not None:
                self._Draft_Shape = self._Build_Shape_From_Drag(self._Drag_Start_X, self._Drag_Start_Y, IX, IY)
                self.Refresh()
                return
            if self._Drag_Mode == 'move' and 0 <= self._Active_Shape_Index < len(self._Shapes):
                DX = IX - self._Drag_Start_X
                DY = IY - self._Drag_Start_Y
                Shape = deepcopy(self._Original_Shape)
                self._Move_Shape(Shape, DX, DY)
                self._Shapes[self._Active_Shape_Index] = Shape
                self.Refresh()
                return
            if self._Drag_Mode == 'resize' and 0 <= self._Active_Shape_Index < len(self._Shapes):
                Shape = deepcopy(self._Original_Shape)
                self._Resize_Shape_To_Point(Shape, self._Resize_Handle, IX, IY)
                self._Shapes[self._Active_Shape_Index] = Shape
                self.Refresh()
                return
            if self._Drag_Mode == 'rotate' and 0 <= self._Active_Shape_Index < len(self._Shapes):
                Shape = deepcopy(self._Original_Shape)
                self._Rotate_Shape_To_Point(Shape, IX, IY)
                self._Shapes[self._Active_Shape_Index] = Shape
                self.Refresh()
                return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Editor_Move -> {E}')

    def _Handle_Editor_Up(self, Event):
        try:
            if self._Touch_View is not None or self._Drag_Mode in ['', 'polygon'] or Event.MiddleUp() != self._Middle_Pan:
                return
            Pan_Mode = self._Drag_Mode == 'pan'
            View_X, View_Y = self._Event_Position(Event)
            if Pan_Mode:
                self._Update_Editor_Pan(View_X, View_Y)
            Select_Index = self._Pan_Select_Index if self._Pan_Select_Index is not None and self._Editor_Is_Tap(View_X, View_Y) else None
            if self._Drag_Mode == 'draw' and self._Draft_Shape is not None:
                Bounds = self._Shape_Bounds(self._Draft_Shape)
                if abs(Bounds[2] - Bounds[0]) >= float(self._Min_Draw_Size) or abs(Bounds[3] - Bounds[1]) >= float(self._Min_Draw_Size) or self._Draft_Shape.get('Type') in ['Point', 'Text']:
                    self._Push_Undo(self._Before_Action)
                    self._Shapes.append(self._Draft_Shape)
                    self._Active_Shape_Index = len(self._Shapes) - 1
                    self._Selected = self._Active_Shape_Index
                    self._Draw_Enabled = False
                    self._Fire('draw', Value=self.Selected())
                self._Draft_Shape = None
            elif self._Drag_Mode in ['move', 'resize', 'rotate'] and 0 <= self._Active_Shape_Index < len(self._Shapes):
                if self._Shapes[self._Active_Shape_Index] != self._Original_Shape:
                    self._Push_Undo(self._Before_Action)
                    self._Fire('move', Value=self.Selected())
            if Pan_Mode:
                self._End_Pan_Preview()
            else:
                self._Set_Interaction_Paint(False)
            self._Drag_Mode = ''
            self._Pan_Select_Index = None
            self._Middle_Pan = False
            self._Edit_Origin = None
            self._Resize_Handle = ''
            self._Original_Shape = None
            self._Before_Action = None
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            if Select_Index is not None:
                self._Active_Shape_Index = Select_Index if Select_Index < len(self._Shapes) else -1
                self._Selected = self._Active_Shape_Index
                self._Fire('select', Value=self.Selected(), Data={'Physical':True})
            self.Refresh()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Editor_Up -> {E}')

    def _Handle_Editor_Capture_Lost(self, Event=None):
        try:
            if self._Drag_Mode in ['move', 'resize', 'rotate'] and self._Original_Shape is not None and 0 <= self._Active_Shape_Index < len(self._Shapes):
                self._Shapes[self._Active_Shape_Index] = deepcopy(self._Original_Shape)
            if self._Drag_Mode == 'pan':
                self._End_Pan_Preview()
            else:
                self._Set_Interaction_Paint(False)
            self._Drag_Mode = ''
            self._Pan_Select_Index = None
            self._Middle_Pan = False
            self._Touch_View = None
            self._Edit_Origin = None
            self._Resize_Handle = ''
            self._Draft_Shape = None
            self._Original_Shape = None
            self._Before_Action = None
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Editor_Capture_Lost -> {E}')
            return False

    def _Handle_Key(self, Event):
        try:
            Key = Event.GetKeyCode()
            if Key == UI.WXK_SPACE and self._Editor_Can_Pan() and self._Drag_Mode != 'polygon':
                if self._Pan_Cursor is None:
                    self._Pan_Cursor = self._Widget.GetCursor()
                    self._Widget.SetCursor(UI.Cursor(UI.CURSOR_HAND))
                return
            if self._Drag_Mode == 'polygon':
                if Key in [UI.WXK_RETURN, UI.WXK_NUMPAD_ENTER]:
                    self.Drawing_Finish()
                    return
                if Key == UI.WXK_ESCAPE:
                    self.Drawing_Cancel()
                    return
                if Key in [UI.WXK_BACK, UI.WXK_DELETE]:
                    if self._Draft_Shape['Points']:
                        self._Draft_Shape['Points'].pop()
                    self.Refresh()
                    return
            if Key in [UI.WXK_DELETE, UI.WXK_BACK]:
                self.Delete_Selected()
                return
            if Event.ControlDown() and Key in [ord('C'), ord('c')]:
                self.Copy()
                return
            if Event.ControlDown() and Key in [ord('X'), ord('x')]:
                self.Cut()
                return
            if Event.ControlDown() and Key in [ord('V'), ord('v')]:
                self.Paste()
                return
            if Event.ControlDown() and Key in [ord('Z'), ord('z')]:
                self.Undo()
                return
            if Event.ControlDown() and Key in [ord('Y'), ord('y')]:
                self.Redo()
                return
            Event.Skip()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Key -> {E}')

    def Copy(self):
        try:
            Shape = self.Selected()
            if Shape is None:
                return False
            self._Clipboard_Shape = deepcopy(Shape)
            self._Fire('copy', Value=Shape)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Copy -> {E}')
            return False

    def Cut(self):
        try:
            if self.Copy() and self.Delete_Selected():
                self._Fire('cut', Value=self._Clipboard_Shape)
                return True
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Cut -> {E}')
            return False

    def Paste(self, Shape=None):
        try:
            Source = Shape if Shape is not None else self._Clipboard_Shape
            if Source is None:
                return False
            self._Push_Undo()
            if isinstance(Source, list):
                for Each in Source:
                    New_Shape = deepcopy(Each)
                    self._Move_Shape(New_Shape, 12, 12)
                    self._Shapes.append(New_Shape)
            else:
                New_Shape = deepcopy(Source)
                self._Move_Shape(New_Shape, 12, 12)
                self._Shapes.append(New_Shape)
            self._Active_Shape_Index = len(self._Shapes) - 1
            self._Selected = self._Active_Shape_Index
            self.Refresh()
            self._Fire('paste', Value=self.Selected())
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Paste -> {E}')
            return False

    def Undo(self):
        try:
            if not self._Undo_Stack:
                return False
            self._Redo_Stack.append(self._Snapshot())
            self._Shapes = self._Undo_Stack.pop()
            self._Active_Shape_Index = -1
            self._Selected = -1
            self.Refresh()
            self._Fire('undo', Value=self._Shapes)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Undo -> {E}')
            return False

    def Redo(self):
        try:
            if not self._Redo_Stack:
                return False
            self._Undo_Stack.append(self._Snapshot())
            self._Shapes = self._Redo_Stack.pop()
            self._Active_Shape_Index = -1
            self._Selected = -1
            self.Refresh()
            self._Fire('redo', Value=self._Shapes)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Redo -> {E}')
            return False

    def Select(self, Index=None):
        try:
            if Index is None:
                return self._Active_Shape_Index
            if isinstance(Index, dict):
                try:
                    Index = self._Shapes.index(Index)
                except Exception:
                    Index = -1
            Index = int(Index)
            self._Active_Shape_Index = Index if 0 <= Index < len(self._Shapes) else -1
            self._Selected = self._Active_Shape_Index
            self.Refresh()
            self._Fire('select', Value=self.Selected())
            return self._Active_Shape_Index
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Select -> {E}')
            return self._Active_Shape_Index

    def Selected(self):
        try:
            if 0 <= self._Active_Shape_Index < len(self._Shapes):
                return deepcopy(self._Shapes[self._Active_Shape_Index])
            return None
        except Exception:
            return None

    def Draw(self, Value=None):
        try:
            if Value is None:
                return self._Draw_Enabled
            if not Value and self._Drag_Mode == 'polygon':
                self.Drawing_Cancel()
            self._Draw_Enabled = bool(Value)
            return self._Draw_Enabled
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Draw -> {E}')
            return self._Draw_Enabled

    def Shape_Mode(self, Value=None):
        try:
            if Value is not None:
                if Value != self._Shape_Mode and self._Drag_Mode == 'polygon':
                    self.Drawing_Cancel()
                self._Shape_Mode = Value
            return self._Shape_Mode
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Mode -> {E}')
            return self._Shape_Mode

    def Drawing_Finish(self):
        # Commit click-built polygons as one undoable editor action.
        if self._Drag_Mode != 'polygon' or self._Draft_Shape is None or len(self._Draft_Shape['Points']) < 3:
            return False
        self._Push_Undo(self._Before_Action)
        self._Shapes.append(self._Draft_Shape)
        self._Draft_Shape = None
        self._Active_Shape_Index = len(self._Shapes) - 1
        self._Selected = self._Active_Shape_Index
        self._Drag_Mode = ''
        self._Draw_Enabled = False
        self.Refresh()
        self._Fire('draw', Value=self.Selected())
        return True

    def Drawing_Cancel(self):
        self._Handle_Editor_Capture_Lost()
        self._Polygon_Preview_Point = None
        self._Draw_Enabled = False
        return True

    def History_Clear(self):
        self._Undo_Stack = []
        self._Redo_Stack = []
        return True

    def Shape_Update(self, Index, Changes, History=True):
        if not isinstance(Index, int) or not 0 <= Index < len(self._Shapes) or not isinstance(Changes, dict):
            return False
        if History:
            self._Push_Undo()
        self._Shapes[Index].update(deepcopy(Changes))
        self.Refresh()
        self._Fire('change', Value=self.Selected())
        return True

    def Shape_Add(self, Shape):
        try:
            self._Push_Undo()
            Data = deepcopy(Shape)
            if 'Type' not in Data:
                Data['Type'] = self._Shape_Mode
            self._Shapes.append(Data)
            self._Active_Shape_Index = len(self._Shapes) - 1
            self._Selected = self._Active_Shape_Index
            self.Refresh()
            self._Fire('change', Value=self.Selected())
            return self._Active_Shape_Index
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Add -> {E}')
            return -1

    def Shapes(self):
        try:
            return deepcopy(self._Shapes)
        except Exception:
            return []

    def Delete(self):
        try:
            if self._Drag_Mode != '':
                self._Handle_Editor_Capture_Lost()
            return super().Delete()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Set(self, Path):
        try:
            if self._Drag_Mode != '':
                self._Handle_Editor_Capture_Lost()
            return super().Set(Path)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')
            return self

    def Shapes_Set(self, Shapes):
        try:
            self._Push_Undo()
            if self._Drag_Mode == 'pan':
                self._End_Pan_Preview()
            else:
                self._Set_Interaction_Paint(False)
            self._Drag_Mode = ''
            self._Pan_Select_Index = None
            self._Middle_Pan = False
            self._Touch_View = None
            self._Edit_Origin = None
            self._Resize_Handle = ''
            self._Draft_Shape = None
            self._Original_Shape = None
            self._Before_Action = None
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            self._Shapes = deepcopy(Shapes if isinstance(Shapes, list) else [])
            for Shape in self._Shapes:
                if 'Fill_Alpha' not in Shape:
                    Shape['Fill_Alpha'] = 0.0
                if 'Fill_Color' not in Shape and str(Shape.get('Type', '')) not in ['Line', 'Point', 'Arrow', 'Polyline', 'line', 'point', 'arrow']:
                    Shape['Fill_Color'] = Shape.get('Color', self._Shape_Fill_Color)
            self._Active_Shape_Index = 0 if self._Shapes else -1
            self._Selected = self._Active_Shape_Index
            self.Refresh()
            self._Fire('change', Value=self._Shapes)
            return self._Shapes
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shapes_Set -> {E}')
            return []

    def Clear_Shapes(self):
        try:
            self._Push_Undo()
            self._Shapes = []
            self._Active_Shape_Index = -1
            self._Selected = -1
            self.Refresh()
            self._Fire('change', Value=[])
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear_Shapes -> {E}')
            return False

    def Delete_Selected(self):
        try:
            if not (0 <= self._Active_Shape_Index < len(self._Shapes)):
                return False
            Shape = self._Shapes[self._Active_Shape_Index]
            if self._On_Delete_Request and self._On_Delete_Request(self._Make_Event('delete_request', Value=deepcopy(Shape))) is False:
                return False
            if not (0 <= self._Active_Shape_Index < len(self._Shapes)) or self._Shapes[self._Active_Shape_Index].get('Name') != Shape.get('Name'):
                return False
            self._Push_Undo()
            Shape = self._Shapes.pop(self._Active_Shape_Index)
            self._Active_Shape_Index = -1
            self._Selected = -1
            self.Refresh()
            self._Fire('delete', Value=Shape)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete_Selected -> {E}')
            return False

    def Export(self):
        try:
            Data = {'Type': 'Editor', 'Version': 2, 'Shapes': self.Shapes(), 'Path': self._Path, 'Zoom': self._Zoom, 'Pan': [self._Pan_X, self._Pan_Y]}
            self._Fire('export', Value=Data, Data=Data)
            return Data
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Export -> {E}')
            return {}

    def Import(self, Data):
        try:
            if isinstance(Data, dict):
                if 'Path' in Data:
                    self.Set(Data.get('Path'))
                self.Shapes_Set(Data.get('Shapes', []))
                if 'Zoom' in Data:
                    self.Zoom_Set(Data.get('Zoom'))
                if 'Pan' in Data and isinstance(Data.get('Pan'), (list, tuple)) and len(Data.get('Pan')) >= 2:
                    self.Pan(Data.get('Pan')[0], Data.get('Pan')[1])
            elif isinstance(Data, list):
                self.Shapes_Set(Data)
            self._Fire('import', Value=self._Shapes, Data=Data)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Import -> {E}')
            return False

    def Open(self, Path=None):
        try:
            Target = Path if Path not in [None, False, ''] else self._Path
            if Target in [None, False, '']:
                return False
            Target = os.fspath(Target)
            if _Base == 'WB':
                self._GUI.Download(Target)
            elif platform.system().lower() == 'windows':
                os.startfile(Target)
            elif platform.system().lower() == 'darwin':
                subprocess.Popen(['open', Target])
            else:
                subprocess.Popen(['xdg-open', Target])
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Open -> {E}')
            return False

    def Reset(self):
        try:
            super().Reset()
            self.Clear_Shapes()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Reset -> {E}')

    def Shape_Color(self, Value=None):
        try:
            if Value is not None:
                self._Shape_Color = Value
            return self._Shape_Color
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Color -> {E}')
            return self._Shape_Color

    def Shape_Fill(self, Color=None, Alpha=None):
        try:
            if Color is not None:
                self._Shape_Fill_Color = Color
            if Alpha is not None:
                self._Shape_Fill_Alpha = Alpha
            return [self._Shape_Fill_Color, self._Shape_Fill_Alpha]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Fill -> {E}')
            return [self._Shape_Fill_Color, self._Shape_Fill_Alpha]

    def Shape_Thickness(self, Value=None):
        try:
            if Value is not None:
                self._Shape_Thickness = Value
            return self._Shape_Thickness
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Thickness -> {E}')
            return self._Shape_Thickness

    def Active_Border_Color(self, Value=None):
        try:
            if Value is not None:
                self._Active_Border_Color = Value
                self.Refresh()
            return self._Active_Border_Color
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Active_Border_Color -> {E}')
            return self._Active_Border_Color

    def Show_All(self):
        try:
            for Shape in self._Shapes:
                Shape['Visible'] = True
            self.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show_All -> {E}')
            return False

    def Hide_All(self):
        try:
            for Shape in self._Shapes:
                Shape['Visible'] = False
            self.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide_All -> {E}')
            return False

    def Lock_All(self):
        try:
            for Shape in self._Shapes:
                Shape['Locked'] = True
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Lock_All -> {E}')
            return False

    def Unlock_All(self):
        try:
            for Shape in self._Shapes:
                Shape['Locked'] = False
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Unlock_All -> {E}')
            return False

    def Tools(self, Value=None):
        try:
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Tools -> {E}')
            return False

    def Bind(self, **Input):
        try:
            if 'On_Copy' in Input:
                self._On_Copy = Input['On_Copy']
                del Input['On_Copy']
            if 'On_Cut' in Input:
                self._On_Cut = Input['On_Cut']
                del Input['On_Cut']
            if 'On_Paste' in Input:
                self._On_Paste = Input['On_Paste']
                del Input['On_Paste']
            if 'On_Undo' in Input:
                self._On_Undo = Input['On_Undo']
                del Input['On_Undo']
            if 'On_Redo' in Input:
                self._On_Redo = Input['On_Redo']
                del Input['On_Redo']
            if 'On_Import' in Input:
                self._On_Import = Input['On_Import']
                del Input['On_Import']
            if 'On_Export' in Input:
                self._On_Export = Input['On_Export']
                del Input['On_Export']
            if 'On_Select' in Input:
                self._On_Select = Input['On_Select']
                del Input['On_Select']
            if 'On_Draw' in Input:
                self._On_Draw = Input['On_Draw']
                del Input['On_Draw']
            if 'On_Move' in Input:
                self._On_Move = Input['On_Move']
                del Input['On_Move']
            if 'On_Delete_Request' in Input:
                self._On_Delete_Request = Input.pop('On_Delete_Request')
            if 'On_Delete' in Input:
                self._On_Delete = Input['On_Delete']
                del Input['On_Delete']
            super().Bind(**Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')
