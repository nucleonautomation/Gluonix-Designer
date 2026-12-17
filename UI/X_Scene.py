from copy import deepcopy
from types import SimpleNamespace
import ctypes
import math
import os
import re
import time
import warnings
from .X_Platform import Toolkit as UI
import numpy as np
from PIL import Image as PIL_Image
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Wheel_Rotation
from .X_Custom import Event_Bind
from .X_Scene_Measurement import Scene_Measurement_Mixin
from .X_Scene_LOD import Scene_LOD_Mixin
from . import X_Scene_Geometry as Scene_Geometry
from .X_Scene_Geometry import _Array_From_Numpy, _Array_To_Numpy
from . import X_Scene_Kernels as CPU
from .X_Scene_Canvas import Canvas as _Scene_GL_Widget
from .X_Scene_Arrows import _Scene_Arrows

def _Native_Remote_Session():
    if os.name != 'nt':
        return False
    return bool(ctypes.windll.user32.GetSystemMetrics(0x1000)) or str(os.environ.get('SESSIONNAME', '')).upper().startswith('RDP')

def _Scalar_Limits(Values, Minimum, Maximum):
    Low, High, Finite, Infinite = CPU.Scalar_Stats(Values)
    return (Low if Minimum is None and Finite else float(0 if Minimum is None else Minimum), High if Maximum is None and Finite else float(1 if Maximum is None else Maximum))

class Scene(Scene_LOD_Mixin, Scene_Measurement_Mixin, _Scene_Arrows, Base_Widget):

    from .X_Scene_Defaults import Defaults as _Config_Default

    def __str__(self):
        return 'Native_Scene[]'

    def __repr__(self):
        return 'Native_Scene[]'

    def _Operation_Key(self, Key='Scene'):
        try:
            return str(Key if Key not in [False, None, ''] else 'Scene')
        except Exception:
            return 'Scene'


    def _Operation_Callback(self, Data):
        try:
            Callback = getattr(self, '_Callback', False)
            if Callback in [False, None, ''] or not callable(Callback):
                return False
            Callback(dict(Data))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Operation_Callback -> {E}')
            return False

    def _Operation_Text(self, Value=''):
        try:
            Text = str(Value if Value not in [False, None] else '').strip()
            Text = re.sub(r'(?:\s*\(\d+(?:\.\d+)?\s*s\))+$', '', Text).strip()
            return Text
        except Exception:
            return str(Value if Value not in [False, None] else '').strip()

    def _Operation_Result_Data(self, Key_Value, Status='Done', Text=None, Data=None):
        try:
            Now = time.perf_counter()
            Wall_Now = time.time()
            Record = dict(self._Operation_Active.get(Key_Value, {}))
            Start = float(Record.get('Start', Now) or Now)
            Text_Value = self._Operation_Text(Text if Text not in [False, None, ''] else Record.get('Text', ''))
            Data_Value = dict(Record.get('Data', {})) if isinstance(Record.get('Data', {}), dict) else {}
            if isinstance(Data, dict):
                Data_Value.update(Data)
            Type_Value = str(Data_Value.get('Type', Record.get('Type', Key_Value)) or Key_Value)
            Seconds = max(Now - Start, 0.0)
            return {'Status': str(Status), 'Key': str(Key_Value), 'Type': Type_Value, 'Text': Text_Value, 'Data': Data_Value, 'Progress': 1.0 if str(Status).lower() == 'done' else Record.get('Progress', None), 'Seconds': Seconds, 'Time': Seconds, 'Time_Text': f'{Seconds:.3f}s', 'Started': float(Record.get('Wall_Start', Wall_Now - Seconds) or (Wall_Now - Seconds)), 'Finished': Wall_Now}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Operation_Result_Data -> {E}')
            return {'Status': str(Status), 'Key': str(Key_Value), 'Type': str(Key_Value), 'Text': str(Text or ''), 'Data': Data if isinstance(Data, dict) else {}, 'Progress': None, 'Seconds': 0.0, 'Time': 0.0, 'Time_Text': '0.000s', 'Started': time.time(), 'Finished': time.time()}




    def Operation_Start(self, Text='Working', Progress=None, Key='Scene', Type=None, Data=None):
        try:
            Key_Value = self._Operation_Key(Key)
            Now = time.perf_counter()
            Record_Data = dict(Data) if isinstance(Data, dict) else {}
            if Type not in [False, None, '']:
                Record_Data['Type'] = str(Type)
            self._Operation_Active[Key_Value] = {'Text': self._Operation_Text(Text), 'Progress': Progress, 'Start': Now, 'Wall_Start': time.time(), 'Updated': Now, 'Type': Record_Data.get('Type', Key_Value), 'Data': Record_Data}
            self._Operation_Render()
            self._Operation_Start_Tick()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Operation_Start -> {E}')
            return False

    def Operation_Update(self, Text=None, Progress=None, Key='Scene', Type=None, Data=None):
        try:
            Key_Value = self._Operation_Key(Key)
            Now = time.perf_counter()
            if Key_Value not in self._Operation_Active:
                Record_Data = dict(Data) if isinstance(Data, dict) else {}
                if Type not in [False, None, '']:
                    Record_Data['Type'] = str(Type)
                self._Operation_Active[Key_Value] = {'Text': 'Working', 'Progress': None, 'Start': Now, 'Wall_Start': time.time(), 'Updated': Now, 'Type': Record_Data.get('Type', Key_Value), 'Data': Record_Data}
            if Text not in [False, None, '']:
                self._Operation_Active[Key_Value]['Text'] = self._Operation_Text(Text)
            if Progress is not None:
                self._Operation_Active[Key_Value]['Progress'] = Progress
            if Type not in [False, None, '']:
                self._Operation_Active[Key_Value]['Type'] = str(Type)
                Current_Data = self._Operation_Active[Key_Value].get('Data', {}) if isinstance(self._Operation_Active[Key_Value].get('Data', {}), dict) else {}
                Current_Data['Type'] = str(Type)
                self._Operation_Active[Key_Value]['Data'] = Current_Data
            if isinstance(Data, dict):
                Current_Data = self._Operation_Active[Key_Value].get('Data', {}) if isinstance(self._Operation_Active[Key_Value].get('Data', {}), dict) else {}
                Current_Data.update(Data)
                self._Operation_Active[Key_Value]['Data'] = Current_Data
            self._Operation_Active[Key_Value]['Updated'] = Now
            self._Operation_Render()
            self._Operation_Start_Tick()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Operation_Update -> {E}')
            return False


    def Operation_Error(self, Text='Operation failed', Key='Scene', Delay=2500, Data=None):
        try:
            Key_Value = self._Operation_Key(Key)
            Now = time.perf_counter()
            if Key_Value not in self._Operation_Active:
                self._Operation_Active[Key_Value] = {'Text': self._Operation_Text(Text), 'Progress': None, 'Start': Now, 'Wall_Start': time.time(), 'Updated': Now, 'Type': Key_Value, 'Data': {}}
            else:
                self._Operation_Active[Key_Value]['Text'] = self._Operation_Text(Text)
                self._Operation_Active[Key_Value]['Updated'] = Now
            self._Operation_Render()
            return self.Operation_End(Text=Text, Key=Key_Value, Delay=Delay, Status='Error', Data=Data)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Operation_Error -> {E}')
            return False

    def _Auto_Operation_Start(self, Text='Working', Key='Scene', Type='Scene', Data=None):
        try:
            if not hasattr(self, '_Operation_Auto_Depth'):
                self._Operation_Auto_Depth = 0
            if self._Operation_Auto_Depth > 0:
                self._Operation_Auto_Depth += 1
                return False
            self._Operation_Auto_Depth += 1
            return self.Operation_Start(Text=Text, Key=Key, Type=Type, Data=Data)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Auto_Operation_Start -> {E}')
            return False

    def _Auto_Operation_End(self, Started, Text=None, Key='Scene', Delay=1200, Data=None):
        try:
            if not hasattr(self, '_Operation_Auto_Depth'):
                self._Operation_Auto_Depth = 0
            self._Operation_Auto_Depth = max(int(self._Operation_Auto_Depth) - 1, 0)
            if Started:
                return self.Operation_End(Text=Text, Key=Key, Delay=Delay, Status='Done', Data=Data)
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Auto_Operation_End -> {E}')
            return False

    def _Auto_Operation_Error(self, Started, Text='Operation failed', Key='Scene', Delay=2500, Data=None):
        try:
            if not hasattr(self, '_Operation_Auto_Depth'):
                self._Operation_Auto_Depth = 0
            self._Operation_Auto_Depth = max(int(self._Operation_Auto_Depth) - 1, 0)
            if Started:
                return self.Operation_Error(Text=Text, Key=Key, Delay=Delay, Data=Data)
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Auto_Operation_Error -> {E}')
            return False

    def _Sync_Name(self):
        try:
            if self._Name != self._Last_Name:
                if self._Last_Name:
                    if self._Main and self._Last_Name in self._Main.__dict__ and self._Main.__dict__[self._Last_Name] is self:
                        del self._Main.__dict__[self._Last_Name]
                if self._Name and self._Main:
                    self._Main.__dict__[self._Name] = self
                self._Last_Name = self._Name
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Sync_Name -> {E}')

    def _Hive_Color(self, Value):
        Hive = {'Hive_Yellow': '#F4C430', 'Hive_Gold': '#D4A017', 'Hive_Honey': '#FFBF00', 'Hive_Amber': '#FFB000', 'Hive_Orange': '#F28C28', 'Hive_Brown': '#6B4F1D', 'Hive_Dark': '#1F1B16', 'Hive_Light': '#FFF8E1', 'Hive_Cream': '#FFF3BF', 'Hive_White': '#FFFFFF', 'Hive_Black': '#000000'}
        if isinstance(Value, str) and Value in Hive:
            return Hive[Value]
        return Value

    def _Color(self, Value, Default='#000000'):
        try:
            if Value in [None, False, '']:
                Value = Default
            Value = self._Hive_Color(Value)
            if isinstance(Value, str):
                Text = Value.strip()
                if Text.lower() in ['transparent', 'transparency']:
                    return '#000000'
                return Text
            return Value
        except Exception:
            return Default

    def _RGB(self, Value, Default='#000000'):
        try:
            Text = self._Color(Value, Default).strip()
            if Text.startswith('#'):
                Text = Text[1:]
            if len(Text) == 3:
                Text = ''.join(Each * 2 for Each in Text)
            if len(Text) >= 6:
                return [int(Text[0:2], 16) / 255.0, int(Text[2:4], 16) / 255.0, int(Text[4:6], 16) / 255.0]
            return [0.0, 0.0, 0.0]
        except Exception:
            return [0.0, 0.0, 0.0]

    def _Number(self, Value, Default=0):
        try:
            if Value in [None, False, '']:
                return Default
            Text = str(Value).strip()
            if Text.endswith('px'):
                Text = Text[:-2]
            if Text.endswith('%'):
                return Default
            return float(Text)
        except Exception:
            return Default

    def _Vector_Normalize(self, Value, Default):
        try:
            X = float(Value[0])
            Y = float(Value[1])
            Z = float(Value[2])
            Length = math.sqrt(X * X + Y * Y + Z * Z)
            if Length <= 0.000001:
                return list(Default)
            return [X / Length, Y / Length, Z / Length]
        except Exception:
            return list(Default)

    def _Safe_View_Up(self, Position, Focal, Up):
        try:
            View = [float(Position[0]) - float(Focal[0]), float(Position[1]) - float(Focal[1]), float(Position[2]) - float(Focal[2])]
            View = self._Vector_Normalize(View, [0, 0, 1])
            Up = self._Vector_Normalize(Up, [0, 0, 1])
            Dot = abs(View[0] * Up[0] + View[1] * Up[1] + View[2] * Up[2])
            if Dot < 0.96:
                return Up
            Candidates = [[0, 0, 1], [0, 1, 0], [1, 0, 0], [0, -1, 0]]
            Best = Candidates[0]
            Best_Dot = 999
            for Candidate in Candidates:
                Candidate_Dot = abs(View[0] * Candidate[0] + View[1] * Candidate[1] + View[2] * Candidate[2])
                if Candidate_Dot < Best_Dot:
                    Best_Dot = Candidate_Dot
                    Best = Candidate
            return Best
        except Exception:
            return [0, 0, 1]


    def _CSS_Value(self, Value):
        try:
            if Value is None or Value is False or Value == '':
                return 0
            if isinstance(Value, (int, float)):
                return Value
            Text = str(Value).strip()
            if Text.endswith('%') or Text.endswith('px') or Text.startswith('calc('):
                return Text
            return float(Text)
        except Exception:
            return Value

    def _CSS_Number_Unit(self, Value):
        try:
            if Value is None or Value is False or Value == '':
                return [0.0, 'px']
            if isinstance(Value, (int, float)):
                return [float(Value), 'px']
            Text = str(Value).strip()
            if Text.endswith('%'):
                return [float(Text[:-1]), '%']
            if Text.endswith('px'):
                return [float(Text[:-2]), 'px']
            return [float(Text), 'px']
        except Exception:
            return [None, 'css']

    def _CSS_Format(self, Number, Unit):
        try:
            if Number is None:
                return '0px'
            Number = round(float(Number), 3)
            if Unit == '%':
                return f'{Number}%'
            if Unit == 'px':
                return Number
            return f'{Number}px'
        except Exception:
            return '0px'

    def _CSS_Add(self, Base, Value):
        try:
            Base_Number, Base_Unit = self._CSS_Number_Unit(Base)
            Value_Number, Value_Unit = self._CSS_Number_Unit(Value)
            if Base_Number is not None and Value_Number is not None and Base_Unit == Value_Unit:
                return self._CSS_Format(Base_Number + Value_Number, Base_Unit)
            return Base
        except Exception:
            return Base

    def _CSS_Subtract(self, Base, Value):
        try:
            Base_Number, Base_Unit = self._CSS_Number_Unit(Base)
            Value_Number, Value_Unit = self._CSS_Number_Unit(Value)
            if Base_Number is not None and Value_Number is not None and Base_Unit == Value_Unit:
                return self._CSS_Format(Base_Number - Value_Number, Base_Unit)
            return Base
        except Exception:
            return Base

    def _CSS_Scale(self, Value, Scale):
        try:
            Number, Unit = self._CSS_Number_Unit(Value)
            if Number is not None:
                return self._CSS_Format(Number * float(Scale), Unit)
            return Value
        except Exception:
            return Value

    def _Unit(self, Value):
        if Value is None or Value is False or Value == '':
            return None
        if isinstance(Value, (int, float)):
            return f'{Value}px'
        return str(Value)


    def _Place_Value(self, Value):
        try:
            if Value in [None, False, '']:
                return None, None
            if isinstance(Value, (int, float)):
                return 'abs', int(round(float(Value)))
            Text = str(Value).strip()
            if Text.endswith('%'):
                return 'rel', float(Text[:-1]) / 100.0
            if Text.endswith('px'):
                return 'abs', int(round(float(Text[:-2])))
            return 'abs', int(round(float(Text)))
        except Exception:
            return None, None

    def _Place_Args(self):
        Args = {}
        Left_Type, Left_Value = self._Place_Value(self._Left)
        Top_Type, Top_Value = self._Place_Value(self._Top)
        Right_Type, Right_Value = self._Place_Value(self._Right)
        Bottom_Type, Bottom_Value = self._Place_Value(self._Bottom)
        Width_Type, Width_Value = self._Place_Value(self._Width)
        Height_Type, Height_Value = self._Place_Value(self._Height)
        if Left_Type == 'rel':
            Args['relx'] = Left_Value
        elif Left_Type == 'abs':
            Args['x'] = Left_Value
        if Top_Type == 'rel':
            Args['rely'] = Top_Value
        elif Top_Type == 'abs':
            Args['y'] = Top_Value
        if Width_Type == 'rel':
            Args['relwidth'] = Width_Value
        elif Width_Type == 'abs':
            Args['width'] = max(1, Width_Value)
        elif Left_Type == 'rel' and Right_Type == 'rel':
            Args['relwidth'] = max(0, 1 - Left_Value - Right_Value)
        if Height_Type == 'rel':
            Args['relheight'] = Height_Value
        elif Height_Type == 'abs':
            Args['height'] = max(1, Height_Value)
        elif Top_Type == 'rel' and Bottom_Type == 'rel':
            Args['relheight'] = max(0, 1 - Top_Value - Bottom_Value)
        return Args






    def _Flag(self, Value, Default=False):
        try:
            if isinstance(Value, str):
                Text = Value.strip().lower()
                if Text in ['true', '1', 'yes', 'on']:
                    return True
                if Text in ['false', '0', 'no', 'off']:
                    return False
            if Value in [None, '']:
                return bool(Default)
            return bool(Value)
        except Exception:
            return bool(Default)

    def _Remote_Session_Active(self):
        try:
            if bool(getattr(self, '_Is_Remote_Session', False)):
                return True
            Value = _Native_Remote_Session()
            self._Is_Remote_Session = Value
            return bool(Value)
        except Exception:
            return False

    def _Use_OffScreen_Rendering(self):
        try:
            if os.name == 'nt' and self._Remote_Session_Active():
                return self._Flag(getattr(self, '_Remote_OffScreen', True), True)
            return True
        except Exception:
            return True

    def _Use_Show_Window(self):
        try:
            if os.name == 'nt' and self._Remote_Session_Active():
                return self._Flag(getattr(self, '_Remote_Show_Window', False), False)
            return False
        except Exception:
            return False



    def _Report_Remote_Graphics_Status(self):
        return True

    def _Inner_Inset(self):
        try:
            Border = max(0, int(self._Number(self._Border_Size)))
            Padding = max(0, int(self._Number(self._Padding)))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(math.ceil(Radius * (1 - math.sqrt(0.5)))) if Radius > 0 else 0
            return max(0, Border + Padding + Corner)
        except Exception:
            return 0





    def _Add_Axes(self):
        try:
            if self._Renderer is None or self._Render_Window is None:
                return False
            self._Remove_Axes()
            if not self._Axis_Display:
                return False
            try:
                self._Render_Window.SetNumberOfLayers(3)
            except Exception:
                pass
            self._Axes_Renderer, self._Axes_Actor = self._Create_Axes_Renderer('Left')
            self._Object_Axes_Renderer, self._Object_Axes_Actor = self._Create_Axes_Renderer('Right')
            self._Update_Axes_Size()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Add_Axes -> {E}')
            return False

    def _Remove_Axes(self):
        try:
            for Renderer, Actor in [(getattr(self, '_Axes_Renderer', None), getattr(self, '_Axes_Actor', None)), (getattr(self, '_Object_Axes_Renderer', None), getattr(self, '_Object_Axes_Actor', None))]:
                if Renderer is not None and Actor is not None:
                    try:
                        Renderer.RemoveActor(Actor)
                    except Exception:
                        pass
                if self._Render_Window is not None and Renderer is not None:
                    try:
                        self._Render_Window.RemoveRenderer(Renderer)
                    except Exception:
                        pass
            if self._Renderer is not None and getattr(self, '_Axes_Actor', None) is not None:
                try:
                    self._Renderer.RemoveActor(self._Axes_Actor)
                except Exception:
                    pass
            self._Axes_Actor = None
            self._Axes_Renderer = None
            self._Object_Axes_Actor = None
            self._Object_Axes_Renderer = None
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Remove_Axes -> {E}')
            return False


    def _Create_Axes_Actor(self):
        try:
            Axes = Scene_Geometry.Axes()
            Axes.SetTotalLength(0.92, 0.92, 0.92)
            Axes.SetShaftTypeToCylinder()
            Axes.SetCylinderRadius(0.035)
            try:
                Axes.SetConeRadius(0.12)
            except Exception:
                pass
            try:
                Axes.SetSphereRadius(0.065)
            except Exception:
                pass
            Text_Size = max(8, int(self._Number(getattr(self, '_Axis_Text_Size', 12), 12)))
            for Each in [Axes.GetXAxisCaptionActor2D(), Axes.GetYAxisCaptionActor2D(), Axes.GetZAxisCaptionActor2D()]:
                try:
                    Each.SetWidth(0.12)
                    Each.SetHeight(0.12)
                except Exception:
                    pass
                try:
                    Property = Each.GetCaptionTextProperty()
                    Property.SetFontSize(Text_Size)
                    Property.BoldOn()
                    Property.ItalicOff()
                    Property.SetColor(*self._RGB(self._Foreground, '#e5e7eb'))
                except Exception:
                    pass
            return Axes
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Create_Axes_Actor -> {E}')
            return None

    def _Create_Axes_Renderer(self, Side):
        try:
            Renderer = Scene_Geometry.Renderer()
            try:
                Renderer.SetLayer(1)
            except Exception:
                pass
            try:
                Renderer.InteractiveOff()
            except Exception:
                pass
            try:
                Renderer.SetBackgroundAlpha(0.0)
            except Exception:
                pass
            try:
                Renderer.SetPreserveDepthBuffer(False)
            except Exception:
                pass
            Actor = self._Create_Axes_Actor()
            if Actor is not None:
                Renderer.AddActor(Actor)
            self._Render_Window.AddRenderer(Renderer)
            return Renderer, Actor
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Create_Axes_Renderer -> {E}')
            return None, None

    def _Axis_Rotation_Matrix(self, Actor):
        try:
            Source = Actor.GetMatrix()
            Matrix = Scene_Geometry.Matrix()
            Matrix.Identity()
            for Column in range(3):
                Length = 0.0
                for Row in range(3):
                    Value = float(Source.GetElement(Row, Column))
                    Length += Value * Value
                Length = math.sqrt(Length)
                if Length <= 0.000001:
                    Length = 1.0
                for Row in range(3):
                    Matrix.SetElement(Row, Column, float(Source.GetElement(Row, Column)) / Length)
            return Matrix
        except Exception:
            Matrix = Scene_Geometry.Matrix()
            Matrix.Identity()
            return Matrix

    def _Sync_Axes_Camera(self, Renderer):
        try:
            if Renderer is None or self._Renderer is None:
                return False
            Main_Camera = self._Renderer.GetActiveCamera()
            Camera = Renderer.GetActiveCamera()
            Position = np.asarray(Main_Camera.GetPosition(), dtype=np.float64)
            Focal = np.asarray(Main_Camera.GetFocalPoint(), dtype=np.float64)
            Direction = Position - Focal
            Length = max(float(np.linalg.norm(Direction)), 0.000001)
            Direction = Direction / Length
            Up = self._Safe_View_Up(Position.tolist(), Focal.tolist(), Main_Camera.GetViewUp())
            Camera.SetParallelProjection(True)
            Camera.SetPosition(float(Direction[0] * 4.0), float(Direction[1] * 4.0), float(Direction[2] * 4.0))
            Camera.SetFocalPoint(0.0, 0.0, 0.0)
            Camera.SetViewUp(float(Up[0]), float(Up[1]), float(Up[2]))
            Camera.SetParallelScale(1.02)
            Renderer.ResetCameraClippingRange()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Sync_Axes_Camera -> {E}')
            return False

    def _Update_Axes_Size(self):
        try:
            if not self._Axis_Display:
                return False
            if self._Axes_Renderer is None or self._Axes_Actor is None:
                return False
            Size, Width, Height = self._Axis_Viewport_Size()
            View_Width = min(0.45, Size / float(Width))
            View_Height = min(0.45, Size / float(Height))
            self._Axes_Renderer.SetViewport(0.0, 0.0, View_Width, View_Height)
            self._Sync_Axes_Camera(self._Axes_Renderer)
            if self._Object_Axes_Renderer is not None:
                self._Object_Axes_Renderer.SetViewport(1.0 - View_Width, 0.0, 1.0, View_Height)
                self._Sync_Axes_Camera(self._Object_Axes_Renderer)
            Visible = False
            if self._Object_Axes_Actor is not None and self._Object_Axes_Renderer is not None and bool(getattr(self, '_Axis_Object_Display', True)):
                Object = self._Objects.get(self._Selected_Object)
                if Object and Object.get('Actor') is not None and Object.get('Visible', True):
                    Actor = Object.get('Actor')
                    Visible = bool(Actor.GetVisibility())
                    self._Object_Axes_Actor.SetUserMatrix(self._Axis_Rotation_Matrix(Actor))
            if self._Object_Axes_Actor is not None:
                self._Object_Axes_Actor.SetVisibility(1 if Visible else 0)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Update_Axes_Size -> {E}')
            return False

    def _Build_Grid(self):
        try:
            if self._Renderer is None:
                return False
            if self._Grid_Actor is not None:
                self._Renderer.RemoveActor(self._Grid_Actor)
                self._Grid_Actor = None
            if not self._Grid:
                return False
            Size = float(self._Grid_Size)
            Points = Scene_Geometry.Points()
            Lines = Scene_Geometry.Cells()
            Index = 0
            for Value in range(int(-Size), int(Size) + 1):
                Points.InsertNextPoint(Value, -Size, 0)
                Points.InsertNextPoint(Value, Size, 0)
                Lines.InsertNextCell(2)
                Lines.InsertCellPoint(Index)
                Lines.InsertCellPoint(Index + 1)
                Index += 2
                Points.InsertNextPoint(-Size, Value, 0)
                Points.InsertNextPoint(Size, Value, 0)
                Lines.InsertNextCell(2)
                Lines.InsertCellPoint(Index)
                Lines.InsertCellPoint(Index + 1)
                Index += 2
            Data = Scene_Geometry.Poly()
            Data.SetPoints(Points)
            Data.SetLines(Lines)
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputData(Data)
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            Actor.GetProperty().SetColor(*self._RGB(self._Grid_Color, '#334155'))
            Actor.GetProperty().SetOpacity(0.35)
            self._Grid_Actor = Actor
            self._Renderer.AddActor(Actor)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Build_Grid -> {E}')
            return False

    def _Object_Id(self):
        Object_Id = self._Object_Id_Next
        self._Object_Id_Next += 1
        return Object_Id

    def _Normalize_Rotation(self, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Degrees=True):
        try:
            if Rotation is not None:
                RX, RY, RZ = Rotation[0], Rotation[1], Rotation[2]
            if not Degrees:
                RX, RY, RZ = math.degrees(float(RX)), math.degrees(float(RY)), math.degrees(float(RZ))
            return float(RX), float(RY), float(RZ)
        except Exception:
            return 0.0, 0.0, 0.0

    def _Normalize_Scale(self, Scale=None):
        try:
            if Scale is None:
                return [float(self._Model_Scale), float(self._Model_Scale), float(self._Model_Scale)]
            if isinstance(Scale, (list, tuple)):
                if len(Scale) >= 3:
                    return [float(Scale[0]), float(Scale[1]), float(Scale[2])]
                if len(Scale) == 1:
                    return [float(Scale[0]), float(Scale[0]), float(Scale[0])]
            return [float(Scale), float(Scale), float(Scale)]
        except Exception:
            return [1.0, 1.0, 1.0]

    def _Apply_Actor_Transform(self, Actor, X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True):
        try:
            RX, RY, RZ = self._Normalize_Rotation(RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Degrees=Degrees)
            SX, SY, SZ = self._Normalize_Scale(Scale)
            Actor.SetPosition(float(X), float(Y), float(Z))
            Actor.SetOrientation(RX, RY, RZ)
            Actor.SetScale(SX, SY, SZ)
            return {'X': float(X), 'Y': float(Y), 'Z': float(Z), 'RX': RX, 'RY': RY, 'RZ': RZ, 'SX': SX, 'SY': SY, 'SZ': SZ}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Actor_Transform -> {E}')
            return {'X': 0.0, 'Y': 0.0, 'Z': 0.0, 'RX': 0.0, 'RY': 0.0, 'RZ': 0.0, 'SX': 1.0, 'SY': 1.0, 'SZ': 1.0}

    def _Point_Size_Value(self, Value=None):
        try:
            Source = Value if Value not in [None, False, ''] else self._Point_Size
            Number = float(self._Number(Source, 1.0))
            Minimum = float(self._Number(getattr(self, '_Point_Size_Min', 1.0), 1.0))
            return max(Number, Minimum, 1.0)
        except Exception:
            return 1.0

    def _Set_Actor_Style(self, Actor, Color=None, Opacity=None, Wireframe=None, Line_Width=None, Edge_Color=None, Edge_Opacity=None):
        try:
            Color = self._Model_Color if Color is None else Color
            Opacity = self._Model_Opacity if Opacity is None else Opacity
            RGB = self._RGB(Color, '#e5e7eb')
            Edge_RGB = self._RGB(Edge_Color if Edge_Color is not None else Color, '#e5e7eb')
            Property = Actor.GetProperty()
            Property.SetColor(*RGB)
            Property.SetOpacity(float(Opacity))
            try:
                Property.SetEdgeColor(*Edge_RGB)
            except Exception:
                pass
            try:
                Property.SetAmbient(1.0)
                Property.SetDiffuse(0.0)
                Property.SetSpecular(0.0)
                Property.LightingOff()
            except Exception:
                pass
            try:
                Mapper = Actor.GetMapper()
                if Mapper is not None:
                    Mapper.ScalarVisibilityOff()
            except Exception:
                pass
            if Wireframe is None:
                Wireframe = self._Model_Wireframe
            if Wireframe:
                Property.SetRepresentationToWireframe()
            else:
                Property.SetRepresentationToSurface()
            if Line_Width not in [None, False, '']:
                try:
                    Property.SetLineWidth(float(Line_Width))
                except Exception:
                    pass
            if Edge_Opacity not in [None, False, '']:
                try:
                    Property.SetEdgeOpacity(float(Edge_Opacity))
                except Exception:
                    pass
            try:
                Back = Scene_Geometry.Property()
                Back.SetColor(*RGB)
                Back.SetOpacity(float(Opacity))
                Back.SetEdgeColor(*Edge_RGB)
                Back.SetAmbient(1.0)
                Back.SetDiffuse(0.0)
                Back.SetSpecular(0.0)
                Back.LightingOff()
                if Wireframe:
                    Back.SetRepresentationToWireframe()
                else:
                    Back.SetRepresentationToSurface()
                if Line_Width not in [None, False, '']:
                    Back.SetLineWidth(float(Line_Width))
                Actor.SetBackfaceProperty(Back)
            except Exception:
                pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Set_Actor_Style -> {E}')
            return False

    def _Register_Object(self, Actor, Type, Name=False, Data=None, Transform=None):
        try:
            if self._Renderer is None:
                return False
            Camera_State = self._Camera_Preserve_Start()
            Object_Id = self._Object_Id()
            self._Objects[Object_Id] = {'ID': Object_Id, 'Name': Name if Name else f'{Type}_{Object_Id}', 'Type': Type, 'Actor': Actor, 'Data': Data, 'Transform': Transform or {}, 'Visible': True}
            self._Renderer.AddActor(Actor)
            if Type == 'Point_Cloud':
                self._LOD_Register(Object_Id, Data.pop('_Prepared_Cloud', None), Data.pop('_Display_Point_Ids', None))
            self._Reset_Clipping_Range()
            if self._Auto_Camera:
                self.Reset_Camera(Render=False)
            else:
                self._Camera_Preserve_End(Camera_State)
            self._Render_Soon()
            if self._On_Change:
                self._On_Change(SimpleNamespace(value=Object_Id, sender=self, Object_Id=Object_Id, Type=Type))
            return Object_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Register_Object -> {E}')
            return False

    def _Camera_Preserve_Start(self):
        try:
            if bool(getattr(self, '_Auto_Camera', True)) or self._Renderer is None:
                return None
            return dict(self._Camera_Public())
        except Exception:
            return None

    def _Camera_Preserve_End(self, Camera_State=None, Render=False, Notify=False):
        try:
            if not isinstance(Camera_State, dict) or len(Camera_State) <= 0 or self._Renderer is None:
                return False
            Camera = self._Renderer.GetActiveCamera()
            if Camera is None:
                return False
            X = self._Number(Camera_State.get('Camera_X', Camera_State.get('X', 0.0)))
            Y = self._Number(Camera_State.get('Camera_Y', Camera_State.get('Y', 0.0)))
            Z = self._Number(Camera_State.get('Camera_Z', Camera_State.get('Z', 1.0)))
            Look_X = self._Number(Camera_State.get('Scene_X', Camera_State.get('Look_At_X', 0.0)))
            Look_Y = self._Number(Camera_State.get('Scene_Y', Camera_State.get('Look_At_Y', 0.0)))
            Look_Z = self._Number(Camera_State.get('Scene_Z', Camera_State.get('Look_At_Z', 0.0)))
            Up = self._Safe_View_Up([X, Y, Z], [Look_X, Look_Y, Look_Z], [Camera_State.get('Up_X', 0.0), Camera_State.get('Up_Y', 0.0), Camera_State.get('Up_Z', 1.0)])
            Camera.SetPosition(float(X), float(Y), float(Z))
            Camera.SetFocalPoint(float(Look_X), float(Look_Y), float(Look_Z))
            Camera.SetViewUp(float(Up[0]), float(Up[1]), float(Up[2]))
            Camera.ParallelProjectionOn()
            Size = self._Number(Camera_State.get('Orthographic_Size', self._Orthographic_Size or 0.0))
            if Size > 0:
                self._Orthographic_Size = Size
                Camera.SetParallelScale(float(Size) * 0.5)
            Camera.OrthogonalizeViewUp()
            self._Reset_Clipping_Range()
            self._Update_Axes_Size()
            if Render:
                self._Render_Soon()
            if Notify and self._On_Camera:
                self._On_Camera(SimpleNamespace(value=self._Camera_Public(), sender=self))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Preserve_End -> {E}')
            return False


    def _Render_Scheduled(self, Sequence=None):
        try:
            if Sequence is not None and Sequence != self._Render_Sequence:
                return False
            if not self._Render_Queued:
                return False
            self._Render_Queued = False
            self._Render_After = None
            if self._Destroyed:
                return False
            if self._Interaction_Mode is not None:
                self._Interaction_Render_Queued = True
                return self._Render_Interaction()
            return self._Render()
        except Exception:
            return False



    def _Bind_Interactor_Events(self):
        try:
            if self._Interactor is None:
                return False
            self._Remove_Interactor_Observers()
            Events = {
                'LeftButtonPressEvent': self._Handle_Left_Button_Down,
                'LeftButtonReleaseEvent': self._Handle_Button_Up,
                'RightButtonPressEvent': self._Handle_Right_Button_Down,
                'RightButtonReleaseEvent': self._Handle_Button_Up,
                'MouseMoveEvent': self._Handle_Mouse_Move,
                'MouseWheelForwardEvent': self._Handle_Wheel_Forward,
                'MouseWheelBackwardEvent': self._Handle_Wheel_Backward,
                'KeyPressEvent': self._Handle_Key,
            }
            for Event_Name, Function in Events.items():
                self._Scene_Observer_Tags.append(self._Interactor.AddObserver(Event_Name, Function, 1.0))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Bind_Interactor_Events -> {E}')
            return False

    def _Remove_Interactor_Observers(self):
        try:
            if self._Interactor is not None:
                for Tag in list(getattr(self, '_Scene_Observer_Tags', [])):
                    try:
                        self._Interactor.RemoveObserver(Tag)
                    except Exception:
                        pass
            self._Scene_Observer_Tags = []
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Remove_Interactor_Observers -> {E}')
            return False

    def _Mouse_Event_Widget(self, Widget=None):
        try:
            if Widget not in [None, False, '']:
                return Widget
            return self._GL_Widget if self._GL_Widget_Alive() else self._Content
        except Exception:
            return None

    def _Mouse_Capture_Start(self, Widget=None):
        try:
            Widget = self._Mouse_Event_Widget(Widget)
            if Widget is None:
                return False
            self._Mouse_Captured_Widget = Widget
            if hasattr(Widget, 'HasCapture') and hasattr(Widget, 'CaptureMouse') and not Widget.HasCapture():
                Widget.CaptureMouse()
            return True
        except Exception:
            return False

    def _Mouse_Capture_End(self):
        try:
            self._Point_Pick_Undo_Pending = False
            Widget = self._Mouse_Event_Widget(getattr(self, '_Mouse_Captured_Widget', None))
            self._Mouse_Captured_Widget = None
            if Widget is not None and hasattr(Widget, 'HasCapture') and hasattr(Widget, 'ReleaseMouse') and Widget.HasCapture():
                Widget.ReleaseMouse()
            return True
        except Exception:
            self._Mouse_Captured_Widget = None
            return False

    def _Mouse_Button_Down(self, Event=None):
        try:
            # Queued motion keeps its own button state even after a fast physical release.
            Source = getattr(Event, 'event', Event)
            if Source is not None and hasattr(Source, 'LeftIsDown') and hasattr(Source, 'RightIsDown'):
                return bool(Source.LeftIsDown() or Source.RightIsDown())
            State = UI.GetMouseState()
            return bool(State.LeftIsDown() or State.RightIsDown())
        except Exception:
            return True

    def _Mouse_Capture_Lost(self, Event=None):
        try:
            self._Point_Pick_Undo_Pending = False
            self._Mouse_Captured_Widget = None
            Mode = self._Interaction_Mode
            Object_Id = self._Manipulate_Start_Object_Id
            if Mode is not None:
                if Mode == 'Object_Arrow':
                    self._Shape_Arrows_Finish(int(self._Mouse_Last_X), int(self._Mouse_Last_Y), Surface_Mode=getattr(self, '_Interaction_Surface_Mode', True), Cancel=True)
                else:
                    self._Render_Interaction_Final(int(self._Mouse_Last_X), int(self._Mouse_Last_Y), Surface_Mode=getattr(self, '_Interaction_Surface_Mode', True))
                self._Interaction_Mode = None
                self._Manipulate_Start_Object_Id = None
                self._Mouse_Rotate_Pivot_Clear(Render=True)
                if Mode in ['Object_Move', 'Object_Rotate'] and Object_Id is not None:
                    self._Manipulate_Notify('Object_Manipulate_End', Object_Id)
            try:
                if Event is not None:
                    Event.Skip()
            except Exception:
                pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Mouse_Capture_Lost -> {E}')
            return False







    def _Make_Event(self, Name=None, Value=None, Data=None):
        try:
            return SimpleNamespace(name=Name, value=Value, data=Data, sender=self, Object_Id=Value)
        except Exception:
            return SimpleNamespace(name=Name, value=Value, data=Data, sender=self, Object_Id=Value)

    def _Manipulate_Target(self):
        try:
            Object_Id = self._Manipulate_Object_Id if self._Manipulate_Object_Id not in [False, None, '', 'None'] else self._Manipulate_Shape_Id
            if Object_Id in [False, None, '', 'None']:
                return None
            Object_Id = int(Object_Id)
            if Object_Id in self._Objects:
                return Object_Id
            return None
        except Exception:
            return None

    def _Manipulate_Notify(self, Name, Object_Id):
        try:
            Accepted = True
            if self._On_Change and Object_Id not in [False, None, '', 'None']:
                Camera_State = self._Camera_Preserve_Start() if str(Name) == 'Object_Manipulate_End' else None
                Accepted = self._On_Change(self._Make_Event(Name=Name, Value=Object_Id, Data=self.Object_Transform(Object_Id))) is not False
                if Camera_State is not None and self._Camera_Public() != Camera_State:
                    self._Camera_Preserve_End(Camera_State, Render=True, Notify=True)
            return Accepted
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Manipulate_Notify -> {E}')
            return False

    def _Manipulate_Start_Object(self, Object_Id):
        # Rejected UI edits must release input before any object geometry is changed.
        self._Select_Object(Object_Id)
        if self._Manipulate_Notify('Object_Manipulate_Start', Object_Id):
            return True
        self._Interaction_Mode = None
        self._Manipulate_Start_Object_Id = None
        self._Interaction_Stop()
        self._Mouse_Rotate_Pivot_Clear(Render=False)
        self._Mouse_Capture_End()
        return False

    def _Object_Display_Z(self, Object_Id):
        try:
            Object = self._Objects.get(Object_Id)
            Actor = Object.get('Actor') if Object else None
            if Actor is None:
                return self._Camera_Focal_Display_Z()
            Position = Actor.GetPosition()
            self._Renderer.SetWorldPoint(float(Position[0]), float(Position[1]), float(Position[2]), 1.0)
            self._Renderer.WorldToDisplay()
            return float(self._Renderer.GetDisplayPoint()[2])
        except Exception:
            return self._Camera_Focal_Display_Z()

    def _Manipulate_Move_Object(self, Object_Id, X1, Y1, X2, Y2):
        try:
            Z = self._Object_Display_Z(Object_Id)
            A = self._Display_To_World(X1, Y1, Z)
            B = self._Display_To_World(X2, Y2, Z)
            Scale = float(self._Number(getattr(self, '_Manipulate_Move_Scale', 1.0), 1.0))
            DX = (B[0] - A[0]) * Scale
            DY = (B[1] - A[1]) * Scale
            DZ = (B[2] - A[2]) * Scale
            self.Move_Object(Object_Id, DX=DX, DY=DY, DZ=DZ, Relative=True, Refresh=False)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Manipulate_Move_Object -> {E}')
            return False

    def _World_Point_From_Display(self, X, Y):
        Saved = []
        try:
            if self._Renderer is None:
                return None
            Picker = Scene_Geometry.Picker()
            Saved, Mapping = self._LOD_Pick_Begin(X, Y)
            Picked = Picker.Pick(int(X), int(Y), 0, self._Renderer)
            if Picked:
                Position = Picker.GetPickPosition()
                return [float(Position[0]), float(Position[1]), float(Position[2])]
            Z = self._Camera_Focal_Display_Z()
            self._Mouse_Pivot_Display_Z = Z
            return self._Display_To_World(int(X), int(Y), Z)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _World_Point_From_Display -> {E}')
            return None
        finally:
            self._LOD_Pick_End(Saved)

    def _Camera_Basis_Current(self):
        try:
            Camera = self._Renderer.GetActiveCamera()
            Position = np.asarray(Camera.GetPosition(), dtype=np.float64)
            Focal = np.asarray(Camera.GetFocalPoint(), dtype=np.float64)
            Up = np.asarray(Camera.GetViewUp(), dtype=np.float64)
            Forward = Focal - Position
            Forward_Length = max(float(np.linalg.norm(Forward)), 0.000001)
            Forward = Forward / Forward_Length
            Up_Length = max(float(np.linalg.norm(Up)), 0.000001)
            Up = Up / Up_Length
            Right = np.cross(Forward, Up)
            Right_Length = max(float(np.linalg.norm(Right)), 0.000001)
            Right = Right / Right_Length
            Up = np.cross(Right, Forward)
            Up_Length = max(float(np.linalg.norm(Up)), 0.000001)
            Up = Up / Up_Length
            return Forward.tolist(), Right.tolist(), Up.tolist()
        except Exception:
            return [0.0, 0.0, -1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]

    def _Rotate_Point_Around_Axis(self, Point, Center, Axis, Angle_Degrees):
        try:
            Angle = math.radians(float(Angle_Degrees))
            Axis_Array = np.asarray(Axis, dtype=np.float64).reshape(3)
            Axis_Length = max(float(np.linalg.norm(Axis_Array)), 0.000001)
            Axis_Array = Axis_Array / Axis_Length
            Point_Array = np.asarray(Point, dtype=np.float64).reshape(3)
            Center_Array = np.asarray(Center, dtype=np.float64).reshape(3)
            Value = Point_Array - Center_Array
            Cos_Value = math.cos(Angle)
            Sin_Value = math.sin(Angle)
            Rotated = Value * Cos_Value + np.cross(Axis_Array, Value) * Sin_Value + Axis_Array * float(np.dot(Axis_Array, Value)) * (1.0 - Cos_Value)
            Result = Center_Array + Rotated
            return [float(Result[0]), float(Result[1]), float(Result[2])]
        except Exception:
            return list(Point)

    def _Actor_Local_Center(self, Actor):
        try:
            Center = self._LOD_Local_Center(Actor)
            if Center is not None:
                return Center
            Mapper = Actor.GetMapper()
            Bounds = None
            if Mapper is not None:
                try:
                    Mapper.Update()
                except Exception:
                    pass
                try:
                    Data = Mapper.GetInput()
                    if Data is not None:
                        Bounds = Data.GetBounds()
                except Exception:
                    Bounds = None
            if Bounds is None:
                Bounds = Actor.GetBounds()
                Position = Actor.GetPosition()
                return [float((Bounds[0] + Bounds[1]) * 0.5) - float(Position[0]), float((Bounds[2] + Bounds[3]) * 0.5) - float(Position[1]), float((Bounds[4] + Bounds[5]) * 0.5) - float(Position[2])]
            return [float((Bounds[0] + Bounds[1]) * 0.5), float((Bounds[2] + Bounds[3]) * 0.5), float((Bounds[4] + Bounds[5]) * 0.5)]
        except Exception:
            return [0.0, 0.0, 0.0]

    def _Set_Actor_Rotation_Origin(self, Actor):
        try:
            Before = Actor.GetCenter()
            Center = self._Actor_Local_Center(Actor)
            Actor.SetOrigin(float(Center[0]), float(Center[1]), float(Center[2]))
            After = Actor.GetCenter()
            Position = Actor.GetPosition()
            Actor.SetPosition(float(Position[0]) + float(Before[0]) - float(After[0]), float(Position[1]) + float(Before[1]) - float(After[1]), float(Position[2]) + float(Before[2]) - float(After[2]))
            return True
        except Exception:
            return False

    def _Manipulate_Rotate_Object(self, Object_Id, DX, DY, Pivot=None):
        try:
            Object = self._Objects.get(Object_Id)
            Actor = Object.get('Actor') if Object else None
            if Actor is None:
                return False
            Scale = float(self._Number(getattr(self, '_Manipulate_Rotate_Scale', 0.25), 0.25))
            Forward, Right, Up = self._Camera_Basis_Current()
            Angle_Up = float(DX) * Scale
            Angle_Right = float(DY) * Scale
            self._Set_Actor_Rotation_Origin(Actor)
            if abs(Angle_Up) > 0.000001:
                Actor.RotateWXYZ(Angle_Up, float(Up[0]), float(Up[1]), float(Up[2]))
            if abs(Angle_Right) > 0.000001:
                Actor.RotateWXYZ(Angle_Right, float(Right[0]), float(Right[1]), float(Right[2]))
            Transform = Object.get('Transform', {}) if isinstance(Object.get('Transform', {}), dict) else {}
            Position = Actor.GetPosition()
            Orientation = Actor.GetOrientation()
            Transform['X'] = float(Position[0])
            Transform['Y'] = float(Position[1])
            Transform['Z'] = float(Position[2])
            Transform['RX'] = float(Orientation[0])
            Transform['RY'] = float(Orientation[1])
            Transform['RZ'] = float(Orientation[2])
            Object['Transform'] = Transform
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Manipulate_Rotate_Object -> {E}')
            return False

    def _Handle_Surface_Left_Button_Down(self, Event):
        try:
            self._Point_Pick_Undo_Pending = False
            self.Focus()
            self._Mouse_Capture_Start(getattr(Event, 'widget', None))
            if self._Shape_Arrows_Begin(int(Event.x), int(Event.y), Surface_Mode=True):
                return 'break'
            Ctrl_Down = self._Surface_Control_Down(Event)
            Object_Id = self._Manipulate_Target() if Ctrl_Down else None
            self._Interaction_Mode = 'Object_Move' if Object_Id is not None else 'Pan'
            self._Manipulate_Start_Object_Id = Object_Id
            self._Mouse_Start_X = int(Event.x)
            self._Mouse_Start_Y = int(Event.y)
            self._Mouse_Last_X = int(Event.x)
            self._Mouse_Last_Y = int(Event.y)
            self._Mouse_Moved = False
            if Object_Id is not None:
                self._Manipulate_Start_Object(Object_Id)
            return 'break'
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Left_Button_Down -> {E}')
            return 'break'

    def _Handle_Surface_Right_Button_Down(self, Event):
        try:
            self._Point_Pick_Undo_Pending = False
            if self.Cancel_Shape_Arrow_Drag():
                return 'break'
            self.Focus()
            self._Mouse_Capture_Start(getattr(Event, 'widget', None))
            Ctrl_Down = self._Surface_Control_Down(Event)
            Shift_Down = self._Surface_Shift_Down(Event)
            self._Point_Pick_Undo_Pending = self._Point_Pick_Active() and not self._Navigation_Pivot_Pick_Active() and not Ctrl_Down and not Shift_Down
            Object_Id = self._Manipulate_Target() if Ctrl_Down and not Shift_Down else None
            self._Interaction_Mode = 'Fine_Roll' if Ctrl_Down and Shift_Down else 'Roll' if Shift_Down else 'Object_Rotate' if Object_Id is not None else 'Rotate'
            self._Manipulate_Start_Object_Id = Object_Id
            self._Mouse_Start_X = int(Event.x)
            self._Mouse_Start_Y = int(Event.y)
            self._Mouse_Last_X = int(Event.x)
            self._Mouse_Last_Y = int(Event.y)
            self._Mouse_Moved = False
            if self._Interaction_Mode == 'Rotate':
                self._Mouse_Rotate_Pivot_Start(int(Event.x), self._Surface_To_GL_Y(Event.y))
            else:
                self._Mouse_Rotate_Pivot_Clear(Render=False)
            if Object_Id is not None:
                self._Manipulate_Start_Object(Object_Id)
            return 'break'
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Right_Button_Down -> {E}')
            return 'break'

    def _Handle_Surface_Button_Up(self, Event):
        try:
            Mode = self._Interaction_Mode
            Object_Id = self._Manipulate_Start_Object_Id
            if Mode == 'Object_Arrow':
                self._Shape_Arrows_Finish(int(Event.x), int(Event.y), Surface_Mode=True)
                return 'break'
            if Mode is not None:
                self._Render_Interaction_Final(int(Event.x), int(Event.y), Surface_Mode=True)
            Moved = bool(self._Mouse_Moved)
            self._Interaction_Mode = None
            self._Manipulate_Start_Object_Id = None
            self._Mouse_Rotate_Pivot_Clear(Render=True)
            self._Point_Pick_Right_Release(Mode, getattr(Event, 'num', None) == 3 and not self._Surface_Control_Down(Event) and not self._Surface_Shift_Down(Event))
            if Mode == 'Pan' and not Moved:
                if self._Navigation_Pivot_Pick_Active():
                    self._Navigation_Pivot_Click(int(Event.x), self._Surface_To_GL_Y(Event.y))
                elif self._Point_Pick_Active():
                    self._Point_Pick_Click(int(Event.x), self._Surface_To_GL_Y(Event.y))
                else:
                    self._Pick_Object(int(Event.x), self._Surface_To_GL_Y(Event.y))
            if Mode in ['Object_Move', 'Object_Rotate'] and Object_Id is not None:
                self._Manipulate_Notify('Object_Manipulate_End', Object_Id)
            self._Mouse_Capture_End()
            return 'break'
        except Exception as E:
            self._Mouse_Capture_End()
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Button_Up -> {E}')
            return 'break'

    def _Handle_Surface_Mouse_Move(self, Event):
        try:
            if self._Renderer is None:
                return 'break'
            if self._Interaction_Mode is None:
                self._Shape_Arrows_Hover_Move(int(Event.x), self._Surface_To_GL_Y(Event.y))
                return 'break'
            if not self._Mouse_Button_Down(Event):
                self._Mouse_Capture_Lost(getattr(Event, 'event', None))
                return 'break'
            self._Queue_Interaction_Mouse(int(Event.x), int(Event.y))
            return 'break'
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Mouse_Move -> {E}')
            return 'break'

    def _Handle_Surface_Wheel(self, Event):
        try:
            Native_Event = getattr(Event, 'event', None)
            Rotation = _Wheel_Rotation(Native_Event) if Native_Event is not None else float(getattr(Event, 'delta', 0)) / 120.0
            if Rotation != 0:
                self._Camera_Zoom(math.pow(self._Wheel_Zoom_Factor(Event), Rotation))
            return 'break'
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Wheel -> {E}')
            return 'break'

    def _Handle_Surface_Wheel_Up(self, Event):
        try:
            self._Camera_Zoom(self._Wheel_Zoom_Factor(Event))
            return 'break'
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Wheel_Up -> {E}')
            return 'break'

    def _Handle_Surface_Wheel_Down(self, Event):
        try:
            self._Camera_Zoom(1.0 / self._Wheel_Zoom_Factor(Event))
            return 'break'
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Wheel_Down -> {E}')
            return 'break'

    def _Wheel_Zoom_Factor(self, Event=None):
        try:
            Factor = 1.12
            Ctrl = self._Wheel_Control_Down(Event)
            return math.pow(Factor, 1.0 / 10.0) if Ctrl else Factor
        except Exception:
            return 1.12

    def _Wheel_Control_Down(self, Event=None):
        try:
            if Event is not None and hasattr(Event, 'GetControlKey'):
                return bool(Event.GetControlKey())
            return self._Surface_Control_Down(Event)
        except Exception:
            return False

    def _Handle_Surface_Key(self, Event):
        try:
            Key = str(getattr(Event, 'keysym', '')).lower()
            if Key == 'escape' and self.Cancel_Shape_Arrow_Drag():
                return 'break'
            if Key == 'escape' and self._Navigation_Pivot_Pick_Active():
                self.Navigation_Pivot_Clear()
                return 'break'
            if Key in ['delete', 'backspace'] and self._Point_Pick_Active():
                self.Point_Pick_Undo()
                return 'break'
            if Key == 'escape' and self._Point_Pick_Active():
                self.Point_Pick_Stop(Clear=True)
                return 'break'
            if Key in ['delete', 'backspace'] and self._Selected_Object is not None:
                self.Delete_Object(self._Selected_Object)
                return 'break'
            if Key == 'r':
                self.Reset_Camera()
                return 'break'
            # Leave unhandled shortcuts such as Alt+F4 to the containing window.
            if getattr(Event, 'event', None) is not None:
                Event.event.Skip()
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Surface_Key -> {E}')
            return 'break'

    def _Abort_Event(self, Interactor=None):
        try:
            if Interactor is not None and hasattr(Interactor, 'AbortFlagOn'):
                Interactor.AbortFlagOn()
            return 1
        except Exception:
            return 1

    def _Handle_Left_Button_Down(self, Interactor, Event_Name):
        try:
            self._Point_Pick_Undo_Pending = False
            self.Focus()
            self._Mouse_Capture_Start()
            X, Y = Interactor.GetEventPosition()
            if self._Shape_Arrows_Begin(int(X), int(Y), Surface_Mode=False):
                return self._Abort_Event(Interactor)
            Ctrl = False
            try:
                Ctrl = bool(Interactor.GetControlKey())
            except Exception:
                Ctrl = False
            Object_Id = self._Manipulate_Target() if Ctrl else None
            self._Interaction_Mode = 'Object_Move' if Object_Id is not None else 'Pan'
            self._Manipulate_Start_Object_Id = Object_Id
            self._Mouse_Start_X = int(X)
            self._Mouse_Start_Y = int(Y)
            self._Mouse_Last_X = int(X)
            self._Mouse_Last_Y = int(Y)
            self._Mouse_Moved = False
            if Object_Id is not None:
                self._Manipulate_Start_Object(Object_Id)
            return self._Abort_Event(Interactor)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Left_Button_Down -> {E}')
            return self._Abort_Event(Interactor)

    def _Handle_Right_Button_Down(self, Interactor, Event_Name):
        try:
            self._Point_Pick_Undo_Pending = False
            if self.Cancel_Shape_Arrow_Drag():
                return self._Abort_Event(Interactor)
            self.Focus()
            self._Mouse_Capture_Start()
            X, Y = Interactor.GetEventPosition()
            Shift = False
            Ctrl = False
            try:
                Shift = bool(Interactor.GetShiftKey())
            except Exception:
                Shift = False
            try:
                Ctrl = bool(Interactor.GetControlKey())
            except Exception:
                Ctrl = False
            Object_Id = self._Manipulate_Target() if Ctrl and not Shift else None
            self._Point_Pick_Undo_Pending = self._Point_Pick_Active() and not self._Navigation_Pivot_Pick_Active() and not Ctrl and not Shift
            self._Interaction_Mode = 'Fine_Roll' if Ctrl and Shift else 'Roll' if Shift else 'Object_Rotate' if Object_Id is not None else 'Rotate'
            self._Manipulate_Start_Object_Id = Object_Id
            self._Mouse_Start_X = int(X)
            self._Mouse_Start_Y = int(Y)
            self._Mouse_Last_X = int(X)
            self._Mouse_Last_Y = int(Y)
            self._Mouse_Moved = False
            if self._Interaction_Mode == 'Rotate':
                self._Mouse_Rotate_Pivot_Start(int(X), int(Y))
            else:
                self._Mouse_Rotate_Pivot_Clear(Render=False)
            if Object_Id is not None:
                self._Manipulate_Start_Object(Object_Id)
            return self._Abort_Event(Interactor)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Right_Button_Down -> {E}')
            return self._Abort_Event(Interactor)

    def _Handle_Button_Up(self, Interactor, Event_Name):
        try:
            Mode = self._Interaction_Mode
            X, Y = Interactor.GetEventPosition()
            Object_Id = self._Manipulate_Start_Object_Id
            if Mode == 'Object_Arrow':
                self._Shape_Arrows_Finish(int(X), int(Y), Surface_Mode=False)
                return self._Abort_Event(Interactor)
            if Mode is not None:
                self._Render_Interaction_Final(int(X), int(Y), Surface_Mode=False)
            Moved = bool(self._Mouse_Moved)
            self._Interaction_Mode = None
            self._Manipulate_Start_Object_Id = None
            self._Mouse_Rotate_Pivot_Clear(Render=True)
            self._Point_Pick_Right_Release(Mode, Event_Name == 'RightButtonReleaseEvent' and not Interactor.GetControlKey() and not Interactor.GetShiftKey())
            if Mode == 'Pan' and not Moved:
                if self._Navigation_Pivot_Pick_Active():
                    self._Navigation_Pivot_Click(X, Y)
                elif self._Point_Pick_Active():
                    self._Point_Pick_Click(X, Y)
                else:
                    self._Pick_Object(X, Y)
            if Mode in ['Object_Move', 'Object_Rotate'] and Object_Id is not None:
                self._Manipulate_Notify('Object_Manipulate_End', Object_Id)
            self._Mouse_Capture_End()
            return self._Abort_Event(Interactor)
        except Exception as E:
            self._Mouse_Capture_End()
            self._GUI.Error(f'{self._Type} -> _Handle_Button_Up -> {E}')
            return self._Abort_Event(Interactor)

    def _Handle_Mouse_Move(self, Interactor, Event_Name):
        try:
            if self._Renderer is None:
                return self._Abort_Event(Interactor)
            if self._Interaction_Mode is None:
                X, Y = Interactor.GetEventPosition()
                self._Shape_Arrows_Hover_Move(int(X), int(Y))
                return self._Abort_Event(Interactor)
            if not self._Mouse_Button_Down():
                self._Mouse_Capture_Lost()
                return self._Abort_Event(Interactor)
            X, Y = Interactor.GetEventPosition()
            self._Queue_Interaction_Mouse(int(X), int(Y), Surface_Mode=False)
            return self._Abort_Event(Interactor)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Mouse_Move -> {E}')
            return self._Abort_Event(Interactor)

    def _Handle_Wheel_Forward(self, Interactor, Event_Name):
        try:
            self._Camera_Zoom(self._Wheel_Zoom_Factor(Interactor))
            return self._Abort_Event(Interactor)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Wheel_Forward -> {E}')
            return self._Abort_Event(Interactor)

    def _Handle_Wheel_Backward(self, Interactor, Event_Name):
        try:
            self._Camera_Zoom(1.0 / self._Wheel_Zoom_Factor(Interactor))
            return self._Abort_Event(Interactor)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Wheel_Backward -> {E}')
            return self._Abort_Event(Interactor)

    def _Render_Now(self, Clip=True, Notify=True):
        try:
            if self._Destroyed:
                return False
            self._Wx_Cancel_Timer(self._Render_After)
            self._Render_After = None
            self._Render_Sequence += 1
            self._Render_Queued = False
            self._Interaction_Render_Queued = False
            self._Render(Clip=Clip)
            if Notify and self._On_Camera:
                self._On_Camera(SimpleNamespace(value=self.Camera(), sender=self))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render_Now -> {E}')
            return False

    def _Visible_Bounds(self):
        try:
            if self._Renderer is None:
                return None
            self._LOD_Sync_Bounds()
            Bounds = self._Renderer.ComputeVisiblePropBounds()
            if Bounds is None or len(Bounds) < 6:
                return None
            Values = [float(Item) for Item in Bounds[:6]]
            if not all(np.isfinite(Values)):
                return None
            if Values[0] > Values[1] or Values[2] > Values[3] or Values[4] > Values[5]:
                return None
            if Values[0] == Values[1] and Values[2] == Values[3] and Values[4] == Values[5]:
                return None
            return Values
        except Exception:
            return None

    def _Reset_Clipping_Range(self):
        try:
            if self._Renderer is None:
                return False
            Camera = self._Renderer.GetActiveCamera()
            if Camera is None:
                return False
            Camera.ParallelProjectionOn()
            Bounds = self._Visible_Bounds()
            if Bounds is None:
                Camera.SetClippingRange(0.001, 1000000.0)
                return True
            Corners = []
            for X_Value in [Bounds[0], Bounds[1]]:
                for Y_Value in [Bounds[2], Bounds[3]]:
                    for Z_Value in [Bounds[4], Bounds[5]]:
                        Corners.append([X_Value, Y_Value, Z_Value])
            Corners = np.asarray(Corners, dtype=np.float64)
            Minimum = np.asarray([Bounds[0], Bounds[2], Bounds[4]], dtype=np.float64)
            Maximum = np.asarray([Bounds[1], Bounds[3], Bounds[5]], dtype=np.float64)
            Diagonal = max(float(np.linalg.norm(Maximum - Minimum)), 0.001)
            Position = np.asarray(Camera.GetPosition(), dtype=np.float64)
            Focal = np.asarray(Camera.GetFocalPoint(), dtype=np.float64)
            Forward = Focal - Position
            Distance = float(np.linalg.norm(Forward))
            if Distance <= 0.000001:
                Forward = np.asarray([0.0, 0.0, -1.0], dtype=np.float64)
                Distance = 1.0
            else:
                Forward = Forward / Distance
            Depths_From_Focal = np.dot(Corners - Focal, Forward)
            Depth_Extent = max(float(np.max(np.abs(Depths_From_Focal))), 0.001)
            Padding = max(Diagonal * 0.10, Depth_Extent * 0.25, 1.0)
            Required_Distance = max(Depth_Extent + Padding, Diagonal * 0.60, 1.0)
            if Distance < Required_Distance:
                Position = Focal - Forward * Required_Distance
                Camera.SetPosition(float(Position[0]), float(Position[1]), float(Position[2]))
                Distance = Required_Distance
            Near = max(0.001, Distance - Depth_Extent - Padding)
            Far = max(Near + 1.0, Distance + Depth_Extent + Padding)
            Camera.SetClippingRange(float(Near), float(Far))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Reset_Clipping_Range -> {E}')
            return False

    def _Queue_Interaction_Mouse(self, X, Y, Surface_Mode=True):
        try:
            if self._Point_Pick_Undo_Pending:
                Scale = self._Wx_Content_Scale() if Surface_Mode else 1.0
                if abs(int(X) - self._Mouse_Start_X) + abs(int(Y) - self._Mouse_Start_Y) > 3 * Scale:
                    self._Mouse_Moved = True
            self._Interaction_Pending_X = int(X)
            self._Interaction_Pending_Y = int(Y)
            self._Interaction_Surface_Mode = bool(Surface_Mode)
            self._Interaction_Event_Pending = True
            return self._Render_Interaction()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Queue_Interaction_Mouse -> {E}')
            return False

    def _Interaction_Interval(self):
        try:
            FPS = max(8.0, min(60.0, float(self._Number(getattr(self, '_Interaction_FPS', 30), 30))))
            return 1.0 / FPS
        except Exception:
            return 1.0 / 30.0

    def _Interaction_Pixel_Step_Value(self):
        try:
            return max(1, int(self._Number(getattr(self, '_Interaction_Pixel_Step', 4), 4)))
        except Exception:
            return 4

    def _Interaction_Point_Reduce_Value(self):
        try:
            return 1
        except Exception:
            return 1

    def _Interaction_Point_Reduce_Mode(self):
        try:
            return False
        except Exception:
            return False

    def _Point_Cloud_Poly_Data(self, Points, Colors=None):
        try:
            Data = np.ascontiguousarray(np.asarray(Points, dtype=np.float32).reshape((-1, 3)), dtype=np.float32)
            Count = int(Data.shape[0])
            GL_Points = Scene_Geometry.Points()
            GL_Points.SetData(_Array_From_Numpy(Data, deep=True))
            Offsets = np.arange(0, Count + 1, 1, dtype=np.int64)
            Connectivity = np.arange(0, Count, 1, dtype=np.int64)
            Cells = Scene_Geometry.Cells()
            Cells.SetData(_Array_From_Numpy(Offsets, deep=True), _Array_From_Numpy(Connectivity, deep=True))
            Poly = Scene_Geometry.Poly()
            Poly.SetPoints(GL_Points)
            Poly.SetVerts(Cells)
            if Colors is not None:
                Color_Data = np.asarray(Colors)
                if Color_Data.size > 0 and Color_Data.max() <= 1.0:
                    Color_Data = Color_Data * 255.0
                Color_Data = np.asarray(np.clip(Color_Data[:, :3], 0, 255), dtype=np.uint8)
                Color_Array = _Array_From_Numpy(Color_Data, deep=True, array_type=Scene_Geometry.Unsigned_Char)
                Color_Array.SetName('Colors')
                Color_Array.SetNumberOfComponents(3)
                Poly.GetPointData().SetScalars(Color_Array)
            return Poly
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Cloud_Poly_Data -> {E}')
            return None

    def _Interaction_Point_Reduce_Start(self):
        try:
            if getattr(self, '_Interaction_Point_Reduce_Active', False):
                return self._Interaction_Point_Reduce_Stop()
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Interaction_Point_Reduce_Start -> {E}')
            return False

    def _Interaction_Point_Reduce_Stop(self):
        try:
            Changed = False
            for Object_Id, Object in list(self._Objects.items()):
                Full_Data = Object.pop('_Interaction_Full_Input', None)
                if Full_Data is None:
                    continue
                Actor = Object.get('Actor')
                Mapper = Actor.GetMapper() if Actor is not None else None
                if Mapper is None:
                    continue
                Mapper.SetInputData(Full_Data)
                Mapper.Update()
                Changed = True
            self._Interaction_Point_Reduce_Active = False
            return Changed
        except Exception as E:
            self._Interaction_Point_Reduce_Active = False
            self._GUI.Error(f'{self._Type} -> _Interaction_Point_Reduce_Stop -> {E}')
            return False

    def _Process_Interaction_Mouse(self, Force=False):
        try:
            if not getattr(self, '_Interaction_Event_Pending', False):
                return False
            if self._Interaction_Mode is None or self._Renderer is None:
                self._Interaction_Event_Pending = False
                return False
            X = int(getattr(self, '_Interaction_Pending_X', self._Mouse_Last_X))
            Y = int(getattr(self, '_Interaction_Pending_Y', self._Mouse_Last_Y))
            Surface_Mode = bool(getattr(self, '_Interaction_Surface_Mode', True))
            self._Interaction_Event_Pending = False
            DX = X - int(self._Mouse_Last_X)
            DY = Y - int(self._Mouse_Last_Y)
            Scale = self._Wx_Content_Scale() if Surface_Mode else 1.0
            Total_DX = X - int(self._Mouse_Start_X)
            Total_DY = Y - int(self._Mouse_Start_Y)
            if abs(Total_DX) + abs(Total_DY) > 3 * Scale:
                self._Mouse_Moved = True
            if self._Point_Pick_Undo_Pending and not self._Mouse_Moved:
                return False
            if DX == 0 and DY == 0:
                return False
            if not Force and abs(DX) + abs(DY) < self._Interaction_Pixel_Step_Value() * Scale:
                return False
            Mode = self._Interaction_Mode
            if Mode in ['Rotate', 'Roll', 'Fine_Roll', 'Object_Rotate']:
                self._Interaction_Point_Reduce_Start()
            Last_Y = self._Surface_To_GL_Y(self._Mouse_Last_Y) if Surface_Mode else int(self._Mouse_Last_Y)
            Current_Y = self._Surface_To_GL_Y(Y) if Surface_Mode else Y
            if Mode == 'Pan':
                self._Camera_Pan(int(self._Mouse_Last_X), Last_Y, X, Current_Y)
            elif Mode == 'Rotate':
                self._Camera_Rotate(DX / Scale, DY / Scale, Pivot=getattr(self, '_Mouse_Pivot_Point', None))
            elif Mode == 'Roll':
                self._Camera_Roll(DX / Scale, DY / Scale)
            elif Mode == 'Fine_Roll':
                self._Camera_Roll(DX / Scale, DY / Scale, Scale_Multiplier=0.1)
            elif Mode == 'Object_Move' and self._Manipulate_Start_Object_Id is not None:
                self._Manipulate_Move_Object(self._Manipulate_Start_Object_Id, int(self._Mouse_Last_X), Last_Y, X, Current_Y)
            elif Mode == 'Object_Rotate' and self._Manipulate_Start_Object_Id is not None:
                self._Manipulate_Rotate_Object(self._Manipulate_Start_Object_Id, DX / Scale, DY / Scale, Pivot=getattr(self, '_Mouse_Pivot_Point', None))
            elif Mode == 'Object_Arrow':
                self._Shape_Arrows_Move(X, Current_Y)
            self._Mouse_Last_X = X
            self._Mouse_Last_Y = Y
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Process_Interaction_Mouse -> {E}')
            return False

    def _Interaction_Tick(self):
        try:
            self._Interaction_Timer_Active = False
            self._Interaction_Timer_After = None
            if self._Destroyed or self._Interaction_Mode is None:
                self._Interaction_Event_Pending = False
                self._Interaction_Render_Queued = False
                return False
            if time.perf_counter() < self._Interaction_Render_Last + self._Interaction_Interval():
                return self._Render_Interaction()
            Render_Queued = self._Interaction_Render_Queued
            self._Interaction_Render_Queued = False
            Changed = self._Process_Interaction_Mouse()
            if Changed or Render_Queued:
                self._Interaction_Render_Last = time.perf_counter()
                self._Render_Now(Clip=True, Notify=False)
            if self._Interaction_Event_Pending or self._Interaction_Render_Queued:
                self._Render_Interaction()
            return True
        except Exception as E:
            self._Interaction_Timer_Active = False
            self._Interaction_Timer_After = None
            self._GUI.Error(f'{self._Type} -> _Interaction_Tick -> {E}')
            return False

    def _Render_Interaction(self):
        try:
            if self._Destroyed:
                return False
            if not getattr(self, '_Interaction_Timer_Active', False) and self._Frame is not None:
                Delay = max(1, int(math.ceil(max(0.0, self._Interaction_Render_Last + self._Interaction_Interval() - time.perf_counter()) * 1000.0)))
                self._Interaction_Timer_Active = True
                self._Interaction_Timer_After = self._Frame.after(Delay, self._Interaction_Tick)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render_Interaction -> {E}')
            return False

    def _Render_Interaction_Scheduled(self):
        try:
            return self._Interaction_Tick()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render_Interaction_Scheduled -> {E}')
            return False

    def _Interaction_Stop(self):
        if self._Interaction_Timer_After is not None and self._Frame is not None:
            try:
                self._Frame.after_cancel(self._Interaction_Timer_After)
            except Exception:
                pass
        self._Interaction_Timer_Active = False
        self._Interaction_Timer_After = None
        self._Interaction_Event_Pending = False
        self._Interaction_Render_Queued = False
        return True

    def _Render_Interaction_Final(self, X=None, Y=None, Surface_Mode=True, Render=True):
        try:
            self._Interaction_Stop()
            if X not in [None, ''] and Y not in [None, '']:
                self._Interaction_Pending_X = int(X)
                self._Interaction_Pending_Y = int(Y)
                self._Interaction_Surface_Mode = bool(Surface_Mode)
                self._Interaction_Event_Pending = True
            self._Process_Interaction_Mouse(Force=True)
            self._Interaction_Point_Reduce_Stop()
            self._Interaction_Event_Pending = False
            self._Interaction_Render_Last = time.perf_counter()
            return self._Render_Now(Clip=True, Notify=True) if Render else True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render_Interaction_Final -> {E}')
            return False

    def _Camera_Focal_Display_Z(self):
        try:
            if self._Renderer is None:
                return 0.5
            Camera = self._Renderer.GetActiveCamera()
            Focal = Camera.GetFocalPoint()
            self._Renderer.SetWorldPoint(float(Focal[0]), float(Focal[1]), float(Focal[2]), 1.0)
            self._Renderer.WorldToDisplay()
            Display = self._Renderer.GetDisplayPoint()
            return float(Display[2])
        except Exception:
            return 0.5

    def _Display_To_World(self, X, Y, Z):
        try:
            if self._Renderer is None:
                return [0.0, 0.0, 0.0]
            self._Renderer.SetDisplayPoint(float(X), float(Y), float(Z))
            self._Renderer.DisplayToWorld()
            World = self._Renderer.GetWorldPoint()
            W = float(World[3]) if len(World) > 3 else 1.0
            if abs(W) <= 0.000001:
                W = 1.0
            return [float(World[0]) / W, float(World[1]) / W, float(World[2]) / W]
        except Exception:
            return [0.0, 0.0, 0.0]

    def _Camera_Pan(self, X1, Y1, X2, Y2):
        try:
            Camera = self._Renderer.GetActiveCamera()
            Z = self._Camera_Focal_Display_Z()
            A = self._Display_To_World(X1, Y1, Z)
            B = self._Display_To_World(X2, Y2, Z)
            Delta = [A[0] - B[0], A[1] - B[1], A[2] - B[2]]
            Position = Camera.GetPosition()
            Focal = Camera.GetFocalPoint()
            Camera.SetPosition(Position[0] + Delta[0], Position[1] + Delta[1], Position[2] + Delta[2])
            Camera.SetFocalPoint(Focal[0] + Delta[0], Focal[1] + Delta[1], Focal[2] + Delta[2])
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Pan -> {E}')
            return False

    def _Interaction_Rotate_Scale_Value(self):
        try:
            return max(0.01, min(2.0, float(self._Number(getattr(self, '_Interaction_Rotate_Scale', 0.18), 0.18))))
        except Exception:
            return 0.18

    def _Interaction_Roll_Scale_Value(self):
        try:
            return max(0.01, min(2.0, float(self._Number(getattr(self, '_Interaction_Roll_Scale', 0.22), 0.22))))
        except Exception:
            return 0.22

    def _Camera_Rotate(self, DX, DY, Pivot=None):
        try:
            Pivot_Point = self._Camera_Rotate_Pivot_Center(Pivot)
            if Pivot_Point is not None:
                if self._Mouse_Rotate_Pivot_Active(Pivot_Point):
                    return self._Camera_Rotate_Around_Mouse_Pivot(DX, DY, Pivot_Point)
                return self._Camera_Rotate_Around_Pivot(DX, DY, Pivot_Point)
            return self._Camera_Rotate_Standard(DX, DY)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Rotate -> {E}')
            return False

    def _Camera_Rotate_Standard(self, DX, DY):
        try:
            Camera = self._Renderer.GetActiveCamera()
            Scale = self._Interaction_Rotate_Scale_Value()
            Camera.Azimuth(float(-DX) * Scale)
            Camera.Elevation(float(DY) * Scale)
            Camera.OrthogonalizeViewUp()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Rotate_Standard -> {E}')
            return False

    def _Camera_Rotate_Pivot_Center(self, Pivot=None):
        try:
            Point = self._Navigation_Pivot_Center(getattr(self, '_Navigation_Pivot_Point', None))
            if Point is not None:
                return Point
            return self._Navigation_Pivot_Center(Pivot)
        except Exception:
            return None

    def _Camera_Rotate_Around_Mouse_Pivot(self, DX, DY, Pivot):
        try:
            Target_X = getattr(self, '_Mouse_Pivot_Display_X', None)
            Target_Y = getattr(self, '_Mouse_Pivot_Display_Y', None)
            if Target_X in [None, False, ''] or Target_Y in [None, False, '']:
                return self._Camera_Rotate_Around_Pivot(DX, DY, Pivot)
            self._Camera_Rotate_Standard(DX, DY)
            Current = self._World_To_Display_Point(Pivot)
            if Current is None:
                return True
            self._Camera_Pan(float(Current[0]), float(Current[1]), float(Target_X), float(Target_Y))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Rotate_Around_Mouse_Pivot -> {E}')
            return False

    def _Camera_Rotate_Around_Pivot(self, DX, DY, Pivot):
        try:
            Camera = self._Renderer.GetActiveCamera()
            Scale = self._Interaction_Rotate_Scale_Value()
            Center = [float(Pivot[0]), float(Pivot[1]), float(Pivot[2])]
            Position = [float(Value) for Value in Camera.GetPosition()]
            Focal = [float(Value) for Value in Camera.GetFocalPoint()]
            Up_Vector = [float(Value) for Value in Camera.GetViewUp()]
            Angle_Up = float(-DX) * Scale
            Angle_Right = float(DY) * Scale
            Forward, Right, Up = self._Camera_Basis_Current()
            if abs(Angle_Up) > 0.000001:
                Position = self._Rotate_Point_Around_Axis(Position, Center, Up, Angle_Up)
                Focal = self._Rotate_Point_Around_Axis(Focal, Center, Up, Angle_Up)
                Up_Vector = self._Rotate_Point_Around_Axis(Up_Vector, [0.0, 0.0, 0.0], Up, Angle_Up)
                Camera.SetPosition(float(Position[0]), float(Position[1]), float(Position[2]))
                Camera.SetFocalPoint(float(Focal[0]), float(Focal[1]), float(Focal[2]))
                Camera.SetViewUp(float(Up_Vector[0]), float(Up_Vector[1]), float(Up_Vector[2]))
                Camera.OrthogonalizeViewUp()
                Up_Vector = [float(Value) for Value in Camera.GetViewUp()]
                Forward, Right, Up = self._Camera_Basis_Current()
            if abs(Angle_Right) > 0.000001:
                Position = self._Rotate_Point_Around_Axis(Position, Center, Right, Angle_Right)
                Focal = self._Rotate_Point_Around_Axis(Focal, Center, Right, Angle_Right)
                Up_Vector = self._Rotate_Point_Around_Axis(Up_Vector, [0.0, 0.0, 0.0], Right, Angle_Right)
                Camera.SetPosition(float(Position[0]), float(Position[1]), float(Position[2]))
                Camera.SetFocalPoint(float(Focal[0]), float(Focal[1]), float(Focal[2]))
                Camera.SetViewUp(float(Up_Vector[0]), float(Up_Vector[1]), float(Up_Vector[2]))
                Camera.OrthogonalizeViewUp()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Rotate_Around_Pivot -> {E}')
            return False

    def _Camera_Roll(self, DX, DY=0, Pivot=None, Scale_Multiplier=1.0):
        try:
            Camera = self._Renderer.GetActiveCamera()
            Scale = self._Interaction_Roll_Scale_Value() * float(Scale_Multiplier)
            Delta = float(DX) if abs(float(DX)) >= abs(float(DY)) else -float(DY)
            Camera.Roll(float(-Delta) * Scale)
            Camera.OrthogonalizeViewUp()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Roll -> {E}')
            return False

    def _Camera_Zoom(self, Factor):
        try:
            if self._Shape_Arrow_Drag is not None:
                return False
            Camera = self._Renderer.GetActiveCamera()
            if str(self._Projection).lower().startswith('ortho') or Camera.GetParallelProjection():
                Scale = Camera.GetParallelScale()
                Camera.SetParallelScale(max(0.0001, float(Scale) / float(Factor)))
            else:
                Camera.Dolly(float(Factor))
            self._Render_Now()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Zoom -> {E}')
            return False

    def _Pick_Object(self, X, Y):
        Saved = []
        try:
            if self._Renderer is None:
                return False
            Picker = Scene_Geometry.Picker()
            Saved, Mapping = self._LOD_Pick_Begin(X, Y)
            Picker.Pick(int(X), int(Y), 0, self._Renderer)
            self._LOD_Pick_End(Saved)
            Saved = []
            Actor = Picker.GetActor()
            Selected = None
            for Object_Id, Object in self._Objects.items():
                if Object.get('Actor') is Actor:
                    Selected = Object_Id
                    break
            if Selected is not None:
                try:
                    Pick_Position = Picker.GetPickPosition()
                    self._Last_Pick_Point = [float(Pick_Position[0]), float(Pick_Position[1]), float(Pick_Position[2])]
                    self._Last_Pick_Object_Id = Selected
                    self._Update_Selected_Face_From_Pick(Selected, self._Last_Pick_Point)
                except Exception:
                    self._Last_Pick_Point = None
                    self._Last_Pick_Object_Id = None
                    self._Update_Selected_Face_From_Pick(None, None)
                self._Select_Object(Selected)
            else:
                if self._Navigation_Pivot_Center() is not None:
                    self.Navigation_Pivot_Clear()
                if self._Selected_Object is None:
                    return True
                self._Last_Pick_Point = None
                self._Last_Pick_Object_Id = None
                self._Update_Selected_Face_From_Pick(None, None)
                self.Deselect()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Pick_Object -> {E}')
            return False
        finally:
            self._LOD_Pick_End(Saved)

    def _Update_Selected_Face_From_Pick(self, Object_Id=None, Point=None):
        try:
            if not bool(getattr(self, '_Select_Face', False)):
                return False
            if Point is None or Point is False:
                self._Selected_Face = None
                return False
            Point_Value = np.asarray(Point, dtype=np.float64).reshape(3)
            Frame = self._Camera_Frame()
            Center = [float(Point_Value[0]), float(Point_Value[1]), float(Point_Value[2])]
            Face = {'Center': Center, 'Normal': list(Frame['View_Normal']), 'U': list(Frame['Right']), 'V': list(Frame['Up']), 'Up': list(Frame['Up']), 'Right': list(Frame['Right']), 'Count': 0, 'Object_Id': Object_Id, 'Camera': self.Camera()}
            self._Selected_Face = deepcopy(Face)
            self._Aligned_Face = deepcopy(Face)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Update_Selected_Face_From_Pick -> {E}')
            return False

    def _Point_Pick_Active(self):
        try:
            return str(getattr(self, '_Point_Pick_Mode', 'Off')).strip().lower() not in ['', 'off', 'none', 'false']
        except Exception:
            return False

    def _Point_Pick_Undo_Cancel(self, Event=None):
        self._Point_Pick_Undo_Pending = False
        if Event is not None:
            Event.Skip()

    def _Point_Pick_Right_Release(self, Mode, Right=False):
        # Consume one stationary right gesture only in its original picking session.
        Pending = self._Point_Pick_Undo_Pending
        self._Point_Pick_Undo_Pending = False
        if Pending and Right and Mode == 'Rotate' and not self._Mouse_Moved and self._Point_Pick_Active() and not self._Navigation_Pivot_Pick_Active():
            return self.Point_Pick_Undo()
        return False

    def _Navigation_Pivot_Pick_Active(self):
        try:
            return str(getattr(self, '_Navigation_Pivot_Pick_Mode', 'Off')).strip().lower() not in ['', 'off', 'none', 'false']
        except Exception:
            return False

    def _Navigation_Pivot_Center(self, Pivot=None):
        try:
            Source = Pivot
            if Source is None or Source is False or (isinstance(Source, str) and Source.strip() == ''):
                Source = getattr(self, '_Navigation_Pivot_Point', None)
            if Source is None or Source is False or (isinstance(Source, str) and Source.strip() == ''):
                return None
            Point = np.asarray(Source, dtype=np.float64).reshape(3)
            if not bool(np.all(np.isfinite(Point))):
                return None
            return [float(Point[0]), float(Point[1]), float(Point[2])]
        except Exception:
            return None

    def _World_To_Display_Point(self, Point):
        try:
            if self._Renderer is None:
                return None
            Value = np.asarray(Point, dtype=np.float64).reshape(3)
            self._Renderer.SetWorldPoint(float(Value[0]), float(Value[1]), float(Value[2]), 1.0)
            self._Renderer.WorldToDisplay()
            Display = self._Renderer.GetDisplayPoint()
            return [float(Display[0]), float(Display[1]), float(Display[2])]
        except Exception:
            return None

    def _Mouse_Rotate_Pivot_Active(self, Point=None):
        try:
            Pivot = self._Navigation_Pivot_Center(getattr(self, '_Mouse_Pivot_Point', None))
            if Pivot is None:
                return False
            if Point is None:
                return True
            Value = np.asarray(Point, dtype=np.float64).reshape(3)
            Source = np.asarray(Pivot, dtype=np.float64).reshape(3)
            return float(np.linalg.norm(Value - Source)) <= 0.000001
        except Exception:
            return False

    def _Mouse_Rotate_Pivot_Clear(self, Render=True):
        try:
            self._Mouse_Pivot_Point = None
            self._Mouse_Pivot_Display_X = None
            self._Mouse_Pivot_Display_Y = None
            self._Mouse_Pivot_Display_Z = 0.5
            Actor = getattr(self, '_Mouse_Pivot_Actor', None)
            if self._Renderer is not None and Actor is not None:
                try:
                    self._Renderer.RemoveActor(Actor)
                except Exception:
                    pass
            self._Mouse_Pivot_Actor = None
            if Render:
                self._Render_Soon()
            return True
        except Exception as E:
            self._Mouse_Pivot_Actor = None
            self._GUI.Error(f'{self._Type} -> _Mouse_Rotate_Pivot_Clear -> {E}')
            return False

    def _Mouse_Rotate_Pivot_Start(self, X, Y):
        try:
            self._Mouse_Rotate_Pivot_Clear(Render=False)
            Point = self._Mouse_Rotate_Pivot_Point(X, Y)
            if Point is None:
                return None
            self._Mouse_Pivot_Point = Point
            self._Mouse_Pivot_Display_X = float(X)
            self._Mouse_Pivot_Display_Y = float(Y)
            Display = self._World_To_Display_Point(Point)
            self._Mouse_Pivot_Display_Z = float(Display[2]) if Display is not None else 0.5
            self._Mouse_Rotate_Pivot_Rebuild_Actor(Point, Render=True)
            return Point
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Mouse_Rotate_Pivot_Start -> {E}')
            return None

    def _Mouse_Rotate_Pivot_Rebuild_Actor(self, Point, Render=True):
        try:
            if self._Renderer is None:
                return False
            GL_Points = Scene_Geometry.Points()
            GL_Points.InsertNextPoint(float(Point[0]), float(Point[1]), float(Point[2]))
            Cells = Scene_Geometry.Cells()
            Cells.InsertNextCell(1)
            Cells.InsertCellPoint(0)
            Data = Scene_Geometry.Poly()
            Data.SetPoints(GL_Points)
            Data.SetVerts(Cells)
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputData(Data)
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            Actor.PickableOff()
            self._Set_Actor_Style(Actor, Color='#f97316', Opacity=1.0)
            Actor.GetProperty().SetPointSize(5.0)
            try:
                Actor.GetProperty().RenderPointsAsSpheresOn()
            except Exception:
                pass
            self._Renderer.AddActor(Actor)
            self._Mouse_Pivot_Actor = Actor
            if Render:
                self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Mouse_Rotate_Pivot_Rebuild_Actor -> {E}')
            return False

    def _Mouse_Rotate_Pivot_Point(self, X, Y):
        try:
            if self._Navigation_Pivot_Center(getattr(self, '_Navigation_Pivot_Point', None)) is not None:
                return None
            Pick = self._Pick_Point_From_Display(X, Y)
            if not isinstance(Pick, dict):
                return None
            Point = Pick.get('Point')
            if Point is None:
                return None
            Point = np.asarray(Point, dtype=np.float64).reshape(3)
            if not bool(np.all(np.isfinite(Point))):
                return None
            return [float(Point[0]), float(Point[1]), float(Point[2])]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Mouse_Rotate_Pivot_Point -> {E}')
            return None

    def _Navigation_Pivot_Event(self, Action='Update', Pick=None):
        try:
            Point = self.Navigation_Pivot_Point()
            Pick_Data = Pick if isinstance(Pick, dict) else {}
            Data = {'Action': Action, 'Point': Point, 'Pick': Pick_Data, 'Active': self._Navigation_Pivot_Pick_Active()}
            Event = SimpleNamespace(value=Point, sender=self, Action=Action, Point=Point, Pick=Pick_Data, Active=self._Navigation_Pivot_Pick_Active())
            for Function in [getattr(self, '_Navigation_Pivot_Callback', None), getattr(self, '_On_Navigation_Pivot', None)]:
                if callable(Function):
                    try:
                        Function(Event)
                    except Exception as Error:
                        self._GUI.Error(f'{self._Type} -> _Navigation_Pivot_Event Callback -> {Error}')
            return Data
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Navigation_Pivot_Event -> {E}')
            return {}

    def _Remove_Navigation_Pivot_Actor(self):
        try:
            Actor = getattr(self, '_Navigation_Pivot_Actor', None)
            if self._Renderer is not None and Actor is not None:
                try:
                    self._Renderer.RemoveActor(Actor)
                except Exception:
                    pass
            self._Navigation_Pivot_Actor = None
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Remove_Navigation_Pivot_Actor -> {E}')
            return False

    def _Navigation_Pivot_Rebuild_Actor(self, Render=True):
        try:
            self._Remove_Navigation_Pivot_Actor()
            Point = self._Navigation_Pivot_Center()
            if self._Renderer is None or Point is None:
                return False
            Source = Scene_Geometry.Sphere_Source()
            Source.SetRadius(float(max(self._Point_Pick_Radius() * 1.25, 0.0005)))
            Source.SetThetaResolution(22)
            Source.SetPhiResolution(22)
            Source.SetCenter(float(Point[0]), float(Point[1]), float(Point[2]))
            Source.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Source.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            Actor.PickableOff()
            self._Set_Actor_Style(Actor, Color='#22c55e', Opacity=1.0)
            self._Renderer.AddActor(Actor)
            self._Navigation_Pivot_Actor = Actor
            if Render:
                self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Navigation_Pivot_Rebuild_Actor -> {E}')
            return False

    def _Navigation_Pivot_Click(self, X, Y):
        try:
            Pick = self._Pick_Point_From_Display(X, Y)
            if not isinstance(Pick, dict):
                self._Navigation_Pivot_Event(Action='Miss')
                return False
            Point = Pick.get('Point')
            if Point is None:
                self._Navigation_Pivot_Event(Action='Miss')
                return False
            self._Navigation_Pivot_Point = [float(Point[0]), float(Point[1]), float(Point[2])]
            self._Navigation_Pivot_Object = {'Object_Id': Pick.get('Object_Id'), 'Point_Id': Pick.get('Point_Id')}
            self._Navigation_Pivot_Pick_Mode = 'Off'
            self._Navigation_Pivot_Rebuild_Actor(Render=True)
            self._Navigation_Pivot_Event(Action='Pick', Pick=Pick)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Navigation_Pivot_Click -> {E}')
            return False

    def _Point_Pick_Event(self, Action='Update', Result=None):
        try:
            Points = self.Point_Pick_Points()
            Result_Value = self.Point_Pick_Result() if Result is None else Result
            Data = {'Action': Action, 'Mode': self._Point_Pick_Mode, 'Points': Points, 'Count': len(Points), 'Result': Result_Value}
            Event = SimpleNamespace(value=Points, sender=self, Action=Action, Mode=self._Point_Pick_Mode, Points=Points, Count=len(Points), Result=Result_Value)
            for Function in [getattr(self, '_Point_Pick_Callback', None), getattr(self, '_On_Point_Pick', None)]:
                if callable(Function):
                    try:
                        Function(Event)
                    except Exception as Error:
                        self._GUI.Error(f'{self._Type} -> _Point_Pick_Event Callback -> {Error}')
            return Data
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Pick_Event -> {E}')
            return {}

    def _Point_Pick_Radius(self):
        try:
            Camera = self._Renderer.GetActiveCamera() if self._Renderer is not None else None
            if Camera is not None and Camera.GetParallelProjection():
                return max(float(Camera.GetParallelScale()) * 0.012, 0.0005)
            return max(self._Camera_Distance(self.Camera()) * 0.004, 0.0005)
        except Exception:
            return 0.01

    def _Point_Pick_Color(self, Mode=None):
        try:
            Text = str(Mode if Mode not in [None, False, ''] else self._Point_Pick_Mode).strip().lower()
            if Text == 'measure':
                return '#38bdf8'
            return '#f97316'
        except Exception:
            return '#f97316'

    def _Remove_Point_Pick_Actors(self):
        try:
            if self._Renderer is not None:
                for Actor in list(getattr(self, '_Point_Pick_Markers', [])):
                    try:
                        self._Renderer.RemoveActor(Actor)
                    except Exception:
                        pass
                Actor = getattr(self, '_Point_Pick_Line_Actor', None)
                if Actor is not None:
                    try:
                        self._Renderer.RemoveActor(Actor)
                    except Exception:
                        pass
            self._Point_Pick_Markers = []
            self._Point_Pick_Line_Actor = None
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Remove_Point_Pick_Actors -> {E}')
            return False

    def _Point_Pick_Rebuild_Actors(self, Render=True):
        try:
            self._Remove_Point_Pick_Actors()
            if self._Renderer is None:
                return False
            Points = self.Point_Pick_Points()
            Color = self._Point_Pick_Color()
            Radius = self._Point_Pick_Radius()
            for Point in Points:
                Source = Scene_Geometry.Sphere_Source()
                Source.SetRadius(float(Radius))
                Source.SetThetaResolution(18)
                Source.SetPhiResolution(18)
                Source.SetCenter(float(Point[0]), float(Point[1]), float(Point[2]))
                Source.Update()
                Mapper = Scene_Geometry.Mapper()
                Mapper.SetInputConnection(Source.GetOutputPort())
                Actor = Scene_Geometry.Actor()
                Actor.SetMapper(Mapper)
                Actor.PickableOff()
                self._Set_Actor_Style(Actor, Color=Color, Opacity=1.0)
                self._Renderer.AddActor(Actor)
                self._Point_Pick_Markers.append(Actor)
            if len(Points) >= 2:
                GL_Points = Scene_Geometry.Points()
                Lines = Scene_Geometry.Cells()
                Count = len(Points) + (1 if len(Points) >= 3 else 0)
                Lines.InsertNextCell(Count)
                for Index, Point in enumerate(Points):
                    GL_Points.InsertNextPoint(float(Point[0]), float(Point[1]), float(Point[2]))
                    Lines.InsertCellPoint(Index)
                if len(Points) >= 3:
                    Lines.InsertCellPoint(0)
                Data = Scene_Geometry.Poly()
                Data.SetPoints(GL_Points)
                Data.SetLines(Lines)
                Mapper = Scene_Geometry.Mapper()
                Mapper.SetInputData(Data)
                Actor = Scene_Geometry.Actor()
                Actor.SetMapper(Mapper)
                Actor.PickableOff()
                self._Set_Actor_Style(Actor, Color=Color, Opacity=1.0, Line_Width=2.0)
                self._Renderer.AddActor(Actor)
                self._Point_Pick_Line_Actor = Actor
            if Render:
                self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Pick_Rebuild_Actors -> {E}')
            return False

    def _Pick_Point_From_Display(self, X, Y):
        Previous = getattr(self, '_Direct_Point_Query', False)
        self._Direct_Point_Query = True
        try:
            return self._Pick_Point_From_Display_Core(X, Y)
        finally:
            self._Direct_Point_Query = Previous

    def _LOD_Pick_Begin(self, X, Y):
        # Query original source IDs without uploading a temporary full cloud for adaptive picks.
        if not getattr(self, '_Direct_Point_Query', False) or not self._Adaptive_Rendering or not self._LOD_Clouds:
            return Scene_LOD_Mixin._LOD_Pick_Begin(self, X, Y)
        from .X_Scene_Picking import Pick_View, Native_ROI_Pick_Index
        Fingerprint, Items, Size = self._LOD_Snapshot()
        Tolerance = .015*math.hypot(*Size)*2
        Click = [((X-Tolerance)*2/max(1, Size[0])-1, (X+Tolerance)*2/max(1, Size[0])-1), ((Y-Tolerance)*2/max(1, Size[1])-1, (Y+Tolerance)*2/max(1, Size[1])-1)]
        Saved = []
        for Object_Id, Index, Matrix, Visible, Points, Scalars, Previous in Items:
            Actor = self._Objects[Object_Id]['Actor']
            if not Visible or not Actor.GetPickable() or self._LOD_Clouds[Object_Id]['Ids'] is None:
                continue
            Saved.append((Actor, Actor.__dict__.get('_Direct_Pick_Context')))
            Query = Native_ROI_Pick_Index(Pick_View(Index), Click)
            Actor._Direct_Pick_Context = {'Points':self._Objects[Object_Id]['Data']['Points'], 'Visible':Visible, 'Future':SimpleNamespace(done=lambda:True, result=lambda Query=Query:Query)}
        return ('Direct_Pick', Saved), {}

    def _LOD_Pick_End(self, Saved):
        if isinstance(Saved, tuple) and Saved[0] == 'Direct_Pick':
            for Actor, Previous in Saved[1]:
                Actor._Direct_Pick_Context = Previous
            return None
        return Scene_LOD_Mixin._LOD_Pick_End(self, Saved)

    def _Pick_Point_From_Display_Core(self, X, Y):
        Saved = []
        try:
            if self._Renderer is None:
                return None
            Picker = Scene_Geometry.Point_Picker()
            Picker.SetTolerance(0.015)
            Saved, Mapping = self._LOD_Pick_Begin(X, Y)
            if not Picker.Pick(int(X), int(Y), 0, self._Renderer):
                return None
            Actor = Picker.GetActor()
            Object_Id = None
            Object = None
            for Each_Id, Each in self._Objects.items():
                if Each.get('Actor') is Actor and Each.get('Type') in ['Point_Cloud', 'Z_Height']:
                    Object_Id = Each_Id
                    Object = Each
                    break
            if Object_Id is None or Object is None:
                return None
            Point_Id = int(Picker.GetPointId())
            if Object_Id in Mapping and 0 <= Point_Id < len(Mapping[Object_Id]):
                Point_Id = int(Mapping[Object_Id][Point_Id])
            Point = None
            try:
                Source = np.asarray(Object.get('Data', {}).get('Points', [])).reshape((-1, 3))
                if Point_Id >= 0 and Point_Id < Source.shape[0]:
                    Point = self._Transform_Point_Array(Object, Source[Point_Id:Point_Id + 1], DType='float64')[0].tolist()
            except Exception:
                Point = None
            if Point is None:
                Position = Picker.GetPickPosition()
                Point = [float(Position[0]), float(Position[1]), float(Position[2])]
            Values = Object.get('Data', {}).get('Intensity')
            Intensity = float(Values[Point_Id]) if Values is not None and 0 <= Point_Id < len(Values) and np.isfinite(Values[Point_Id]) else None
            return {'Object_Id': Object_Id, 'Point_Id': Point_Id, 'Point': [float(Point[0]), float(Point[1]), float(Point[2])], 'Intensity':Intensity}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Pick_Point_From_Display -> {E}')
            return None
        finally:
            self._LOD_Pick_End(Saved)

    def _Point_Pick_Click(self, X, Y):
        try:
            self._Point_Pick_Undo_Pending = False
            Pick = self._Pick_Point_From_Display(X, Y)
            if not isinstance(Pick, dict):
                self._Point_Pick_Event(Action='Miss')
                return False
            self._Point_Pick_Points.append(Pick.get('Point'))
            self._Point_Pick_Objects.append({'Object_Id': Pick.get('Object_Id'), 'Point_Id': Pick.get('Point_Id'), 'Intensity':Pick.get('Intensity')})
            self._Point_Pick_Rebuild_Actors(Render=True)
            self._Point_Pick_Event(Action='Pick')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Pick_Click -> {E}')
            return False

    def Point_Pick_Start(self, Mode='Measure', Callback=None, Clear=True):
        try:
            self._Point_Pick_Undo_Pending = False
            self._Shape_Arrows_Suspend()
            Mode_Text = str(Mode if Mode not in [None, False, ''] else 'Measure').strip().title()
            if Mode_Text not in ['Measure', 'Align', 'Plane']:
                Mode_Text = 'Measure'
            self.Navigation_Pivot_Clear(Render=False, Notify=False)
            self._Point_Pick_Mode = Mode_Text
            self._Point_Pick_Callback = Callback
            if bool(Clear):
                self.Point_Pick_Clear(Render=False, Notify=False)
            self._Point_Pick_Rebuild_Actors(Render=True)
            self._Point_Pick_Event(Action='Start')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Point_Pick_Start -> {E}')
            return False

    def Point_Pick_Stop(self, Clear=False):
        try:
            self._Point_Pick_Undo_Pending = False
            self._Point_Pick_Event(Action='Stop')
            self._Point_Pick_Mode = 'Off'
            self._Point_Pick_Callback = None
            if bool(Clear):
                self.Point_Pick_Clear(Render=False, Notify=False)
            self._Point_Pick_Rebuild_Actors(Render=True)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Point_Pick_Stop -> {E}')
            return False

    def Point_Pick_Clear(self, Render=True, Notify=True):
        try:
            self._Point_Pick_Undo_Pending = False
            self._Point_Pick_Points = []
            self._Point_Pick_Objects = []
            self._Remove_Point_Pick_Actors()
            if Render:
                self._Render_Soon()
            if Notify:
                self._Point_Pick_Event(Action='Clear')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Point_Pick_Clear -> {E}')
            return False

    def Point_Pick_Undo(self):
        try:
            self._Point_Pick_Undo_Pending = False
            if len(self._Point_Pick_Points) > 0:
                self._Point_Pick_Points.pop()
            if len(self._Point_Pick_Objects) > 0:
                self._Point_Pick_Objects.pop()
            self._Point_Pick_Rebuild_Actors(Render=True)
            self._Point_Pick_Event(Action='Undo')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Point_Pick_Undo -> {E}')
            return False

    def Point_Pick_Points(self):
        try:
            return [[float(Point[0]), float(Point[1]), float(Point[2])] for Point in list(getattr(self, '_Point_Pick_Points', []))]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Point_Pick_Points -> {E}')
            return []

    def Navigation_Pivot_Start(self, Callback=None, Clear=True):
        try:
            self._Shape_Arrows_Suspend()
            self.Point_Pick_Stop(Clear=True)
            if bool(Clear):
                self.Navigation_Pivot_Clear(Render=False, Notify=False)
            self._Navigation_Pivot_Callback = Callback
            self._Navigation_Pivot_Pick_Mode = 'On'
            self._Navigation_Pivot_Rebuild_Actor(Render=True)
            self._Navigation_Pivot_Event(Action='Start')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Navigation_Pivot_Start -> {E}')
            return False

    def Navigation_Pivot_Clear(self, Render=True, Notify=True):
        try:
            self._Navigation_Pivot_Point = None
            self._Navigation_Pivot_Object = None
            self._Navigation_Pivot_Pick_Mode = 'Off'
            self._Remove_Navigation_Pivot_Actor()
            if Render:
                self._Render_Soon()
            if Notify:
                self._Navigation_Pivot_Event(Action='Clear')
            self._Navigation_Pivot_Callback = None
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Navigation_Pivot_Clear -> {E}')
            return False

    def Navigation_Pivot_Point(self):
        try:
            Point = self._Navigation_Pivot_Center()
            if Point is None:
                return None
            return [float(Point[0]), float(Point[1]), float(Point[2])]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Navigation_Pivot_Point -> {E}')
            return None

    def _Plane_From_Points(self, Points, Camera=None):
        try:
            Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
            if Data.shape[0] < 3:
                return None
            Frame = self._Camera_Frame(Camera=Camera)
            Candidates = [{'Point': Point.tolist(), 'Weight': 1.0} for Point in Data]
            return self._Plane_From_Candidates(Candidates, Frame)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Plane_From_Points -> {E}')
            return None

    def _Point_Polygon_Area(self, Points, Plane):
        try:
            Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
            if Data.shape[0] < 3 or not isinstance(Plane, dict):
                return 0.0
            Center = np.asarray(Plane.get('Center', [0.0, 0.0, 0.0]), dtype=np.float64).reshape(3)
            U = np.asarray(self._Vector_Normalize(Plane.get('U', [1.0, 0.0, 0.0]), [1.0, 0.0, 0.0]), dtype=np.float64).reshape(3)
            V = np.asarray(self._Vector_Normalize(Plane.get('V', [0.0, 1.0, 0.0]), [0.0, 1.0, 0.0]), dtype=np.float64).reshape(3)
            Relative = Data - Center.reshape(1, 3)
            X = Relative @ U
            Y = Relative @ V
            Area = 0.0
            Count = Data.shape[0]
            for Index in range(Count):
                Next = (Index + 1) % Count
                Area += float(X[Index]) * float(Y[Next]) - float(X[Next]) * float(Y[Index])
            return abs(Area) * 0.5
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Polygon_Area -> {E}')
            return 0.0

    def _Point_Hull_Volume(self, Points):
        try:
            Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
            if Data.shape[0] < 4:
                return 0.0
            Centered = Data - np.mean(Data, axis=0).reshape(1, 3)
            if np.linalg.matrix_rank(Centered) < 3:
                return 0.0
            GL_Points = Scene_Geometry.Points()
            for Point in Data.tolist():
                GL_Points.InsertNextPoint(float(Point[0]), float(Point[1]), float(Point[2]))
            Poly = Scene_Geometry.Poly()
            Poly.SetPoints(GL_Points)
            Delaunay = Scene_Geometry.Filter()
            Delaunay.SetInputData(Poly)
            Delaunay.Update()
            Surface = Scene_Geometry.Filter()
            Surface.SetInputConnection(Delaunay.GetOutputPort())
            Triangles = Scene_Geometry.Filter()
            Triangles.SetInputConnection(Surface.GetOutputPort())
            Mass = Scene_Geometry.Filter()
            Mass.SetInputConnection(Triangles.GetOutputPort())
            Mass.Update()
            return abs(float(Mass.GetVolume()))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Hull_Volume -> {E}')
            return 0.0

    def Measure_Points(self, Points):
        try:
            Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
            Count = int(Data.shape[0])
            if Count <= 0:
                return {'Kind': 'Empty', 'Count': 0, 'Text': 'Pick scene points'}
            if Count == 1:
                Point = Data[0].tolist()
                return {'Kind': 'Point', 'Count': 1, 'Point': Point, 'Text': f'Point: {Point[0]:.4g}, {Point[1]:.4g}, {Point[2]:.4g}'}
            if Count == 2:
                Distance = float(np.linalg.norm(Data[1] - Data[0]))
                return {'Kind': 'Distance', 'Count': 2, 'Distance': Distance, 'Text': f'Distance: {Distance:.6g}'}
            Plane = self._Plane_From_Points(Data)
            Area = self._Point_Polygon_Area(Data, Plane)
            Volume = self._Point_Hull_Volume(Data)
            Kind = 'Volume' if Volume > 0.000000001 else 'Area'
            Text = f'Hull Volume: {Volume:.6g}  Area: {Area:.6g}' if Kind == 'Volume' else f'Area: {Area:.6g}'
            return {'Kind': Kind, 'Count': Count, 'Area': Area, 'Volume': Volume, 'Plane': Plane, 'Text': Text}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Measure_Points -> {E}')
            return {'Kind': 'Error', 'Count': 0, 'Text': str(E)}

    def Measure_Picked_Points(self):
        try:
            return self.Measure_Points(self.Point_Pick_Points())
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Measure_Picked_Points -> {E}')
            return {'Kind': 'Error', 'Text': str(E)}

    def Point_Pick_Result(self):
        try:
            Mode = str(getattr(self, '_Point_Pick_Mode', 'Off')).strip().lower()
            Points = self.Point_Pick_Points()
            if Mode == 'measure':
                return self.Measure_Points(Points)
            if Mode == 'align':
                return {'Kind': 'Align', 'Count': len(Points), 'Ready': len(Points) >= 3, 'Text': f'{len(Points)} / 3 points selected'}
            if Mode == 'plane':
                return {'Kind': 'Plane', 'Count': len(Points), 'Ready': len(Points) >= 3, 'Text': f'{len(Points)} / 3 points selected'}
            return {'Kind': 'Off', 'Count': len(Points), 'Text': ''}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Point_Pick_Result -> {E}')
            return {'Kind': 'Error', 'Text': str(E)}

    def Align_To_Points(self, Points, Camera=None, Distance=None, Duration=0.35):
        Started = self._Auto_Operation_Start('Aligning selected points', Key='Align_To_Points', Type='Scene')
        try:
            Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
            if Data.shape[0] < 3:
                self._Auto_Operation_Error(Started, 'Select at least 3 points', Key='Align_To_Points')
                return None
            Frame = self._Camera_Frame(Camera=Camera)
            Plane = self._Plane_From_Points(Data, Camera=Frame.get('Camera', Camera))
            if Plane is None:
                self._Auto_Operation_Error(Started, 'Selected points do not define a plane', Key='Align_To_Points')
                return None
            Radius = self._Point_Radius(Data.tolist(), Plane['Center'])
            Result = self._Move_To_Aligned_Plane(Plane, Frame, Radius, Distance=Distance, Duration=Duration)
            if Result not in [None, False]:
                self._Auto_Operation_End(Started, f'Aligned using {Data.shape[0]} selected points', Key='Align_To_Points')
            else:
                self._Auto_Operation_Error(Started, 'Selected-point alignment failed', Key='Align_To_Points')
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Align_To_Points -> {E}')
            self._Auto_Operation_Error(Started, f'Selected-point alignment failed: {E}', Key='Align_To_Points')
            return None

    def Align_To_Picked_Points(self, Camera=None, Distance=None, Duration=0.35, Clear=True):
        try:
            Result = self.Align_To_Points(self.Point_Pick_Points(), Camera=Camera, Distance=Distance, Duration=Duration)
            if Result not in [None, False] and bool(Clear):
                self.Point_Pick_Stop(Clear=True)
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Align_To_Picked_Points -> {E}')
            return None

    def _Work_Plane_Data_From_Shape(self, Shape):
        try:
            if not isinstance(Shape, dict):
                return None
            Points = Shape.get('Points', Shape.get('Boundary', None))
            if isinstance(Points, (list, tuple)) and len(Points) >= 3:
                Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
                Plane = self._Plane_From_Points(Data)
                if not isinstance(Plane, dict):
                    return None
                U = self._Vector_Normalize(Plane.get('U', [1.0, 0.0, 0.0]), [1.0, 0.0, 0.0])
                V = self._Vector_Normalize(Plane.get('V', [0.0, 1.0, 0.0]), [0.0, 1.0, 0.0])
                Center = np.asarray(Plane.get('Center', np.mean(Data, axis=0).tolist()), dtype=np.float64).reshape(3)
                Relative = Data - Center.reshape(1, 3)
                X = Relative @ np.asarray(U, dtype=np.float64).reshape(3)
                Y = Relative @ np.asarray(V, dtype=np.float64).reshape(3)
                Plane['Width'] = max(float(np.ptp(X)), self._Number(Shape.get('Width', 1.0)), 0.000001)
                Plane['Height'] = max(float(np.ptp(Y)), self._Number(Shape.get('Height', 1.0)), 0.000001)
                return Plane
            Center = Shape.get('Center', [Shape.get('X', 0.0), Shape.get('Y', 0.0), Shape.get('Z', 0.0)])
            Normal = Shape.get('Normal', [Shape.get('NX', 0.0), Shape.get('NY', 0.0), Shape.get('NZ', 1.0)])
            Axis_X = Shape.get('Axis_X', [Shape.get('AX', 1.0), Shape.get('AY', 0.0), Shape.get('AZ', 0.0)])
            Center = [self._Number(Center[0]), self._Number(Center[1]), self._Number(Center[2])] if isinstance(Center, (list, tuple)) and len(Center) >= 3 else [0.0, 0.0, 0.0]
            Normal = self._Vector_Normalize(Normal, [0.0, 0.0, 1.0])
            Axis_X = self._Vector_Normalize(Axis_X, [1.0, 0.0, 0.0])
            Axis_Y = self._Vector_Normalize(self._Vector_Cross(Normal, Axis_X), [0.0, 1.0, 0.0])
            return {'Center':Center, 'Normal':Normal, 'U':Axis_X, 'V':Axis_Y, 'Up':Axis_Y, 'Right':Axis_X, 'Count':0, 'RMS':0.0, 'Width':max(self._Number(Shape.get('Width', 1.0)), 0.000001), 'Height':max(self._Number(Shape.get('Height', 1.0)), 0.000001)}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Work_Plane_Data_From_Shape -> {E}')
            return None

    def _Work_Plane_Shape_From_Plane(self, Plane, Points=None, Width=None, Height=None, Line_Width=2.0, Radius=4.0, Fill=True, Wireframe=None):
        try:
            if not isinstance(Plane, dict):
                return {}
            Center = np.asarray(Plane.get('Center', [0.0, 0.0, 0.0]), dtype=np.float64).reshape(3)
            Normal = self._Vector_Normalize(Plane.get('Normal', [0.0, 0.0, 1.0]), [0.0, 0.0, 1.0])
            Axis_X = self._Vector_Normalize(Plane.get('U', Plane.get('Right', [1.0, 0.0, 0.0])), [1.0, 0.0, 0.0])
            Axis_Y = self._Vector_Normalize(Plane.get('V', Plane.get('Up', [0.0, 1.0, 0.0])), [0.0, 1.0, 0.0])
            Width_Value = self._Number(Width) if Width not in [None, False, ''] else self._Number(Plane.get('Width', 0.0))
            Height_Value = self._Number(Height) if Height not in [None, False, ''] else self._Number(Plane.get('Height', 0.0))
            if Points is not None:
                Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
                if Data.shape[0] >= 3:
                    Relative = Data - Center.reshape(1, 3)
                    X = Relative @ np.asarray(Axis_X, dtype=np.float64).reshape(3)
                    Y = Relative @ np.asarray(Axis_Y, dtype=np.float64).reshape(3)
                    Width_Value = max(Width_Value, float(np.ptp(X)) * 1.08)
                    Height_Value = max(Height_Value, float(np.ptp(Y)) * 1.08)
            Width_Value = max(float(Width_Value), 1.0)
            Height_Value = max(float(Height_Value), 1.0)
            return {'Type':'Plane_3D', 'Center':Center.tolist(), 'Normal':Normal, 'Axis_X':Axis_X, 'Axis_Y':Axis_Y, 'Width':Width_Value, 'Height':Height_Value, 'Line_Width':max(1.0, self._Number(Line_Width)), 'Radius':max(0.000001, self._Number(Radius)), 'Fill':bool(Fill), 'Wireframe':Wireframe}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Work_Plane_Shape_From_Plane -> {E}')
            return {}

    def Set_Work_Plane(self, Shape=None, Object_Id=None, Name='Scene Plane', Color=None, Opacity=0.28, Edge_Color=None, Edge_Opacity=1.0, Manipulate=True):
        try:
            Camera_State = self._Camera_Preserve_Start()
            if isinstance(Shape, dict):
                Old_Id = int(Object_Id) if Object_Id not in [None, False, '', 'None'] else getattr(self, '_Work_Plane_Object_Id', None)
                if Old_Id not in [None, False, '', 'None'] and Old_Id in self._Objects:
                    self.Delete_Object(Old_Id, Render=False)
                Object_Id = self.Add_Shape(Shape, Name=Name, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color if Edge_Color not in [None, False, ''] else Color, Edge_Opacity=Edge_Opacity)
            elif Object_Id not in [None, False, '', 'None']:
                Object_Id = int(Object_Id)
                if Object_Id not in self._Objects:
                    return None
            else:
                Object_Id = getattr(self, '_Work_Plane_Object_Id', None)
            if Object_Id in [None, False, '', 'None'] or Object_Id not in self._Objects:
                return None
            self._Work_Plane_Object_Id = Object_Id
            Shape_Value = self.Get_Shape(Object_Id)
            Plane = self._Work_Plane_Data_From_Shape(Shape_Value)
            if isinstance(Plane, dict):
                Plane['Camera'] = self.Camera()
                self._Aligned_Face = deepcopy(Plane)
            if bool(Manipulate):
                self.Manipulate_Shape(Object_Id)
            self._Camera_Preserve_End(Camera_State, Render=False, Notify=False)
            self._Render_Soon()
            return {'Object_Id':Object_Id, 'Shape':Shape_Value, 'Plane':Plane}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Work_Plane -> {E}')
            return None

    def Work_Plane(self, Object_Id=None):
        try:
            return self.Set_Work_Plane(Object_Id=Object_Id, Manipulate=False)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Work_Plane -> {E}')
            return None

    def Clear_Work_Plane(self, Render=True):
        try:
            Object_Id = getattr(self, '_Work_Plane_Object_Id', None)
            self._Work_Plane_Object_Id = None
            if Object_Id not in [None, False, '', 'None'] and Object_Id in self._Objects:
                self.Delete_Object(Object_Id, Render=Render)
            if self._Manipulate_Shape_Id == Object_Id:
                self.Manipulate()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear_Work_Plane -> {E}')
            return False

    def Fit_Work_Plane(self, Points=None, Object_Id=None, Clear=False, Name='Scene Plane', Color=None, Opacity=0.28, Edge_Color=None, Edge_Opacity=1.0, Width=None, Height=None, Line_Width=2.0, Radius=4.0, Manipulate=True):
        try:
            Points = self.Point_Pick_Points() if Points is None or Points is False or (isinstance(Points, str) and Points.strip() == '') else Points
            Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
            if Data.shape[0] < 3:
                return None
            Plane = self._Plane_From_Points(Data)
            if not isinstance(Plane, dict):
                return None
            Shape = self._Work_Plane_Shape_From_Plane(Plane, Points=Data, Width=Width, Height=Height, Line_Width=Line_Width, Radius=Radius, Fill=True)
            Result = self.Set_Work_Plane(Shape=Shape, Object_Id=Object_Id, Name=Name, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Manipulate=Manipulate)
            if isinstance(Result, dict):
                Result['Points'] = Data.tolist()
                Plane_Result = Result.get('Plane', None)
                if isinstance(Plane_Result, dict):
                    Plane_Result['Count'] = int(Data.shape[0])
            if Result not in [None, False] and bool(Clear):
                self.Point_Pick_Stop(Clear=True)
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Fit_Work_Plane -> {E}')
            return None

    def Fit_Plane_To_Points(self, Points=None, **Kwargs):
        try:
            return self.Fit_Work_Plane(Points=Points, **Kwargs)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Fit_Plane_To_Points -> {E}')
            return None

    def Fit_Plane_To_Picked_Points(self, **Kwargs):
        try:
            return self.Fit_Work_Plane(Points=self.Point_Pick_Points(), **Kwargs)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Fit_Plane_To_Picked_Points -> {E}')
            return None

    def View_Work_Plane_Normal(self, Distance=None, Duration=0.35, Reverse=False):
        try:
            Info = self.Work_Plane()
            Plane = Info.get('Plane', None) if isinstance(Info, dict) else None
            if not isinstance(Plane, dict):
                return None
            Plane['Camera'] = self.Camera()
            self._Aligned_Face = deepcopy(Plane)
            return self.Aligned_Face_View(Direction='Bottom' if Reverse else 'Top', Distance=Distance, Duration=Duration)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> View_Work_Plane_Normal -> {E}')
            return None

    def Normal_To_Work_Plane(self, Distance=None, Duration=0.35, Reverse=False):
        try:
            return self.View_Work_Plane_Normal(Distance=Distance, Duration=Duration, Reverse=Reverse)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Normal_To_Work_Plane -> {E}')
            return None

    def _Handle_Left_Button(self, Interactor, Event_Name):
        return self._Handle_Left_Button_Down(Interactor, Event_Name)

    def _Handle_Key(self, Interactor, Event_Name):
        try:
            Key = str(Interactor.GetKeySym()).lower()
            if Key == 'escape' and self.Cancel_Shape_Arrow_Drag():
                return self._Abort_Event(Interactor)
            if Key == 'escape' and self._Navigation_Pivot_Pick_Active():
                self.Navigation_Pivot_Clear()
                return self._Abort_Event(Interactor)
            if Key in ['delete', 'backspace'] and self._Point_Pick_Active():
                self.Point_Pick_Undo()
                return self._Abort_Event(Interactor)
            if Key == 'escape' and self._Point_Pick_Active():
                self.Point_Pick_Stop(Clear=True)
                return self._Abort_Event(Interactor)
            if Key in ['delete', 'backspace'] and self._Selected_Object is not None:
                self.Delete_Object(self._Selected_Object)
            if Key == 'r':
                self.Reset_Camera()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Handle_Key -> {E}')



    def Refresh(self, Render=True):
        try:
            if Render:
                self._Render()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh -> {E}')



    def Clear(self):
        try:
            self._LOD_Clear()
            self._Measurement_Clear()
            self._Shape_Arrows_Clear()
            self.Point_Pick_Clear(Render=False, Notify=False)
            self.Navigation_Pivot_Clear(Render=False, Notify=False)
            self.Clear_Camera_Frame(Render=False)
            if self._Renderer is not None:
                for Object in list(self._Objects.values()):
                    Actor = Object.get('Actor')
                    if Actor is not None:
                        self._Renderer.RemoveActor(Actor)
            self._Objects = {}
            self._Selected_Object = None
            self._Selected_Original = None
            self._Selected_Face = None
            self._Build_Grid()
            self._Add_Axes()
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')
            return False



    def Camera_Frame(self, Aspect=1.7777778, Display=True, Color=None, Line_Width=2.0, Margin=0.0):
        try:
            if not Display:
                return self.Clear_Camera_Frame()
            if self._Render_Window is None:
                return False
            Config = {'Aspect':self._Camera_Frame_Overlay_Aspect(Aspect), 'Color':Color if Color not in [None, False, ''] else self._Foreground, 'Line_Width':max(1.0, float(self._Number(Line_Width, 2.0))), 'Margin':max(0.0, min(0.45, float(self._Number(Margin, 0.0))))}
            self._Camera_Frame_Overlay_Config = Config
            if not self._Camera_Frame_Overlay_Ensure():
                return False
            self._Camera_Frame_Overlay_Style()
            self._Camera_Frame_Overlay_Geometry()
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Camera_Frame -> {E}')
            return False

    def Clear_Camera_Frame(self, Render=True):
        try:
            self._Camera_Frame_Overlay_Config = None
            Renderer = getattr(self, '_Camera_Frame_Overlay_Renderer', None)
            Actor = getattr(self, '_Camera_Frame_Overlay_Actor', None)
            if Renderer is not None and Actor is not None:
                try:
                    Renderer.RemoveViewProp(Actor)
                except Exception:
                    pass
            if self._Render_Window is not None and Renderer is not None:
                try:
                    self._Render_Window.RemoveRenderer(Renderer)
                except Exception:
                    pass
            self._Camera_Frame_Overlay_Renderer = None
            self._Camera_Frame_Overlay_Actor = None
            self._Camera_Frame_Overlay_Data = None
            self._Camera_Frame_Overlay_Points = None
            if Render:
                self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear_Camera_Frame -> {E}')
            return False

    def _Camera_Frame_Overlay_Aspect(self, Aspect=1.7777778):
        try:
            Value = float(Aspect if Aspect not in [None, False, ''] else 1.7777778)
            if Value <= 0:
                Value = 1.7777778
            return max(Value, 0.000001)
        except Exception:
            return 1.7777778

    def _Camera_Frame_Overlay_Ensure(self):
        try:
            if self._Render_Window is None:
                return False
            try:
                self._Render_Window.SetNumberOfLayers(3)
            except Exception:
                pass
            if self._Camera_Frame_Overlay_Renderer is None:
                Renderer = Scene_Geometry.Renderer()
                try:
                    Renderer.SetLayer(2)
                except Exception:
                    pass
                try:
                    Renderer.SetViewport(0.0, 0.0, 1.0, 1.0)
                except Exception:
                    pass
                try:
                    Renderer.InteractiveOff()
                except Exception:
                    pass
                try:
                    Renderer.SetBackgroundAlpha(0.0)
                except Exception:
                    pass
                try:
                    Renderer.SetPreserveDepthBuffer(False)
                except Exception:
                    pass
                self._Render_Window.AddRenderer(Renderer)
                self._Camera_Frame_Overlay_Renderer = Renderer
            if self._Camera_Frame_Overlay_Actor is None:
                Points = Scene_Geometry.Points()
                for Index in range(5):
                    Points.InsertNextPoint(0.0, 0.0, 0.0)
                Lines = Scene_Geometry.Cells()
                Lines.InsertNextCell(5)
                for Index in range(5):
                    Lines.InsertCellPoint(Index)
                Data = Scene_Geometry.Poly()
                Data.SetPoints(Points)
                Data.SetLines(Lines)
                Coordinate = Scene_Geometry.Coordinate()
                Coordinate.SetCoordinateSystemToNormalizedViewport()
                Mapper = Scene_Geometry.Mapper()
                Mapper.SetInputData(Data)
                Mapper.SetTransformCoordinate(Coordinate)
                Actor = Scene_Geometry.Actor2D()
                Actor.SetMapper(Mapper)
                try:
                    Actor.PickableOff()
                except Exception:
                    pass
                self._Camera_Frame_Overlay_Renderer.AddViewProp(Actor)
                self._Camera_Frame_Overlay_Actor = Actor
                self._Camera_Frame_Overlay_Data = Data
                self._Camera_Frame_Overlay_Points = Points
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Frame_Overlay_Ensure -> {E}')
            return False

    def _Camera_Frame_Overlay_Style(self):
        try:
            Config = self._Camera_Frame_Overlay_Config if isinstance(self._Camera_Frame_Overlay_Config, dict) else {}
            Actor = self._Camera_Frame_Overlay_Actor
            if Actor is None:
                return False
            Property = Actor.GetProperty()
            Property.SetColor(*self._RGB(Config.get('Color', self._Foreground), '#f59e0b'))
            Property.SetLineWidth(float(Config.get('Line_Width', 2.0)))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Frame_Overlay_Style -> {E}')
            return False

    def _Camera_Frame_Overlay_Geometry(self):
        try:
            Config = self._Camera_Frame_Overlay_Config if isinstance(self._Camera_Frame_Overlay_Config, dict) else {}
            Points = self._Camera_Frame_Overlay_Points
            Data = self._Camera_Frame_Overlay_Data
            if Points is None or Data is None or len(Config) <= 0:
                return False
            Width, Height = self._Wx_Size()
            Window_Aspect = max(float(Width) / max(float(Height), 1.0), 0.000001)
            Frame_Ratio = max(float(Config.get('Aspect', 1.7777778)) / Window_Aspect, 0.000001)
            Margin = max(0.0, min(0.45, float(Config.get('Margin', 0.0))))
            Line_Width = max(1.0, float(Config.get('Line_Width', 2.0)))
            Stroke_X = min(0.25, (Line_Width * 0.5) / max(float(Width), 1.0))
            Stroke_Y = min(0.25, (Line_Width * 0.5) / max(float(Height), 1.0))
            Max_Width = max(0.02, 1.0 - Margin * 2.0 - Stroke_X * 2.0)
            Max_Height = max(0.02, 1.0 - Margin * 2.0 - Stroke_Y * 2.0)
            Frame_Width = Max_Width
            Frame_Height = Frame_Width / Frame_Ratio
            if Frame_Height > Max_Height:
                Frame_Height = Max_Height
                Frame_Width = Frame_Height * Frame_Ratio
            Frame_Width = min(Frame_Width, Max_Width)
            Frame_Height = min(Frame_Height, Max_Height)
            X0 = 0.5 - Frame_Width * 0.5
            X1 = 0.5 + Frame_Width * 0.5
            Y0 = 0.5 - Frame_Height * 0.5
            Y1 = 0.5 + Frame_Height * 0.5
            Values = [(X0, Y0, 0.0), (X1, Y0, 0.0), (X1, Y1, 0.0), (X0, Y1, 0.0), (X0, Y0, 0.0)]
            for Index, Point in enumerate(Values):
                Points.SetPoint(Index, float(Point[0]), float(Point[1]), float(Point[2]))
            Points.Modified()
            Data.Modified()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Frame_Overlay_Geometry -> {E}')
            return False





    def Add_Point_Cloud(self, Points, Name=False, Colors=None, Point_Size=None, Color=None, Point_Data=None, X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True, Intensity=None, Color_Source='Solid', Palette='Grayscale', Minimum=None, Maximum=None):
        try:
            Data, Color_Data, Poly, Prepared, Ids = self._LOD_Initial(Points, Colors)
            if Poly is None:
                return False
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputData(Poly)
            if Colors is not None:
                Mapper.SetScalarModeToUsePointData()
                Mapper.ScalarVisibilityOn()
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            Actor.GetProperty().SetPointSize(self._Point_Size_Value(Point_Size))
            Actor.GetProperty().SetOpacity(float(self._Point_Opacity))
            if Colors is None:
                Actor.GetProperty().SetColor(*self._RGB(Color if Color is not None else self._Point_Color, '#b8bcc4'))
            Transform = self._Apply_Actor_Transform(Actor, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            Object_Id = self._Register_Object(Actor, 'Point_Cloud', Name=Name, Data={'Points': Data, 'Point_Data': Point_Data, 'Colors': Color_Data, '_Prepared_Cloud': Prepared, '_Display_Point_Ids': Ids}, Transform=Transform)
            if Intensity is not None or str(Color_Source).lower() != 'solid':
                if not self.Set_Point_Cloud_Values(Object_Id, Intensity=Intensity, Source=Color_Source, Palette=Palette, Minimum=Minimum, Maximum=Maximum):
                    self.Delete_Object(Object_Id)
                    return False
            return Object_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Point_Cloud -> {E}')
            return False

    def Add_Point_Cloud_Fast(self, Points, Name=False, Colors=None, Point_Size=None, Color=None, Point_Data=None, X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True, Intensity=None, Color_Source='Solid', Palette='Grayscale', Minimum=None, Maximum=None):
        try:
            return self.Add_Point_Cloud(Intensity=Intensity, Color_Source=Color_Source, Palette=Palette, Minimum=Minimum, Maximum=Maximum, Points=Points, Name=Name, Colors=Colors, Point_Size=Point_Size, Color=Color, Point_Data=Point_Data, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Point_Cloud_Fast -> {E}')
            return False

    def Set_Point_Cloud_Colors(self, Object_Id, Colors):
        # Apply prepared RGB colours to the existing actor and geometry.
        try:
            Object = self._Objects.get(Object_Id)
            if not isinstance(Object, dict) or Object.get('Type') != 'Point_Cloud':
                raise ValueError('Point cloud object required')
            Data = np.asarray(Colors)
            if Data.shape != (len(Object['Data']['Points']), 3) or not np.all(np.isfinite(Data)) or np.any(Data < 0) or np.any(Data > 255):
                raise ValueError('Colors must be one RGB triplet per point in 0..255')
            Display_Data = self._LOD_Scalars(Object_Id, np.ascontiguousarray(Data, dtype=np.uint8).copy(), 'Colors')
            Scalars = _Array_From_Numpy(Display_Data, deep=True, array_type=Scene_Geometry.Unsigned_Char)
            Mapper = Object['Actor'].GetMapper()
            Mapper.GetInput().GetPointData().SetScalars(Scalars)
            Mapper.SetColorModeToDirectScalars()
            Mapper.SetScalarModeToUsePointData()
            Mapper.ScalarVisibilityOn()
            Object['Data']['Colors'] = Data.copy()
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Point_Cloud_Colors -> {E}')
            return False

    def Set_Point_Cloud_Values(self, Object_Id, Intensity=None, Source='Height', Palette='Grayscale', Minimum=None, Maximum=None):
        # Change scalar colouring without replacing geometry, actor, camera, or point indices.
        try:
            Object = self._Objects.get(Object_Id)
            if not isinstance(Object, dict) or Object.get('Type') != 'Point_Cloud':
                raise ValueError('Point cloud object required')
            Data = Object.get('Data', {})
            Points = np.asarray(Data.get('Points'), dtype=np.float32).reshape((-1, 3))
            if Intensity is not None:
                Values = np.asarray(Intensity, dtype=np.float32)
                if Values.ndim != 1 or len(Values) != len(Points) or CPU.Scalar_Stats(Values)[3] > 0:
                    raise ValueError('Intensity must have one finite or NaN value per point')
                Data['Intensity'] = Values.copy()
            if Source is None:
                return True
            Mode = str(Source).strip().lower()
            Mapper = Object['Actor'].GetMapper()
            if Mode == 'solid':
                Mapper.ScalarVisibilityOff()
            else:
                if Mode not in ('height', 'intensity'):
                    raise ValueError('Source must be Solid, Height, or Intensity')
                Values = Points[:, 2] if Mode == 'height' else Data.get('Intensity')
                if Values is None:
                    raise ValueError('Cloud has no intensity data')
                Low, High = _Scalar_Limits(Values, Minimum, Maximum)
                if not np.isfinite([Low, High]).all() or High < Low:
                    raise ValueError('Colour range must be finite with Maximum >= Minimum')
                Mode_Palette = str(Palette).lower()
                if Mode_Palette not in ('grayscale', 'heatmap'):
                    raise ValueError('Palette must be Grayscale or Heatmap')
                Table = Scene_Geometry.Lookup_Table()
                Table.SetNumberOfTableValues(256)
                Table.SetRange(Low, High if High > Low else Low + 1)
                Table.SetNanColor(0.4, 0.4, 0.4, 1.0)
                for Index in range(256):
                    T = Index / 255.0
                    RGB = (T, T, T) if Mode_Palette == 'grayscale' else (np.clip(T * 4 - 2, 0, 1), np.clip(min(T * 4, 4 - T * 4), 0, 1), np.clip(2 - T * 4, 0, 1))
                    Table.SetTableValue(Index, *RGB, 1.0)
                Table.Build()
                Display_Values = self._LOD_Scalars(Object_Id, np.ascontiguousarray(Values, dtype=np.float32).copy(), 'Intensity' if Mode == 'intensity' else 'Height')
                Scalars = _Array_From_Numpy(Display_Values, deep=True)
                Scalars.SetName('Intensity' if Mode == 'intensity' else 'Height')
                Mapper.GetInput().GetPointData().SetScalars(Scalars)
                Mapper.SetLookupTable(Table)
                Mapper.SetScalarRange(Low, High if High > Low else Low + 1)
                Mapper.SetColorModeToMapScalars()
                Mapper.SetScalarModeToUsePointData()
                Mapper.ScalarVisibilityOn()
            Data['Color_Source'] = Source
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Point_Cloud_Values -> {E}')
            return False

    def Update_Point_Cloud(self, Object_Id, Points, Colors=None, Point_Size=None, Color=None, Point_Data=None, Fast=True, Refresh=True, Intensity=None, Color_Source='Solid', Palette='Grayscale', Minimum=None, Maximum=None):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            Actor = Object.get('Actor')
            Transform = Object.get('Transform', {})
            Name = Object.get('Name', False)
            self.Delete_Object(Object_Id, Render=False)
            New_Id = self.Add_Point_Cloud(Intensity=Intensity, Color_Source=Color_Source, Palette=Palette, Minimum=Minimum, Maximum=Maximum, Points=Points, Name=Name, Colors=Colors, Point_Size=Point_Size, Color=Color, Point_Data=Point_Data, X=Transform.get('X', 0), Y=Transform.get('Y', 0), Z=Transform.get('Z', 0), RX=Transform.get('RX', 0), RY=Transform.get('RY', 0), RZ=Transform.get('RZ', 0), Scale=[Transform.get('SX', 1), Transform.get('SY', 1), Transform.get('SZ', 1)])
            if Refresh:
                self._Render_Soon()
            return New_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Update_Point_Cloud -> {E}')
            return False

    def Add_Z_Height(self, Image, Name=False, X_Step=1.0, Y_Step=1.0, X_Offset=0.0, Y_Offset=0.0, Colors=None, Point_Size=None, Color=None, Image_Order='XY', X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True):
        try:
            Data = np.asarray(Image, dtype=np.float32)
            Points = []
            Point_Data = []
            Height, Width = Data.shape[:2]
            for Row in range(Height):
                for Column in range(Width):
                    if Image_Order == 'YX':
                        Points.append([Row * Y_Step + Y_Offset, Column * X_Step + X_Offset, float(Data[Row, Column])])
                    else:
                        Points.append([Column * X_Step + X_Offset, Row * Y_Step + Y_Offset, float(Data[Row, Column])])
                    Point_Data.append({'Row': Row, 'Column': Column, 'Y_Index': Row, 'X_Index': Column})
            Object_Id = self.Add_Point_Cloud(np.asarray(Points, dtype=np.float32), Name=Name, Colors=Colors, Point_Size=Point_Size, Color=Color, Point_Data=Point_Data, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            if Object_Id not in [False, None] and Object_Id in self._Objects:
                self._Objects[Object_Id]['Type'] = 'Z_Height'
                self._Objects[Object_Id]['Data'] = {'Points': np.asarray(Points, dtype=np.float32), 'Point_Data': Point_Data, 'Shape': [int(Width), int(Height)], 'X_Step': X_Step, 'Y_Step': Y_Step, 'X_Offset': X_Offset, 'Y_Offset': Y_Offset, 'Image_Order': Image_Order}
            return Object_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Z_Height -> {E}')
            return False

    def _Shape_Triple(self, Value, Default=None):
        try:
            Default_Value = [0.0, 0.0, 0.0] if Default is None else list(Default)
            if isinstance(Value, dict):
                return [self._Number(Value.get('X', Default_Value[0])), self._Number(Value.get('Y', Default_Value[1])), self._Number(Value.get('Z', Default_Value[2]))]
            if isinstance(Value, (list, tuple)) and len(Value) >= 3:
                return [self._Number(Value[0]), self._Number(Value[1]), self._Number(Value[2])]
            if Value in [False, None, '']:
                return Default_Value
            Number = self._Number(Value)
            return [Number, Number, Number]
        except Exception:
            return [0.0, 0.0, 0.0] if Default is None else list(Default)

    def _Shape_Type(self, Shape, Default='Box'):
        try:
            if not isinstance(Shape, dict):
                return str(Default)
            return str(Shape.get('Type', Shape.get('Shape', Shape.get('Kind', Default)))).strip()
        except Exception:
            return str(Default)

    def _Shape_Center(self, Shape):
        try:
            if not isinstance(Shape, dict):
                return [0.0, 0.0, 0.0]
            Center = Shape.get('Center', Shape.get('Translation', Shape.get('C', None)))
            if Center is not None:
                return self._Shape_Triple(Center, [0.0, 0.0, 0.0])
            return [self._Number(Shape.get('X', 0.0)), self._Number(Shape.get('Y', 0.0)), self._Number(Shape.get('Z', 0.0))]
        except Exception:
            return [0.0, 0.0, 0.0]

    def _Shape_Rotation(self, Shape, Degrees=True):
        try:
            if not isinstance(Shape, dict):
                return [0.0, 0.0, 0.0]
            Rotation = Shape.get('Rotation', None)
            if Rotation is not None:
                RX, RY, RZ = self._Normalize_Rotation(Rotation=Rotation, Degrees=Degrees)
            else:
                RX, RY, RZ = self._Normalize_Rotation(RX=Shape.get('RX', 0.0), RY=Shape.get('RY', 0.0), RZ=Shape.get('RZ', 0.0), Degrees=Degrees)
            return [RX, RY, RZ]
        except Exception:
            return [0.0, 0.0, 0.0]

    def _Shape_Size(self, Shape):
        try:
            if not isinstance(Shape, dict):
                return [1.0, 1.0, 1.0]
            Minimum = Shape.get('Minimum', Shape.get('Min', None))
            Maximum = Shape.get('Maximum', Shape.get('Max', None))
            if Minimum is not None and Maximum is not None:
                Min_Value = self._Shape_Triple(Minimum, [0.0, 0.0, 0.0])
                Max_Value = self._Shape_Triple(Maximum, [1.0, 1.0, 1.0])
                return [abs(Max_Value[0] - Min_Value[0]), abs(Max_Value[1] - Min_Value[1]), abs(Max_Value[2] - Min_Value[2])]
            Size = Shape.get('Size', Shape.get('S', None))
            if Size is not None:
                return self._Shape_Triple(Size, [1.0, 1.0, 1.0])
            return [self._Number(Shape.get('Width', Shape.get('W', 1.0))), self._Number(Shape.get('Depth', Shape.get('D', Shape.get('Length', 1.0)))), self._Number(Shape.get('Height', Shape.get('H', 1.0)))]
        except Exception:
            return [1.0, 1.0, 1.0]

    def Add_Shape(self, Shape, Name=False, Color=None, Opacity=None, Edge_Color=None, Edge_Opacity=None, Degrees=True):
        try:
            if isinstance(Shape, str):
                Lower = Shape.lower()
                if Lower.endswith('.obj'):
                    return self.Add_OBJ(Shape, Name=Name, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity)
                if Lower.endswith('.stl'):
                    return self.Add_STL(Shape, Name=Name, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity)
                return False
            Data = dict(Shape) if isinstance(Shape, dict) else Shape.To_Dict(Numpy=False) if hasattr(Shape, 'To_Dict') else {}
            Type_Text = self._Shape_Type(Data, 'Box').strip().upper().replace(' ', '_')
            Center = self._Shape_Center(Data)
            Minimum = Data.get('Minimum', Data.get('Min', None))
            Maximum = Data.get('Maximum', Data.get('Max', None))
            if Minimum is not None and Maximum is not None:
                Min_Value = self._Shape_Triple(Minimum, [0.0, 0.0, 0.0])
                Max_Value = self._Shape_Triple(Maximum, [1.0, 1.0, 1.0])
                Center = [(Min_Value[0] + Max_Value[0]) * 0.5, (Min_Value[1] + Max_Value[1]) * 0.5, (Min_Value[2] + Max_Value[2]) * 0.5]
            Rotation = self._Shape_Rotation(Data, Degrees=Degrees)
            Scale = Data.get('Scale', None)
            if Type_Text in ['POLYLINE_3D', 'ARC_3D', 'PATH_3D']:
                from .X_Shapes import Region
                Geometry = Shape if hasattr(Shape, 'Sample') else Region.From_Dict(Data)
                Points = Geometry.Points if Type_Text == 'POLYLINE_3D' else Geometry.Sample(Step=max(float(Geometry.Length()) / 1024.0, 1e-9), Numpy=False)
                if Type_Text == 'POLYLINE_3D' and bool(Geometry.Closed) and len(Points) > 1 and not np.array_equal(Points[0], Points[-1]):
                    Points = list(Points) + [Points[0]]
                Object_Id = self._Add_Wire_Points_3D(Points, Object_Type=Geometry._Type, Name=Name, Color=Color, Opacity=Opacity, Line_Width=Data.get('Line_Width', Data.get('Thickness', 2.0)), Closed=False, Rotation=Rotation, Scale=Scale, Degrees=True)
                if Object_Id in self._Objects:
                    self._Objects[Object_Id]['Data']['Source_Region'] = Geometry.To_Dict(Numpy=False)
                return Object_Id
            if Type_Text in ['POINT', 'POINT_3D']:
                Radius = Data.get('Radius', Data.get('Size', 4.0))
                return self.Add_Point_3D(Center=Center, Radius=Radius, Name=Name, Color=Color, Opacity=Opacity, X=None, Y=None, Z=None, Rotation=Rotation, Scale=Scale, Segments=Data.get('Segments', 18), Line_Width=Data.get('Line_Width', Data.get('Thickness', 3.0)), Degrees=True)
            if Type_Text in ['CROSS', 'CROSS_3D']:
                return self.Add_Cross_3D(Center=Center, Size=Data.get('Size', Data.get('Scale', 25.0)), Name=Name, Color=Color, Opacity=Opacity, Line_Width=Data.get('Line_Width', Data.get('Thickness', 3.0)), Rotation=Rotation, Scale=Scale, Degrees=True)
            if Type_Text in ['LINE', 'LINE_3D']:
                return self.Add_Line_3D(Points=Data.get('Points', None), X1=Data.get('X1', None), Y1=Data.get('Y1', None), Z1=Data.get('Z1', None), X2=Data.get('X2', None), Y2=Data.get('Y2', None), Z2=Data.get('Z2', None), Name=Name, Color=Color, Opacity=Opacity, Line_Width=Data.get('Line_Width', Data.get('Thickness', 3.0)), Radius=Data.get('Radius', Data.get('Size', 4.0)), Rotation=Rotation, Scale=Scale, Degrees=True)
            if Type_Text in ['ARROW', 'ARROW_3D']:
                return self.Add_Arrow_3D(Points=Data.get('Points', None), X1=Data.get('X1', None), Y1=Data.get('Y1', None), Z1=Data.get('Z1', None), X2=Data.get('X2', None), Y2=Data.get('Y2', None), Z2=Data.get('Z2', None), Name=Name, Color=Color, Opacity=Opacity, Line_Width=Data.get('Line_Width', Data.get('Thickness', 3.0)), Radius=Data.get('Radius', Data.get('Size', 4.0)), Rotation=Rotation, Scale=Scale, Degrees=True)
            if Type_Text in ['PLANE', 'PLANE_3D']:
                return self.Add_Plane_3D(Points=Data.get('Points', None), Center=Center, Normal=Data.get('Normal', None), Axis_X=Data.get('Axis_X', None), Width=Data.get('Width', Data.get('W', 1.0)), Height=Data.get('Height', Data.get('H', 1.0)), Name=Name, Color=Color, Opacity=Opacity, Line_Width=Data.get('Line_Width', Data.get('Thickness', 2.0)), Fill=Data.get('Fill', False), Wireframe=Data.get('Wireframe', None), Rotation=Rotation, Scale=Scale, Degrees=True)
            if Type_Text in ['SHAPE', 'SHAPE_3D']:
                return self.Add_Shape_3D(Points=Data.get('Boundary', Data.get('Points', None)), Center=Center, Name=Name, Color=Color, Opacity=Opacity, Line_Width=Data.get('Line_Width', Data.get('Thickness', 2.0)), Radius=Data.get('Radius', Data.get('Size', 4.0)), Fill=Data.get('Fill', False), Wireframe=Data.get('Wireframe', None), Rotation=Rotation, Scale=Scale, Degrees=True)
            if Type_Text in ['SPHERE', 'BALL']:
                return self.Add_Sphere(Center=Center, Radius=Data.get('Radius', 1.0), Name=Name, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Rotation=Rotation, Scale=Scale, Segments=Data.get('Segments', 48), Degrees=True)
            if Type_Text in ['CYLINDER', 'TUBE']:
                return self.Add_Cylinder(Center=Center, Radius=Data.get('Radius', 1.0), Height=Data.get('Height', Data.get('Length', 1.0)), Axis=Data.get('Axis', 'Z'), Name=Name, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Rotation=Rotation, Scale=Scale, Segments=Data.get('Segments', 48), Degrees=True)
            Size = self._Shape_Size(Data)
            return self.Add_Box(Center=Center, Size=Size, Name=Name, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Rotation=Rotation, Scale=Scale, Degrees=True)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Shape -> {E}')
            return False

    def Update_Shape(self, Object_Id, Shape, Refresh=True, Degrees=True):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            Name = Object.get('Name', False)
            Visible = bool(Object.get('Visible', True))
            self.Delete_Object(Object_Id, Render=False)
            New_Id = self.Add_Shape(Shape, Name=Name, Degrees=Degrees)
            if New_Id not in [False, None] and not Visible:
                self.Object_Visible(New_Id, False)
            if Refresh:
                self._Render_Soon()
            return New_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Update_Shape -> {E}')
            return False

    def Object_Get_Shape(self, Object_Id):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            Transform = self.Object_Transform(Object_Id, Degrees=True)
            if not isinstance(Transform, dict):
                return False
            Translation = list(Transform.get('Translation', [0.0, 0.0, 0.0]))
            Rotation = list(Transform.get('Rotation', [0.0, 0.0, 0.0]))
            Scale = list(Transform.get('Scale', [1.0, 1.0, 1.0]))
            Data = Object.get('Data', {}) if isinstance(Object.get('Data', {}), dict) else {}
            Type_Text = Object.get('Type')
            if Type_Text in ['Polyline_3D', 'Arc_3D', 'Path_3D']:
                Points = np.asarray(Data.get('Points', []), dtype=np.float64).reshape((-1, 3))
                Points = self._Transform_Point_Array(Object, Points, DType='float64').tolist()
                return {'Type':'Polyline_3D', 'Source_Type':Type_Text, 'Points':Points, 'Preview':True, 'Line_Width':Data.get('Line_Width', 2.0), 'Source_Region':Data.get('Source_Region', {})}
            if Type_Text == 'Box':
                Width = self._Number(Data.get('Width', Data.get('Size', [1.0, 1.0, 1.0])[0] if isinstance(Data.get('Size', None), (list, tuple)) else 1.0)) * Scale[0]
                Depth = self._Number(Data.get('Depth', Data.get('Size', [1.0, 1.0, 1.0])[1] if isinstance(Data.get('Size', None), (list, tuple)) else 1.0)) * Scale[1]
                Height = self._Number(Data.get('Height', Data.get('Size', [1.0, 1.0, 1.0])[2] if isinstance(Data.get('Size', None), (list, tuple)) else 1.0)) * Scale[2]
                return {'Type': 'Box', 'Center': Translation, 'Size': [Width, Depth, Height], 'Rotation': Rotation}
            if Type_Text == 'Point_3D':
                Radius = self._Number(Data.get('Radius', Data.get('Size', 4.0))) * max(Scale)
                return {'Type': 'Point_3D', 'Center': Translation, 'Radius': Radius, 'Size': Radius, 'Line_Width': Data.get('Line_Width', 3.0), 'Rotation': Rotation}
            if Type_Text == 'Cross_3D':
                Size = self._Number(Data.get('Size', 25.0)) * max(Scale)
                return {'Type': 'Cross_3D', 'Center': Translation, 'Size': Size, 'Line_Width': Data.get('Line_Width', 3.0), 'Rotation': Rotation}
            if Type_Text == 'Line_3D':
                Points = np.asarray(Data.get('Points', [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]), dtype=np.float64).reshape((-1, 3))
                Points = self._Transform_Point_Array(Object, Points[:2], DType='float64').tolist()
                return {'Type': 'Line_3D', 'Points': Points, 'Center': Translation, 'Line_Width': Data.get('Line_Width', 3.0), 'Radius': Data.get('Radius', Data.get('Size', 4.0)), 'Size': Data.get('Radius', Data.get('Size', 4.0)), 'Rotation': Rotation}
            if Type_Text == 'Arrow_3D':
                Points = np.asarray(Data.get('Points', [[0.0, 0.0, 0.0], [0.0, 0.0, 0.0]]), dtype=np.float64).reshape((-1, 3))
                Points = self._Transform_Point_Array(Object, Points[:2], DType='float64').tolist()
                return {'Type': 'Arrow_3D', 'Points': Points, 'Center': Translation, 'Line_Width': Data.get('Line_Width', 3.0), 'Radius': Data.get('Radius', Data.get('Size', 4.0)), 'Size': Data.get('Radius', Data.get('Size', 4.0)), 'Rotation': Rotation}
            if Type_Text in ['Plane_3D', 'Shape_3D']:
                Points = np.asarray(Data.get('Points', []), dtype=np.float64).reshape((-1, 3))
                Points = self._Transform_Point_Array(Object, Points, DType='float64').tolist() if Points.shape[0] > 0 else []
                Return = {'Type': Type_Text, 'Points': Points, 'Center': Translation, 'Line_Width': Data.get('Line_Width', 2.0), 'Radius': Data.get('Radius', Data.get('Size', 4.0)), 'Size': Data.get('Radius', Data.get('Size', 4.0)), 'Fill':bool(Data.get('Fill', False)), 'Wireframe':Data.get('Wireframe', None), 'Rotation': Rotation}
                if Type_Text == 'Shape_3D':
                    Return['Boundary'] = Points
                return Return
            if Type_Text == 'Cylinder':
                Axis = str(Data.get('Axis', 'Z')).strip().upper()
                Axis_Index = 2 if Axis == 'Z' else 1 if Axis == 'Y' else 0
                Radial = [0, 1, 2]
                Radial.remove(Axis_Index)
                Radius = self._Number(Data.get('Radius', 1.0)) * max(Scale[Radial[0]], Scale[Radial[1]])
                Height = self._Number(Data.get('Height', 1.0)) * Scale[Axis_Index]
                return {'Type': 'Cylinder', 'Center': Translation, 'Radius': Radius, 'Height': Height, 'Axis': Axis, 'Rotation': Rotation}
            if Type_Text == 'Sphere':
                Radius = self._Number(Data.get('Radius', 1.0)) * max(Scale)
                return {'Type': 'Sphere', 'Center': Translation, 'Radius': Radius, 'Rotation': Rotation}
            if Type_Text in ['STL', 'OBJ']:
                return {'Type': 'Mesh', 'Source': Data.get('Source'), 'Translation': Translation, 'Rotation': Rotation, 'Scale': Scale}
            return False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Object_Get_Shape -> {E}')
            return False

    def Get_Shape(self, Object_Id):
        try:
            return self.Object_Get_Shape(Object_Id)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get_Shape -> {E}')
            return False

    def Shape(self, Object_Id):
        try:
            return self.Get_Shape(Object_Id)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape -> {E}')
            return False

    def _Render_Object(self, Object_Id):
        try:
            if Object_Id not in self._Objects:
                return False
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render_Object -> {E}')
            return False

    def Add_Box(self, Center=None, Size=None, Width=None, Depth=None, Height=None, Name=False, Color=None, Opacity=None, Edge_Color=None, Edge_Opacity=None, X=None, Y=None, Z=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True, Wireframe=None, Line_Width=None):
        try:
            if Center is not None:
                X, Y, Z = Center[0], Center[1], Center[2]
            X = 0.0 if X is None else X
            Y = 0.0 if Y is None else Y
            Z = 0.0 if Z is None else Z
            if Size is not None:
                Width, Depth, Height = Size[0], Size[1], Size[2]
            Width = 1.0 if Width is None else Width
            Depth = 1.0 if Depth is None else Depth
            Height = 1.0 if Height is None else Height
            Source = Scene_Geometry.Cube_Source()
            Source.SetXLength(float(Width))
            Source.SetYLength(float(Depth))
            Source.SetZLength(float(Height))
            Source.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Source.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Wireframe=Wireframe, Line_Width=Line_Width)
            Transform = self._Apply_Actor_Transform(Actor, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, 'Box', Name=Name, Data={'Width': Width, 'Depth': Depth, 'Height': Height}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Box -> {E}')
            return False

    def Add_Point_3D(self, Center=None, Radius=4.0, Name=False, Color=None, Opacity=None, X=None, Y=None, Z=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Segments=18, Size=None, Line_Width=3.0, Degrees=True):
        try:
            if Center is not None:
                X, Y, Z = Center[0], Center[1], Center[2]
            X = 0.0 if X is None else X
            Y = 0.0 if Y is None else Y
            Z = 0.0 if Z is None else Z
            Radius = Size if Size not in [None, False, ''] else Radius
            Radius = max(0.000001, float(Radius))
            Source = Scene_Geometry.Sphere_Source()
            Source.SetRadius(float(Radius))
            Source.SetThetaResolution(max(6, int(Segments)))
            Source.SetPhiResolution(max(6, int(Segments)))
            Source.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Source.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity)
            Transform = self._Apply_Actor_Transform(Actor, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, 'Point_3D', Name=Name, Data={'Radius': Radius, 'Size': Radius, 'Line_Width': max(1.0, float(Line_Width))}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Point_3D -> {E}')
            return False

    def Add_Cross_3D(self, Center=None, Size=25.0, Name=False, Color=None, Opacity=None, X=None, Y=None, Z=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Line_Width=3.0, Axis_Colors=None, Degrees=True):
        try:
            if Center is not None:
                X, Y, Z = Center[0], Center[1], Center[2]
            X = 0.0 if X is None else X
            Y = 0.0 if Y is None else Y
            Z = 0.0 if Z is None else Z
            Size = max(0.000001, float(Size))
            Half = Size * 0.5
            Line_Width = max(1.0, float(Line_Width))
            Colors = Axis_Colors if isinstance(Axis_Colors, (list, tuple)) and len(Axis_Colors) >= 3 else ['#ef4444', '#22c55e', '#3b82f6']
            Points = Scene_Geometry.Points()
            Lines = Scene_Geometry.Cells()
            Cell_Colors = Scene_Geometry.Array()
            Cell_Colors.SetName('Axis_Colors')
            Cell_Colors.SetNumberOfComponents(3)
            Axis_List = [([-Half, 0.0, 0.0], [Half, 0.0, 0.0], Colors[0]), ([0.0, -Half, 0.0], [0.0, Half, 0.0], Colors[1]), ([0.0, 0.0, -Half], [0.0, 0.0, Half], Colors[2])]
            for P1, P2, Axis_Color in Axis_List:
                Start = Points.InsertNextPoint(float(P1[0]), float(P1[1]), float(P1[2]))
                End = Points.InsertNextPoint(float(P2[0]), float(P2[1]), float(P2[2]))
                Line = Scene_Geometry.Cell()
                Line.GetPointIds().SetId(0, Start)
                Line.GetPointIds().SetId(1, End)
                Lines.InsertNextCell(Line)
                RGB = self._RGB(Axis_Color, Axis_Color)
                Cell_Colors.InsertNextTuple3(int(max(0, min(255, round(RGB[0] * 255.0)))), int(max(0, min(255, round(RGB[1] * 255.0)))), int(max(0, min(255, round(RGB[2] * 255.0)))))
            Poly = Scene_Geometry.Poly()
            Poly.SetPoints(Points)
            Poly.SetLines(Lines)
            Poly.GetCellData().SetScalars(Cell_Colors)
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputData(Poly)
            Mapper.SetScalarModeToUseCellData()
            Mapper.ScalarVisibilityOn()
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            Property = Actor.GetProperty()
            Property.SetOpacity(float(self._Model_Opacity if Opacity is None else Opacity))
            Property.SetLineWidth(Line_Width)
            try:
                Property.SetAmbient(1.0)
                Property.SetDiffuse(0.0)
                Property.SetSpecular(0.0)
                Property.LightingOff()
            except Exception:
                pass
            Transform = self._Apply_Actor_Transform(Actor, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, 'Cross_3D', Name=Name, Data={'Size': Size, 'Line_Width': Line_Width, 'Axis_Colors': list(Colors)}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Cross_3D -> {E}')
            return False

    def Add_Line_3D(self, Point_A=None, Point_B=None, Name=False, Color=None, Opacity=None, Line_Width=3.0, Points=None, X1=None, Y1=None, Z1=None, X2=None, Y2=None, Z2=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Radius=None, Size=None, Degrees=True):
        try:
            if Points is not None and isinstance(Points, (list, tuple, np.ndarray)) and len(Points) >= 2:
                Point_A = Points[0]
                Point_B = Points[1]
            if Point_A is None:
                Point_A = [0.0 if X1 is None else X1, 0.0 if Y1 is None else Y1, 0.0 if Z1 is None else Z1]
            if Point_B is None:
                Point_B = [100.0 if X2 is None else X2, 0.0 if Y2 is None else Y2, 0.0 if Z2 is None else Z2]
            P1 = np.asarray(Point_A, dtype=np.float64).reshape(3)
            P2 = np.asarray(Point_B, dtype=np.float64).reshape(3)
            Center = (P1 + P2) * 0.5
            Local = np.vstack((P1 - Center, P2 - Center)).astype(np.float64)
            Source = Scene_Geometry.Line_Source()
            Source.SetPoint1(float(Local[0, 0]), float(Local[0, 1]), float(Local[0, 2]))
            Source.SetPoint2(float(Local[1, 0]), float(Local[1, 1]), float(Local[1, 2]))
            Source.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Source.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            Line_Width = max(1.0, float(Line_Width))
            Radius = Size if Size not in [None, False, ''] else Radius
            Radius = 4.0 if Radius in [None, False, ''] else max(0.000001, float(Radius))
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Line_Width=Line_Width)
            Transform = self._Apply_Actor_Transform(Actor, X=float(Center[0]), Y=float(Center[1]), Z=float(Center[2]), RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, 'Line_3D', Name=Name, Data={'Points': Local, 'Line_Width': Line_Width, 'Radius': Radius, 'Size': Radius}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Line_3D -> {E}')
            return False

    def Add_Arrow_3D(self, Point_A=None, Point_B=None, Name=False, Color=None, Opacity=None, Line_Width=3.0, Points=None, X1=None, Y1=None, Z1=None, X2=None, Y2=None, Z2=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Radius=None, Size=None, Degrees=True):
        try:
            if Points is not None and isinstance(Points, (list, tuple, np.ndarray)) and len(Points) >= 2:
                Point_A = Points[0]
                Point_B = Points[1]
            if Point_A is None:
                Point_A = [0.0 if X1 is None else X1, 0.0 if Y1 is None else Y1, 0.0 if Z1 is None else Z1]
            if Point_B is None:
                Point_B = [100.0 if X2 is None else X2, 0.0 if Y2 is None else Y2, 0.0 if Z2 is None else Z2]
            P1 = np.asarray(Point_A, dtype=np.float64).reshape(3)
            P2 = np.asarray(Point_B, dtype=np.float64).reshape(3)
            Center = (P1 + P2) * 0.5
            Local = np.vstack((P1 - Center, P2 - Center)).astype(np.float64)
            Direction = Local[1] - Local[0]
            Length = float(np.linalg.norm(Direction))
            if Length <= 0.000001:
                return self.Add_Point_3D(Center=Center, Radius=Size if Size not in [None, False, ''] else Radius, Name=Name, Color=Color, Opacity=Opacity, Rotation=Rotation, Scale=Scale, Line_Width=Line_Width, Degrees=Degrees)
            Unit_X = Direction / Length
            Reference = np.asarray([0.0, 0.0, 1.0], dtype=np.float64)
            if abs(float(np.dot(Unit_X, Reference))) > 0.92:
                Reference = np.asarray([0.0, 1.0, 0.0], dtype=np.float64)
            Unit_Z = np.cross(Unit_X, Reference)
            Unit_Z = Unit_Z / max(float(np.linalg.norm(Unit_Z)), 0.000001)
            Unit_Y = np.cross(Unit_Z, Unit_X)
            Unit_Y = Unit_Y / max(float(np.linalg.norm(Unit_Y)), 0.000001)
            Line_Width = max(1.0, float(Line_Width))
            Radius = Size if Size not in [None, False, ''] else Radius
            Radius = 4.0 if Radius in [None, False, ''] else max(0.000001, float(Radius))
            Source = Scene_Geometry.Arrow_Source()
            Source.SetShaftRadius(max(0.000001, float(Radius) * 0.2))
            Source.SetTipRadius(max(0.000001, float(Radius) * 0.95))
            Source.SetTipLength(max(0.16, min(0.65, float(Radius) * 4.0 / Length)))
            Source.SetShaftResolution(16)
            Source.SetTipResolution(24)
            Matrix = Scene_Geometry.Matrix()
            for Row in range(4):
                for Column in range(4):
                    Matrix.SetElement(Row, Column, 1.0 if Row == Column else 0.0)
            for Index, Axis in enumerate([Unit_X * Length, Unit_Y, Unit_Z]):
                Matrix.SetElement(0, Index, float(Axis[0]))
                Matrix.SetElement(1, Index, float(Axis[1]))
                Matrix.SetElement(2, Index, float(Axis[2]))
            Matrix.SetElement(0, 3, float(Local[0, 0]))
            Matrix.SetElement(1, 3, float(Local[0, 1]))
            Matrix.SetElement(2, 3, float(Local[0, 2]))
            Transform = Scene_Geometry.Transform()
            Transform.SetMatrix(Matrix)
            Filter = Scene_Geometry.Filter()
            Filter.SetInputConnection(Source.GetOutputPort())
            Filter.SetTransform(Transform)
            Filter.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Filter.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Line_Width=Line_Width)
            Transform_Data = self._Apply_Actor_Transform(Actor, X=float(Center[0]), Y=float(Center[1]), Z=float(Center[2]), RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, 'Arrow_3D', Name=Name, Data={'Points': Local, 'Line_Width': Line_Width, 'Radius': Radius, 'Size': Radius}, Transform=Transform_Data)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Arrow_3D -> {E}')
            return False

    def _Add_Wire_Points_3D(self, Points, Object_Type='Shape_3D', Name=False, Color=None, Opacity=None, Line_Width=2.0, Radius=4.0, Closed=True, Center=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True, Fill=False, Wireframe=None, Edge_Color=None, Edge_Opacity=None):
        try:
            Point_Array = np.asarray(Points if Points is not None else [], dtype=np.float64).reshape((-1, 3))
            if Point_Array.shape[0] < 2:
                Center_Value = np.asarray(Center if Center is not None else [0.0, 0.0, 0.0], dtype=np.float64).reshape(3)
                return self.Add_Point_3D(Center=Center_Value, Radius=Radius, Name=Name, Color=Color, Opacity=Opacity, Rotation=Rotation, Scale=Scale, Line_Width=Line_Width, Degrees=Degrees)
            Center_Value = np.mean(Point_Array, axis=0) if Center is None else np.asarray(Center, dtype=np.float64).reshape(3)
            Local = Point_Array - Center_Value
            Mesh_Points = Scene_Geometry.Points()
            for Point in Local:
                Mesh_Points.InsertNextPoint(float(Point[0]), float(Point[1]), float(Point[2]))
            Polyline = Scene_Geometry.Cell()
            Count = int(Point_Array.shape[0]) + (1 if Closed else 0)
            Polyline.GetPointIds().SetNumberOfIds(Count)
            for Index in range(int(Point_Array.shape[0])):
                Polyline.GetPointIds().SetId(Index, Index)
            if Closed:
                Polyline.GetPointIds().SetId(Count - 1, 0)
            Cells = Scene_Geometry.Cells()
            Cells.InsertNextCell(Polyline)
            Poly = Scene_Geometry.Poly()
            Poly.SetPoints(Mesh_Points)
            Poly.SetLines(Cells)
            Fill_Value = bool(Fill) and not bool(Wireframe) and int(Point_Array.shape[0]) >= 3
            if Fill_Value:
                Polygon = Scene_Geometry.Cell()
                Polygon.GetPointIds().SetNumberOfIds(int(Point_Array.shape[0]))
                for Index in range(int(Point_Array.shape[0])):
                    Polygon.GetPointIds().SetId(Index, Index)
                Polys = Scene_Geometry.Cells()
                Polys.InsertNextCell(Polygon)
                Poly.SetPolys(Polys)
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputData(Poly)
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            Line_Width = max(1.0, float(Line_Width))
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Line_Width=Line_Width, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Wireframe=Wireframe)
            Transform = self._Apply_Actor_Transform(Actor, X=float(Center_Value[0]), Y=float(Center_Value[1]), Z=float(Center_Value[2]), RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, Object_Type, Name=Name, Data={'Points': Local, 'Line_Width': Line_Width, 'Radius': Radius, 'Size': Radius, 'Fill':bool(Fill_Value), 'Wireframe':Wireframe}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Add_Wire_Points_3D -> {E}')
            return False

    def Add_Plane_3D(self, Points=None, Center=None, Normal=None, Axis_X=None, Width=1.0, Height=1.0, Name=False, Color=None, Opacity=None, Line_Width=2.0, Radius=4.0, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True, Fill=False, Wireframe=None):
        try:
            if Points is None or len(Points) < 2:
                Center_Value = np.asarray(Center if Center is not None else [0.0, 0.0, 0.0], dtype=np.float64).reshape(3)
                Normal_Value = np.asarray(Normal if Normal is not None else [0.0, 0.0, 1.0], dtype=np.float64).reshape(3)
                Axis_X_Value = np.asarray(Axis_X if Axis_X is not None else [1.0, 0.0, 0.0], dtype=np.float64).reshape(3)
                Normal_Value = Normal_Value / max(1e-12, float(np.linalg.norm(Normal_Value)))
                Axis_X_Value = Axis_X_Value - Normal_Value * float(np.dot(Axis_X_Value, Normal_Value))
                Axis_X_Value = Axis_X_Value / max(1e-12, float(np.linalg.norm(Axis_X_Value)))
                Axis_Y_Value = np.cross(Normal_Value, Axis_X_Value)
                Half_W = 0.5 * float(Width)
                Half_H = 0.5 * float(Height)
                Points = [Center_Value - Axis_X_Value * Half_W - Axis_Y_Value * Half_H, Center_Value + Axis_X_Value * Half_W - Axis_Y_Value * Half_H, Center_Value + Axis_X_Value * Half_W + Axis_Y_Value * Half_H, Center_Value - Axis_X_Value * Half_W + Axis_Y_Value * Half_H]
            return self._Add_Wire_Points_3D(Points, Object_Type='Plane_3D', Name=Name, Color=Color, Opacity=Opacity, Line_Width=Line_Width, Radius=Radius, Closed=True, Center=Center, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees, Fill=Fill, Wireframe=Wireframe)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Plane_3D -> {E}')
            return False

    def Add_Shape_3D(self, Points=None, Center=None, Name=False, Color=None, Opacity=None, Line_Width=2.0, Radius=4.0, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Degrees=True, Fill=False, Wireframe=None):
        try:
            return self._Add_Wire_Points_3D(Points, Object_Type='Shape_3D', Name=Name, Color=Color, Opacity=Opacity, Line_Width=Line_Width, Radius=Radius, Closed=True, Center=Center, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees, Fill=Fill, Wireframe=Wireframe)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Shape_3D -> {E}')
            return False

    def Add_Sphere(self, Center=None, Radius=1.0, Name=False, Color=None, Opacity=None, Edge_Color=None, Edge_Opacity=None, X=None, Y=None, Z=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Segments=48, Degrees=True):
        try:
            if Center is not None:
                X, Y, Z = Center[0], Center[1], Center[2]
            X = 0.0 if X is None else X
            Y = 0.0 if Y is None else Y
            Z = 0.0 if Z is None else Z
            Source = Scene_Geometry.Sphere_Source()
            Source.SetRadius(float(Radius))
            Source.SetThetaResolution(int(Segments))
            Source.SetPhiResolution(int(Segments))
            Source.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Source.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity)
            Transform = self._Apply_Actor_Transform(Actor, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, 'Sphere', Name=Name, Data={'Radius': Radius}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Sphere -> {E}')
            return False

    def Add_Cylinder(self, Center=None, Radius=1.0, Height=1.0, Axis='Z', Name=False, Color=None, Opacity=None, Edge_Color=None, Edge_Opacity=None, X=None, Y=None, Z=None, RX=0.0, RY=0.0, RZ=0.0, Rotation=None, Scale=None, Segments=48, Degrees=True):
        try:
            if Center is not None:
                X, Y, Z = Center[0], Center[1], Center[2]
            X = 0.0 if X is None else X
            Y = 0.0 if Y is None else Y
            Z = 0.0 if Z is None else Z
            Source = Scene_Geometry.Cylinder_Source()
            Source.SetRadius(float(Radius))
            Source.SetHeight(float(Height))
            Source.SetResolution(int(Segments))
            Source.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Source.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity)
            Axis_Text = str(Axis).upper()
            if Axis_Text == 'X':
                RY += 90
            elif Axis_Text == 'Y':
                RX += 90
            Transform = self._Apply_Actor_Transform(Actor, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Rotation=Rotation, Scale=Scale, Degrees=Degrees)
            return self._Register_Object(Actor, 'Cylinder', Name=Name, Data={'Radius': Radius, 'Height': Height, 'Axis': Axis}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Cylinder -> {E}')
            return False

    def _Add_Poly_File(self, Reader, Source, Type, Name=False, Color=None, Opacity=None, Edge_Color=None, Edge_Opacity=None, Wireframe=None, Line_Width=None, X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Scale=None):
        try:
            if not os.path.exists(str(Source)):
                raise FileNotFoundError(str(Source))
            Reader.SetFileName(str(Source))
            Reader.Update()
            Mapper = Scene_Geometry.Mapper()
            Mapper.SetInputConnection(Reader.GetOutputPort())
            Actor = Scene_Geometry.Actor()
            Actor.SetMapper(Mapper)
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Wireframe=Wireframe, Line_Width=Line_Width)
            Transform = self._Apply_Actor_Transform(Actor, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Scale=Scale)
            return self._Register_Object(Actor, Type, Name=Name, Data={'Source': str(Source)}, Transform=Transform)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Add_Poly_File -> {E}')
            return False

    def Add_STL(self, Source, Name=False, Wireframe=None, Edges=None, Edge_Color=None, Edge_Opacity=None, Edge_Limit=None, Color=None, Opacity=None, Side=None, X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Scale=None):
        try:
            return self._Add_Poly_File(Scene_Geometry.STL_Reader(), Source, 'STL', Name=Name, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Wireframe=Wireframe, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Scale=Scale)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_STL -> {E}')
            return False

    def Add_OBJ(self, Source, Name=False, Edges=True, Edge_Color=None, Edge_Opacity=None, Edge_Limit=None, X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Scale=None):
        try:
            return self._Add_Poly_File(Scene_Geometry.OBJ_Reader(), Source, 'OBJ', Name=Name, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Scale=Scale)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_OBJ -> {E}')
            return False

    def Add_GLTF(self, Source, Name=False, Color=None, Opacity=None, Side=None, X=0.0, Y=0.0, Z=0.0, RX=0.0, RY=0.0, RZ=0.0, Scale=None):
        try:
            Reader_Class = getattr(Scene_Geometry, 'GLTF_Reader', None)
            if Reader_Class is None:
                raise RuntimeError('GLTF_Reader is not available in this GL build')
            return self._Add_Poly_File(Reader_Class(), Source, 'GLTF', Name=Name, Color=Color, Opacity=Opacity, X=X, Y=Y, Z=Z, RX=RX, RY=RY, RZ=RZ, Scale=Scale)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_GLTF -> {E}')
            return False

    def Delete_Object(self, Object_Id, Render=True):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            if (self._Shape_Arrow_Config or {}).get('Object_Id') == Object_Id:
                self._Shape_Arrows_Clear()
            Camera_State = self._Camera_Preserve_Start()
            self._LOD_Remove(Object_Id)
            Actor = Object.get('Actor')
            if Actor is not None and self._Renderer is not None:
                self._Renderer.RemoveActor(Actor)
            del self._Objects[Object_Id]
            if self._Selected_Object == Object_Id:
                self._Selected_Object = None
                self._Selected_Original = None
                self._Selected_Face = None
            self._Camera_Preserve_End(Camera_State)
            if Render:
                self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete_Object -> {E}')
            return False

    def Object_Visible(self, Object_Id, Value=None):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            if Value is None:
                return bool(Object.get('Visible', True))
            if not bool(Value) and (self._Shape_Arrow_Config or {}).get('Object_Id') == Object_Id:
                self._Shape_Arrows_Suspend()
            Object['Visible'] = bool(Value)
            Object['Actor'].SetVisibility(1 if Value else 0)
            self._LOD_Sync_Bounds()
            self._Render_Soon()
            return bool(Value)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Object_Visible -> {E}')
            return False

    def Object_Pickable(self, Object_Id, Value=None):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            Actor = Object.get('Actor')
            if Actor is None:
                return False
            if Value is None:
                try:
                    return bool(Actor.GetPickable())
                except Exception:
                    return True
            if bool(Value):
                Actor.PickableOn()
            else:
                Actor.PickableOff()
            return bool(Value)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Object_Pickable -> {E}')
            return False

    def Show_Object(self, Object_Id):
        return self.Object_Visible(Object_Id, True)

    def Hide_Object(self, Object_Id):
        return self.Object_Visible(Object_Id, False)

    def Toggle_Object(self, Object_Id):
        try:
            return self.Object_Visible(Object_Id, not self.Object_Visible(Object_Id))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Toggle_Object -> {E}')
            return False

    def Visible(self, Object_Id, Value=None):
        return self.Object_Visible(Object_Id, Value)

    def Toggle_Visible(self, Object_Id):
        return self.Toggle_Object(Object_Id)

    def Manipulate(self, Object_Id=None):
        try:
            Value = None if Object_Id in [False, None, '', 'None'] else int(Object_Id)
            if Value is not None and Value not in self._Objects:
                Value = None
            self._Manipulate_Object_Id = Value
            self._Manipulate_Shape_Id = Value
            if Value is not None:
                self._Select_Object(Value)
            else:
                self.Deselect(Render=False)
            self._Update_Axes_Size()
            self._Render_Soon()
            return self._Manipulate_Object_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Manipulate -> {E}')
            return False

    def Stop_Object_Manipulation(self, Object_Id=None):
        # Drop pending Ctrl input before a caller restores its own geometry snapshot.
        try:
            if self._Interaction_Mode not in ['Object_Move', 'Object_Rotate']:
                return False
            if Object_Id is not None and str(Object_Id) != str(self._Manipulate_Start_Object_Id):
                return False
            self._Interaction_Mode = None
            self._Manipulate_Start_Object_Id = None
            self._Interaction_Stop()
            self._Mouse_Moved = False
            self._Mouse_Rotate_Pivot_Clear(Render=False)
            self._Interaction_Point_Reduce_Stop()
            self._Mouse_Capture_End()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Stop_Object_Manipulation -> {E}')
            return False

    def Manipulate_Object(self, Object_Id=None):
        try:
            return self.Manipulate(Object_Id)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Manipulate_Object -> {E}')
            return False

    def Manipulate_Shape(self, Object_Id=None):
        try:
            return self.Manipulate(Object_Id)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Manipulate_Shape -> {E}')
            return False

    def Full_Scene_Mouse(self):
        try:
            return self.Manipulate()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Full_Scene_Mouse -> {E}')
            return False

    def Object(self, Object_Id=False):
        try:
            if Object_Id in [False, None, '']:
                return self._Objects
            return self._Objects.get(Object_Id)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Object -> {E}')
            return None

    def Objects(self):
        try:
            Return = {}
            for Object_Id, Object in self._Objects.items():
                Actor = Object.get('Actor')
                Return[Object_Id] = {'ID': Object_Id, 'Name': Object.get('Name'), 'Type': Object.get('Type'), 'Visible': Object.get('Visible'), 'Transform': deepcopy(Object.get('Transform', {})), 'Bounds': list(self._LOD_Object_Bounds(Object_Id)) if Actor is not None else []}
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Objects -> {E}')
            return {}

    def BBox(self, Object_Id=False, Numpy=False, DType='float32'):
        try:
            self._LOD_Sync_Bounds()
            Bounds = None
            if Object_Id in [False, None, '']:
                if self._Renderer is not None:
                    Bounds = self._Renderer.ComputeVisiblePropBounds()
            else:
                Object = self._Objects.get(Object_Id)
                if Object and Object.get('Actor'):
                    Bounds = self._LOD_Object_Bounds(Object_Id)
            if Bounds is None:
                Bounds = [0, 0, 0, 0, 0, 0]
            Minimum = [Bounds[0], Bounds[2], Bounds[4]]
            Maximum = [Bounds[1], Bounds[3], Bounds[5]]
            if Numpy:
                return np.asarray([Minimum, Maximum], dtype=DType)
            return [Minimum, Maximum]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> BBox -> {E}')
            return np.zeros((2, 3), dtype=DType) if Numpy else [[0, 0, 0], [0, 0, 0]]

    def Object_Transform(self, Object_Id=False, Degrees=True):
        try:
            if Object_Id in [False, None, '']:
                Object_Id = self._Selected_Object
            Object = self._Objects.get(Object_Id)
            if not Object:
                return None
            Transform = deepcopy(Object.get('Transform', {}))
            RX = float(Transform.get('RX', 0.0))
            RY = float(Transform.get('RY', 0.0))
            RZ = float(Transform.get('RZ', 0.0))
            if not Degrees:
                RX = math.radians(RX)
                RY = math.radians(RY)
                RZ = math.radians(RZ)
            Return = {'Id': Object_Id, 'Name': Object.get('Name'), 'Type': Object.get('Type'), 'Translation': [float(Transform.get('X', 0.0)), float(Transform.get('Y', 0.0)), float(Transform.get('Z', 0.0))], 'Rotation': [RX, RY, RZ], 'Scale': [float(Transform.get('SX', 1.0)), float(Transform.get('SY', 1.0)), float(Transform.get('SZ', 1.0))]}
            Return['X'] = Return['Translation'][0]
            Return['Y'] = Return['Translation'][1]
            Return['Z'] = Return['Translation'][2]
            Return['RX'] = Return['Rotation'][0]
            Return['RY'] = Return['Rotation'][1]
            Return['RZ'] = Return['Rotation'][2]
            Return['SX'] = Return['Scale'][0]
            Return['SY'] = Return['Scale'][1]
            Return['SZ'] = Return['Scale'][2]
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Object_Transform -> {E}')
            return None

    def Set_Object_Transform(self, Object_Id, X=None, Y=None, Z=None, RX=None, RY=None, RZ=None, Translation=None, Rotation=None, Scale=None, SX=None, SY=None, SZ=None, Degrees=True, Refresh=True):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            if self._Shape_Arrow_Drag is not None and self._Shape_Arrow_Drag['Object_Id'] == Object_Id:
                self.Cancel_Shape_Arrow_Drag()
            Actor = Object.get('Actor')
            Transform = Object.get('Transform', {})
            if Translation is not None:
                X, Y, Z = Translation[0], Translation[1], Translation[2]
            if Rotation is not None:
                RX, RY, RZ = Rotation[0], Rotation[1], Rotation[2]
            if X is not None:
                Transform['X'] = float(X)
            if Y is not None:
                Transform['Y'] = float(Y)
            if Z is not None:
                Transform['Z'] = float(Z)
            if RX is not None:
                Transform['RX'] = math.degrees(float(RX)) if not Degrees else float(RX)
            if RY is not None:
                Transform['RY'] = math.degrees(float(RY)) if not Degrees else float(RY)
            if RZ is not None:
                Transform['RZ'] = math.degrees(float(RZ)) if not Degrees else float(RZ)
            if Scale is not None:
                SX, SY, SZ = self._Normalize_Scale(Scale)
            if SX is not None:
                Transform['SX'] = float(SX)
            if SY is not None:
                Transform['SY'] = float(SY)
            if SZ is not None:
                Transform['SZ'] = float(SZ)
            Actor.SetPosition(Transform.get('X', 0), Transform.get('Y', 0), Transform.get('Z', 0))
            Actor.SetOrientation(Transform.get('RX', 0), Transform.get('RY', 0), Transform.get('RZ', 0))
            Actor.SetScale(Transform.get('SX', 1), Transform.get('SY', 1), Transform.get('SZ', 1))
            Object['Transform'] = Transform
            if Refresh:
                self._Render_Soon()
            self._Update_Axes_Size()
            if self._On_Change and Refresh:
                self._On_Change(self._Make_Event(Name='Set_Object_Transform', Value=Object_Id, Data=self.Object_Transform(Object_Id)))
            return self.Object_Transform(Object_Id)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Object_Transform -> {E}')
            return False

    def Move_Object(self, Object_Id, X=None, Y=None, Z=None, DX=0.0, DY=0.0, DZ=0.0, Relative=False, Refresh=True):
        try:
            Transform = self.Object_Transform(Object_Id) or {}
            if Relative:
                X = Transform.get('X', 0) + float(DX)
                Y = Transform.get('Y', 0) + float(DY)
                Z = Transform.get('Z', 0) + float(DZ)
            return self.Set_Object_Transform(Object_Id, X=Transform.get('X', 0) if X is None else X, Y=Transform.get('Y', 0) if Y is None else Y, Z=Transform.get('Z', 0) if Z is None else Z, Refresh=Refresh)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Move_Object -> {E}')
            return False

    def Rotate_Object(self, Object_Id, RX=None, RY=None, RZ=None, DRX=0.0, DRY=0.0, DRZ=0.0, Relative=False, Degrees=True, Refresh=True):
        try:
            Transform = self.Object_Transform(Object_Id) or {}
            if Relative:
                RX = Transform.get('RX', 0) + float(DRX)
                RY = Transform.get('RY', 0) + float(DRY)
                RZ = Transform.get('RZ', 0) + float(DRZ)
            return self.Set_Object_Transform(Object_Id, RX=Transform.get('RX', 0) if RX is None else RX, RY=Transform.get('RY', 0) if RY is None else RY, RZ=Transform.get('RZ', 0) if RZ is None else RZ, Degrees=Degrees, Refresh=Refresh)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Rotate_Object -> {E}')
            return False

    def Scale_Object(self, Object_Id, Scale=None, SX=None, SY=None, SZ=None, Refresh=True):
        try:
            return self.Set_Object_Transform(Object_Id, Scale=Scale, SX=SX, SY=SY, SZ=SZ, Refresh=Refresh)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Scale_Object -> {E}')
            return False

    def Set_Object_Style(self, Object_Id, Color=None, Opacity=None, Edge_Color=None, Edge_Opacity=None, Refresh=True, Wireframe=None, Line_Width=None):
        try:
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            Actor = Object.get('Actor')
            if Object.get('Type') == 'Cross_3D':
                Property = Actor.GetProperty()
                if Opacity not in [None, False, '']:
                    Property.SetOpacity(float(Opacity))
                if Line_Width not in [None, False, '']:
                    Property.SetLineWidth(float(Line_Width))
                if Refresh:
                    self._Render_Soon()
                return True
            self._Set_Actor_Style(Actor, Color=Color, Opacity=Opacity, Edge_Color=Edge_Color, Edge_Opacity=Edge_Opacity, Wireframe=Wireframe, Line_Width=Line_Width)
            if Refresh:
                self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Object_Style -> {E}')
            return False

    def Set_Object_Color(self, Object_Id, Color=None, Refresh=True):
        return self.Set_Object_Style(Object_Id, Color=Color, Refresh=Refresh)

    def Set_Object_Opacity(self, Object_Id, Opacity=1.0, Refresh=True):
        return self.Set_Object_Style(Object_Id, Opacity=Opacity, Refresh=Refresh)

    def Object_Color(self, Object_Id, Color=None, Refresh=True):
        try:
            if Color is None:
                Object = self._Objects.get(Object_Id)
                if not Object:
                    return None
                return Object['Actor'].GetProperty().GetColor()
            return self.Set_Object_Color(Object_Id, Color=Color, Refresh=Refresh)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Object_Color -> {E}')
            return None

    def Object_Opacity(self, Object_Id, Opacity=None, Refresh=True):
        try:
            if Opacity is None:
                Object = self._Objects.get(Object_Id)
                if not Object:
                    return None
                return Object['Actor'].GetProperty().GetOpacity()
            return self.Set_Object_Opacity(Object_Id, Opacity=Opacity, Refresh=Refresh)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Object_Opacity -> {E}')
            return None

    def _Resolve_Object_Id_List(self, Object_Id=False, Type=False):
        try:
            if Object_Id in [False, None, '']:
                if self._Selected_Object is not None:
                    Object = self._Objects.get(self._Selected_Object)
                    if Object and (not Type or Object.get('Type') == Type):
                        return [self._Selected_Object]
                Return = []
                for Each_Id, Object in self._Objects.items():
                    if not Type or Object.get('Type') == Type:
                        Return.append(Each_Id)
                return Return
            if isinstance(Object_Id, (list, tuple, set)):
                return [Each for Each in Object_Id if Each in self._Objects]
            return [Object_Id] if Object_Id in self._Objects else []
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resolve_Object_Id_List -> {E}')
            return []

    def _Transform_Point_Array(self, Object, Data, DType='float32'):
        try:
            Data = np.asarray(Data, dtype=np.float64).reshape((-1, 3))
            if Data.size == 0:
                return np.zeros((0, 3), dtype=DType)
            Actor = Object.get('Actor') if isinstance(Object, dict) else None
            if Actor is None:
                return Data.astype(DType)
            Matrix = Scene_Geometry.Matrix()
            Actor.GetMatrix(Matrix)
            Transform = np.asarray([[Matrix.GetElement(Row, Column) for Column in range(4)] for Row in range(4)], dtype=np.float64)
            Ones = np.ones((Data.shape[0], 1), dtype=np.float64)
            Homogeneous = np.hstack([Data, Ones])
            Return = Homogeneous @ Transform.T
            Weight = Return[:, 3:4]
            Weight[np.abs(Weight) < 0.000001] = 1.0
            Return = Return[:, :3] / Weight
            return Return.astype(DType)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Transform_Point_Array -> {E}')
            return np.asarray(Data, dtype=DType).reshape((-1, 3))

    def _Point_Cloud_Array(self, Object_Id=False, DType='float32', Transformed=True):
        try:
            Clouds = []
            for Each_Id in self._Resolve_Object_Id_List(Object_Id, Type=False):
                Object = self._Objects.get(Each_Id)
                if not Object or Object.get('Type') not in ['Point_Cloud', 'Z_Height'] or not isinstance(Object.get('Data'), dict):
                    continue
                Data = Object.get('Data', {}).get('Points')
                if Data is None:
                    continue
                Data = np.asarray(Data, dtype=DType).reshape((-1, 3))
                if Transformed:
                    Data = self._Transform_Point_Array(Object, Data, DType=DType)
                Clouds.append(Data)
            if not Clouds:
                return np.zeros((0, 3), dtype=DType)
            return np.vstack(Clouds).astype(DType)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Cloud_Array -> {E}')
            return np.zeros((0, 3), dtype=DType)

    def Point_Cloud(self, Object_Id=False, Numpy=True, DType='float32', Transformed=True):
        try:
            Data = self._Point_Cloud_Array(Object_Id=Object_Id, DType=DType, Transformed=Transformed)
            return Data if Numpy else Data.tolist()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Point_Cloud -> {E}')
            return np.zeros((0, 3), dtype=DType) if Numpy else []

    def Get_Point_Cloud(self, Object_Id=False, Numpy=True, DType='float32', Transformed=True):
        return self.Point_Cloud(Object_Id=Object_Id, Numpy=Numpy, DType=DType, Transformed=Transformed)

    def Cloud(self, Object_Id=False, Numpy=True, DType='float32', Transformed=True):
        return self.Point_Cloud(Object_Id=Object_Id, Numpy=Numpy, DType=DType, Transformed=Transformed)

    def _Camera_Field(self, Source, Keys, Default=0.0):
        try:
            if isinstance(Source, dict):
                for Key in Keys:
                    if Key in Source:
                        return Source.get(Key)
            return Default
        except Exception:
            return Default


    def _Normalize_Camera_Data(self, Data):
        try:
            Current = self._Camera_Internal()
            if not isinstance(Data, dict):
                return Current
            Return = {}
            Return['X'] = self._Number(self._Camera_Field(Data, ['Camera_X', 'X'], Current.get('X', 0.0)))
            Return['Y'] = self._Number(self._Camera_Field(Data, ['Camera_Y', 'Y'], Current.get('Y', 0.0)))
            Return['Z'] = self._Number(self._Camera_Field(Data, ['Camera_Z', 'Z'], Current.get('Z', 1.0)))
            Return['Look_At_X'] = self._Number(self._Camera_Field(Data, ['Scene_X', 'Look_At_X', 'Target_X'], Current.get('Look_At_X', 0.0)))
            Return['Look_At_Y'] = self._Number(self._Camera_Field(Data, ['Scene_Y', 'Look_At_Y', 'Target_Y'], Current.get('Look_At_Y', 0.0)))
            Return['Look_At_Z'] = self._Number(self._Camera_Field(Data, ['Scene_Z', 'Look_At_Z', 'Target_Z'], Current.get('Look_At_Z', 0.0)))
            Return['Up_X'] = self._Number(self._Camera_Field(Data, ['Up_X'], Current.get('Up_X', 0.0)))
            Return['Up_Y'] = self._Number(self._Camera_Field(Data, ['Up_Y'], Current.get('Up_Y', 0.0)))
            Return['Up_Z'] = self._Number(self._Camera_Field(Data, ['Up_Z'], Current.get('Up_Z', 1.0)))
            Return['Projection'] = 'Orthographic'
            Return['Orthographic_Size'] = self._Number(self._Camera_Field(Data, ['Orthographic_Size', 'Ortho_Size', 'Size'], Current.get('Orthographic_Size', self._Orthographic_Size or 0.0)))
            Return['Aspect'] = self._Number(self._Camera_Field(Data, ['Aspect'], Current.get('Aspect', 0.0)))
            Return['Fov'] = self._Number(self._Camera_Field(Data, ['Fov'], Current.get('Fov', 30.0)))
            Return['Zoom'] = self._Number(self._Camera_Field(Data, ['Zoom'], Current.get('Zoom', 1.0)))
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Normalize_Camera_Data -> {E}')
            return self._Camera_Internal()

    def _Camera_Public(self, Camera=None):
        try:
            Data = self._Normalize_Camera_Data(Camera) if isinstance(Camera, dict) else self._Camera_Internal()
            return {'Camera_X': Data.get('X', 0.0), 'Camera_Y': Data.get('Y', 0.0), 'Camera_Z': Data.get('Z', 1.0), 'Scene_X': Data.get('Look_At_X', 0.0), 'Scene_Y': Data.get('Look_At_Y', 0.0), 'Scene_Z': Data.get('Look_At_Z', 0.0), 'Up_X': Data.get('Up_X', 0.0), 'Up_Y': Data.get('Up_Y', 0.0), 'Up_Z': Data.get('Up_Z', 1.0), 'Projection': 'Orthographic', 'Orthographic_Size': Data.get('Orthographic_Size', 0.0), 'Aspect': Data.get('Aspect', 0.0), 'Fov': Data.get('Fov', 30.0), 'Zoom': Data.get('Zoom', 1.0)}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Public -> {E}')
            return {}

    def _Camera_Distance(self, Camera=None):
        try:
            Camera = self._Normalize_Camera_Data(self.Camera() if Camera is None else Camera)
            Position = [Camera.get('X', 0), Camera.get('Y', 0), Camera.get('Z', 0)]
            Target = [Camera.get('Look_At_X', 0), Camera.get('Look_At_Y', 0), Camera.get('Look_At_Z', 0)]
            return max(self._Vector_Length(self._Vector_Subtract(Position, Target)), 0.000001)
        except Exception:
            return 10.0

    def _Vector_Length(self, Value):
        try:
            return math.sqrt(float(Value[0]) * float(Value[0]) + float(Value[1]) * float(Value[1]) + float(Value[2]) * float(Value[2]))
        except Exception:
            return 0.0

    def _Camera_Frame_Data(self, Camera=None):
        try:
            Camera_Data = self._Normalize_Camera_Data(self.Camera() if Camera is None else Camera)
            Camera_Point = [self._Number(Camera_Data.get('X', 0)), self._Number(Camera_Data.get('Y', 0)), self._Number(Camera_Data.get('Z', 0))]
            Target_Point = [self._Number(Camera_Data.get('Look_At_X', 0)), self._Number(Camera_Data.get('Look_At_Y', 0)), self._Number(Camera_Data.get('Look_At_Z', 0))]
            Up_Point = [self._Number(Camera_Data.get('Up_X', 0)), self._Number(Camera_Data.get('Up_Y', 0)), self._Number(Camera_Data.get('Up_Z', 1))]
            Forward = self._Vector_Normalize(self._Vector_Subtract(Target_Point, Camera_Point), [0.0, 0.0, -1.0])
            Right = self._Vector_Normalize(self._Vector_Cross(Forward, Up_Point), [1.0, 0.0, 0.0])
            Up = self._Vector_Normalize(self._Vector_Cross(Right, Forward), [0.0, 1.0, 0.0])
            View_Normal = self._Vector_Normalize(self._Vector_Subtract(Camera_Point, Target_Point), [0.0, 0.0, 1.0])
            return {'Camera': Camera_Data, 'Position': np.asarray(Camera_Point, dtype=np.float64), 'Focal': np.asarray(Target_Point, dtype=np.float64), 'Camera_Point': Camera_Point, 'Target': Target_Point, 'Forward': Forward, 'Right': Right, 'Up': Up, 'View_Normal': View_Normal, 'Distance': max(self._Vector_Length(self._Vector_Subtract(Camera_Point, Target_Point)), 0.000001)}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Frame_Data -> {E}')
            return {'Camera': {}, 'Position': np.asarray([0.0, -10.0, 0.0], dtype=np.float64), 'Focal': np.asarray([0.0, 0.0, 0.0], dtype=np.float64), 'Camera_Point': [0.0, -10.0, 0.0], 'Target': [0.0, 0.0, 0.0], 'Forward': [0.0, 1.0, 0.0], 'Right': [1.0, 0.0, 0.0], 'Up': [0.0, 0.0, 1.0], 'View_Normal': [0.0, -1.0, 0.0], 'Distance': 10.0}

    def _Camera_Frame(self, Camera=None):
        try:
            return self._Camera_Frame_Data(Camera=Camera)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Frame -> {E}')
            return self._Camera_Frame_Data()

    def _All_Point_Records(self, Object_Id=False):
        try:
            Records = []
            Id_List = self._Resolve_Object_Id_List(Object_Id, Type=False)
            Total_Objects = max(1, len(Id_List))
            Limit_Total = max(1000, int(self._Number(getattr(self, '_Align_Max_Points', 45000), 45000)))
            Limit_Per_Object = max(1000, int(Limit_Total / Total_Objects))
            for Id in Id_List:
                Object = self._Objects.get(Id, None)
                if not Object or Object.get('Type') not in ['Point_Cloud', 'Z_Height']:
                    continue
                Data = Object.get('Data', {}) if isinstance(Object.get('Data', {}), dict) else {}
                Source = np.asarray(Data.get('Points', []), dtype=np.float64).reshape((-1, 3))
                if Source.size == 0:
                    continue
                Point_Data = Data.get('Point_Data', [])
                Original_Index = None
                if Source.shape[0] > Limit_Per_Object:
                    Original_Index = np.linspace(0, Source.shape[0] - 1, Limit_Per_Object, dtype=np.int64)
                    Source = np.ascontiguousarray(Source[Original_Index, :3], dtype=np.float64)
                Points = self._Transform_Point_Array(Object, Source, DType='float64')
                for Index, Point in enumerate(Points.tolist()):
                    Data_Index = int(Original_Index[Index]) if Original_Index is not None else Index
                    Record_Data = Point_Data[Data_Index] if isinstance(Point_Data, (list, tuple)) and Data_Index < len(Point_Data) and isinstance(Point_Data[Data_Index], dict) else {}
                    Records.append({'Object_Id': Id, 'Index': Data_Index, 'Point': [float(Point[0]), float(Point[1]), float(Point[2])], 'Data': Record_Data})
            return Records
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _All_Point_Records -> {E}')
            return []

    def _Point_Normal(self, Data):
        try:
            Normal = Data.get('Normal') if isinstance(Data, dict) else None
            if isinstance(Normal, dict):
                Normal = [Normal.get('X', 0), Normal.get('Y', 0), Normal.get('Z', 1)]
            if isinstance(Normal, (list, tuple)) and len(Normal) >= 3:
                return self._Vector_Normalize([self._Number(Normal[0]), self._Number(Normal[1]), self._Number(Normal[2])], [0.0, 0.0, 1.0])
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Normal -> {E}')
            return None

    def _Point_Radius(self, Points, Center):
        try:
            Data = np.asarray(Points, dtype=np.float64).reshape((-1, 3))
            if Data.size == 0:
                return 1.0
            Center_Array = np.asarray(Center, dtype=np.float64).reshape(1, 3)
            return max(float(np.max(np.linalg.norm(Data - Center_Array, axis=1))), 1.0)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Point_Radius -> {E}')
            return 1.0

    def _Plane_From_Candidates(self, Candidates, Frame):
        try:
            if len(Candidates) < 3:
                return None
            Data = np.asarray([Item['Point'] for Item in Candidates], dtype=np.float64)
            if Data.ndim != 2 or Data.shape[0] < 3 or Data.shape[1] < 3:
                return None
            Data = Data[:, :3]
            Weight_Array = np.asarray([max(self._Number(Item.get('Weight', 1.0)), 0.000001) for Item in Candidates], dtype=np.float64)
            Center_Array = np.average(Data, axis=0, weights=Weight_Array)
            Centered = Data - Center_Array.reshape(1, 3)
            Weighted = Centered * np.sqrt(Weight_Array).reshape(-1, 1)
            U_Value, S_Value, VT_Value = np.linalg.svd(Weighted, full_matrices=False)
            Normal = self._Vector_Normalize(VT_Value[-1].tolist(), [0.0, 0.0, 1.0])
            if self._Vector_Dot(Normal, Frame['View_Normal']) < 0:
                Normal = [-Normal[0], -Normal[1], -Normal[2]]
            Distances = np.abs(Centered @ np.asarray(Normal, dtype=np.float64).reshape(3, 1)).reshape(-1)
            RMS = float(np.sqrt(np.average(Distances ** 2, weights=Weight_Array)))
            Up = self._Vector_Subtract(Frame['Up'], [Normal[0] * self._Vector_Dot(Frame['Up'], Normal), Normal[1] * self._Vector_Dot(Frame['Up'], Normal), Normal[2] * self._Vector_Dot(Frame['Up'], Normal)])
            if self._Vector_Length(Up) <= 0.00001:
                Up = self._Vector_Cross(Frame['Right'], Normal)
            if self._Vector_Length(Up) <= 0.00001:
                Up = self._Vector_Cross([0.0, 0.0, 1.0], Normal) if abs(Normal[2]) < 0.95 else [1.0, 0.0, 0.0]
            Up = self._Vector_Normalize(Up, [0.0, 1.0, 0.0])
            U = self._Vector_Normalize(self._Vector_Cross(Up, Normal), [1.0, 0.0, 0.0])
            Up = self._Vector_Normalize(self._Vector_Cross(Normal, U), [0.0, 1.0, 0.0])
            return {'Center': Center_Array.tolist(), 'Normal': Normal, 'U': U, 'V': Up, 'Up': Up, 'Right': U, 'Count': int(Data.shape[0]), 'RMS': RMS}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Plane_From_Candidates -> {E}')
            return None

    def _Best_Plane_From_Candidates(self, Candidates, Frame):
        try:
            if len(Candidates) < 3:
                return None
            Ordered = sorted(Candidates, key=lambda Item: -self._Number(Item.get('Weight', 1.0)))[:900]
            Data = np.asarray([Item['Point'] for Item in Ordered], dtype=np.float64)
            Weight_Array = np.asarray([max(self._Number(Item.get('Weight', 1.0)), 0.000001) for Item in Ordered], dtype=np.float64)
            Count = int(Data.shape[0])
            Span = np.max(np.ptp(Data, axis=0)) if Count > 0 else 1.0
            Tolerance = max(float(Span) * 0.018, 0.001)
            Best_Mask = None
            Best_Score = -1.0
            Trial_Count = min(96, max(24, Count))
            for Trial in range(Trial_Count):
                A_Index = (Trial * 17 + 3) % Count
                B_Index = (Trial * 37 + Count // 3 + 5) % Count
                C_Index = (Trial * 53 + Count // 2 + 7) % Count
                if A_Index == B_Index or A_Index == C_Index or B_Index == C_Index:
                    continue
                A = Data[A_Index]
                B = Data[B_Index]
                C = Data[C_Index]
                AB = B - A
                AC = C - A
                Normal_Array = np.cross(AB, AC)
                Length = float(np.linalg.norm(Normal_Array))
                if Length <= 0.000001:
                    continue
                Normal_Array = Normal_Array / Length
                Normal = Normal_Array.tolist()
                if self._Vector_Dot(Normal, Frame['View_Normal']) < 0:
                    Normal_Array = -Normal_Array
                    Normal = Normal_Array.tolist()
                Facing = max(self._Vector_Dot(Normal, Frame['View_Normal']), 0.0)
                if Facing <= 0.08:
                    continue
                Distances = np.abs((Data - A.reshape(1, 3)) @ Normal_Array.reshape(3, 1)).reshape(-1)
                Mask = Distances <= Tolerance
                Inlier_Count = int(np.count_nonzero(Mask))
                if Inlier_Count < 6:
                    continue
                Score = float(np.sum(Weight_Array[Mask])) * (0.55 + Facing * Facing)
                if Score > Best_Score:
                    Best_Score = Score
                    Best_Mask = Mask
            if Best_Mask is not None and int(np.count_nonzero(Best_Mask)) >= 6:
                Inliers = []
                for Index, Value in enumerate(Best_Mask.tolist()):
                    if Value:
                        Inliers.append(Ordered[Index])
                return self._Plane_From_Candidates(Inliers, Frame)
            return self._Plane_From_Candidates(Ordered[:min(len(Ordered), 900)], Frame)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Best_Plane_From_Candidates -> {E}')
            return None

    def _Current_View_Plane_Candidates(self, Records, Frame, Local):
        try:
            Projected = []
            for Record in Records:
                Point = Record['Point']
                From_Camera = self._Vector_Subtract(Point, Frame['Camera_Point'])
                Depth = self._Vector_Dot(From_Camera, Frame['Forward'])
                if Depth <= 0.0:
                    continue
                Relative = self._Vector_Subtract(Point, Frame['Target'])
                Screen_X = self._Vector_Dot(Relative, Frame['Right'])
                Screen_Y = self._Vector_Dot(Relative, Frame['Up'])
                Screen_Distance = (Screen_X ** 2 + Screen_Y ** 2) ** 0.5
                Projected.append({'Point': Point, 'Screen_X': Screen_X, 'Screen_Y': Screen_Y, 'Screen_Distance': Screen_Distance, 'Depth': Depth, 'Data': Record.get('Data', {})})
            if len(Projected) < 3:
                return []
            Depth_Minimum = min(Item['Depth'] for Item in Projected)
            Depth_Maximum = max(Item['Depth'] for Item in Projected)
            Depth_Span = max(Depth_Maximum - Depth_Minimum, 0.000001)
            Screen_Limit = max(float(Local) * 2.2, 0.000001)
            Candidates = []
            for Item in Projected:
                Screen_Ratio = Item['Screen_Distance'] / Screen_Limit
                Depth_Ratio = (Item['Depth'] - Depth_Minimum) / Depth_Span
                if Screen_Ratio > 1.0 and len(Projected) > 300:
                    continue
                Weight = 1.0 / (1.0 + Screen_Ratio * 1.8 + Depth_Ratio * 0.45)
                Candidates.append({'Point': Item['Point'], 'Weight': Weight, 'Screen_Distance': Item['Screen_Distance'], 'Depth': Item['Depth'], 'Data': Item.get('Data', {})})
            if len(Candidates) < 24:
                Candidates = []
                for Item in sorted(Projected, key=lambda Value: (Value['Screen_Distance'], Value['Depth']))[:min(len(Projected), 900)]:
                    Weight = 1.0 / (1.0 + Item['Screen_Distance'] / max(float(Local), 0.000001))
                    Candidates.append({'Point': Item['Point'], 'Weight': Weight, 'Screen_Distance': Item['Screen_Distance'], 'Depth': Item['Depth'], 'Data': Item.get('Data', {})})
            return sorted(Candidates, key=lambda Item: -self._Number(Item.get('Weight', 1.0)))[:900]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Current_View_Plane_Candidates -> {E}')
            return []

    def _Move_To_Aligned_Plane(self, Plane, Frame, Radius, Distance=None, Duration=0.35):
        try:
            Center = Plane['Center']
            Normal = self._Vector_Normalize(Plane['Normal'], [0.0, 0.0, 1.0])
            Up = self._Vector_Normalize(Plane['V'], [0.0, 1.0, 0.0])
            U = self._Vector_Normalize(Plane['U'], [1.0, 0.0, 0.0])
            Distance_Value = self._Number(Distance) if Distance is not None else max(self._Vector_Length(self._Vector_Subtract(Frame['Camera_Point'], Frame['Target'])), Radius * 0.35, 2.0)
            Camera_Point = [Center[0] + Normal[0] * Distance_Value, Center[1] + Normal[1] * Distance_Value, Center[2] + Normal[2] * Distance_Value]
            Camera_Result = self.Set_Camera(X=Camera_Point[0], Y=Camera_Point[1], Z=Camera_Point[2], Look_At_X=Center[0], Look_At_Y=Center[1], Look_At_Z=Center[2], Up_X=Up[0], Up_Y=Up[1], Up_Z=Up[2], Orthographic_Size=Frame.get('Camera', {}).get('Orthographic_Size', None), Projection=Frame.get('Camera', {}).get('Projection', None), Duration=Duration)
            Face = {'Center': Center, 'Normal': Normal, 'U': U, 'V': Up, 'Up': Up, 'Right': U, 'Count': int(Plane.get('Count', 0)), 'RMS': self._Number(Plane.get('RMS', 0.0)), 'Camera': Camera_Result}
            self._Aligned_Face = deepcopy(Face)
            return deepcopy(Face)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Move_To_Aligned_Plane -> {E}')
            return None

    def Align_Current_Face(self, Object_Id=False, Camera=None, Distance=None, Duration=0.35, Local_Radius=None):
        Started = self._Auto_Operation_Start('Aligning current face', Key='Align_Current_Face', Type='Scene')
        try:
            self.Operation_Update('Sampling visible scene points', Progress=0.12, Key='Align_Current_Face', Type='Scene')
            Records = self._All_Point_Records(Object_Id=Object_Id)
            if not Records:
                self._Auto_Operation_Error(Started, 'No scene points to align', Key='Align_Current_Face')
                return None
            Frame = self._Camera_Frame(Camera=Camera)
            if Object_Id not in [False, None, ''] and getattr(self, '_Last_Pick_Object_Id', None) == Object_Id and isinstance(getattr(self, '_Last_Pick_Point', None), list):
                Frame['Target'] = list(self._Last_Pick_Point)
            Target = Frame['Target']
            View_Normal = Frame['View_Normal']
            Points = [Record['Point'] for Record in Records]
            Radius = self._Point_Radius(Points, Target)
            Local = self._Number(Local_Radius) if Local_Radius not in [False, None, ''] else max(Radius * 0.16, 0.65)
            self.Operation_Update('Finding the current face plane', Progress=0.36, Key='Align_Current_Face', Type='Scene')
            Plane_Candidates = self._Current_View_Plane_Candidates(Records, Frame, Local)
            self.Operation_Update('Fitting the best face plane', Progress=0.62, Key='Align_Current_Face', Type='Scene')
            Plane = self._Best_Plane_From_Candidates(Plane_Candidates, Frame)
            if Plane is not None and int(Plane.get('Count', 0)) >= 6:
                self.Operation_Update('Applying aligned face view without changing zoom', Progress=0.86, Key='Align_Current_Face', Type='Scene')
                Result = self._Move_To_Aligned_Plane(Plane, Frame, Radius, Distance=Distance, Duration=Duration)
                if Result not in [False, None]:
                    self._Auto_Operation_End(Started, f'Current face aligned using {int(Plane.get("Count", 0))} points', Key='Align_Current_Face')
                else:
                    self._Auto_Operation_Error(Started, 'Current face alignment failed', Key='Align_Current_Face')
                return Result
            Candidates = []
            for Record in Records:
                Normal = self._Point_Normal(Record['Data'])
                if Normal is None:
                    continue
                Point = Record['Point']
                Relative = self._Vector_Subtract(Point, Target)
                Facing = self._Vector_Dot(Normal, View_Normal)
                if Facing <= 0.10:
                    continue
                Screen_X = self._Vector_Dot(Relative, Frame['Right'])
                Screen_Y = self._Vector_Dot(Relative, Frame['Up'])
                Depth = abs(self._Vector_Dot(Relative, Frame['Forward']))
                Screen_Distance = (Screen_X ** 2 + Screen_Y ** 2) ** 0.5
                Weight = (Facing ** 2.0) / (1.0 + Screen_Distance / Local + Depth / max(Local * 2.0, 0.000001))
                Candidates.append({'Point': Point, 'Normal': Normal, 'Weight': Weight, 'Screen_Distance': Screen_Distance, 'Depth': Depth})
            if not Candidates:
                Result = self.Align_View_Direction(Camera=Camera, Distance=Distance, Duration=Duration)
                if Result not in [False, None]:
                    self._Auto_Operation_End(Started, 'Aligned to current view direction', Key='Align_Current_Face')
                else:
                    self._Auto_Operation_Error(Started, 'Current face alignment failed', Key='Align_Current_Face')
                return Result
            Candidates = sorted(Candidates, key=lambda Item: -(Item['Weight']))[:500]
            Weight_Total = sum(Item['Weight'] for Item in Candidates)
            if Weight_Total <= 0.000001:
                Result = self.Align_View_Direction(Camera=Camera, Distance=Distance, Duration=Duration)
                if Result not in [False, None]:
                    self._Auto_Operation_End(Started, 'Aligned to current view direction', Key='Align_Current_Face')
                else:
                    self._Auto_Operation_Error(Started, 'Current face alignment failed', Key='Align_Current_Face')
                return Result
            Center = [sum(Item['Point'][Index] * Item['Weight'] for Item in Candidates) / Weight_Total for Index in range(3)]
            Normal = [sum(Item['Normal'][Index] * Item['Weight'] for Item in Candidates) / Weight_Total for Index in range(3)]
            Normal = self._Vector_Normalize(Normal, [0.0, 0.0, 1.0])
            if self._Vector_Dot(Normal, View_Normal) < 0:
                Normal = [-Normal[0], -Normal[1], -Normal[2]]
            Up = self._Vector_Subtract(Frame['Up'], [Normal[0] * self._Vector_Dot(Frame['Up'], Normal), Normal[1] * self._Vector_Dot(Frame['Up'], Normal), Normal[2] * self._Vector_Dot(Frame['Up'], Normal)])
            if self._Vector_Length(Up) <= 0.00001:
                Up = self._Vector_Cross(Frame['Right'], Normal)
            Up = self._Vector_Normalize(Up, [0.0, 1.0, 0.0])
            U = self._Vector_Normalize(self._Vector_Cross(Up, Normal), [1.0, 0.0, 0.0])
            Up = self._Vector_Normalize(self._Vector_Cross(Normal, U), [0.0, 1.0, 0.0])
            Distance_Value = self._Number(Distance) if Distance is not None else max(self._Vector_Length(self._Vector_Subtract(Frame['Camera_Point'], Frame['Target'])), Radius * 0.35, 2.0)
            Camera_Point = [Center[0] + Normal[0] * Distance_Value, Center[1] + Normal[1] * Distance_Value, Center[2] + Normal[2] * Distance_Value]
            Camera_Result = self.Set_Camera(X=Camera_Point[0], Y=Camera_Point[1], Z=Camera_Point[2], Look_At_X=Center[0], Look_At_Y=Center[1], Look_At_Z=Center[2], Up_X=Up[0], Up_Y=Up[1], Up_Z=Up[2], Orthographic_Size=Frame.get('Camera', {}).get('Orthographic_Size', None), Projection=Frame.get('Camera', {}).get('Projection', None), Duration=Duration)
            Face = {'Center': Center, 'Normal': Normal, 'U': U, 'V': Up, 'Up': Up, 'Right': U, 'Count': len(Candidates), 'Camera': Camera_Result}
            self._Aligned_Face = deepcopy(Face)
            self._Auto_Operation_End(Started, f'Current face aligned using {len(Candidates)} candidates', Key='Align_Current_Face')
            return deepcopy(Face)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Align_Current_Face -> {E}')
            self._Auto_Operation_Error(Started, f'Current face alignment failed: {E}', Key='Align_Current_Face')
            return None

    def Align_To_Face(self, Object_Id=False, Camera=None, Distance=None, Duration=0.35, Local_Radius=None):
        try:
            return self.Align_Current_Face(Object_Id=Object_Id, Camera=Camera, Distance=Distance, Duration=Duration, Local_Radius=Local_Radius)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Align_To_Face -> {E}')
            return None

    def Align_View_Direction(self, Camera=None, Distance=None, Duration=0.35):
        try:
            Frame = self._Camera_Frame(Camera=Camera)
            Distance_Value = self._Number(Distance) if Distance is not None else max(self._Vector_Length(self._Vector_Subtract(Frame['Camera_Point'], Frame['Target'])), 2.0)
            Center = Frame['Target']
            Normal = Frame['View_Normal']
            Up = Frame['Up']
            Camera_Point = [Center[0] + Normal[0] * Distance_Value, Center[1] + Normal[1] * Distance_Value, Center[2] + Normal[2] * Distance_Value]
            Camera_Result = self.Set_Camera(X=Camera_Point[0], Y=Camera_Point[1], Z=Camera_Point[2], Look_At_X=Center[0], Look_At_Y=Center[1], Look_At_Z=Center[2], Up_X=Up[0], Up_Y=Up[1], Up_Z=Up[2], Orthographic_Size=Frame.get('Camera', {}).get('Orthographic_Size', None), Projection=Frame.get('Camera', {}).get('Projection', None), Duration=Duration)
            Face = {'Center': Center, 'Normal': Normal, 'U': Frame['Right'], 'V': Up, 'Up': Up, 'Right': Frame['Right'], 'Count': 0, 'Camera': Camera_Result}
            self._Aligned_Face = deepcopy(Face)
            return deepcopy(Face)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Align_View_Direction -> {E}')
            return None

    def Aligned_Face(self):
        try:
            return deepcopy(getattr(self, '_Aligned_Face', None))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Aligned_Face -> {E}')
            return None

    def Selected_Face(self):
        try:
            Face = getattr(self, '_Selected_Face', None)
            if Face is not None:
                return deepcopy(Face)
            return deepcopy(getattr(self, '_Aligned_Face', None))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Selected_Face -> {E}')
            return None

    def Aligned_Face_View(self, Direction='Top', Distance=None, Duration=0.35):
        try:
            Face = getattr(self, '_Aligned_Face', None)
            if Face is None:
                return None
            Center = Face['Center']
            Normal = self._Vector_Normalize(Face['Normal'], [0.0, 0.0, 1.0])
            U = self._Vector_Normalize(Face.get('U', Face.get('Right', [1.0, 0.0, 0.0])), [1.0, 0.0, 0.0])
            V = self._Vector_Normalize(Face.get('V', Face.get('Up', [0.0, 1.0, 0.0])), [0.0, 1.0, 0.0])
            Direction_Text = str(Direction).strip().lower()
            Direction_Map = {'top': (Normal, V), 'bottom': ([-Normal[0], -Normal[1], -Normal[2]], [-V[0], -V[1], -V[2]]), 'front': ([-V[0], -V[1], -V[2]], Normal), 'back': (V, Normal), 'left': ([-U[0], -U[1], -U[2]], Normal), 'right': (U, Normal), 'iso': ([Normal[0] - V[0] + U[0], Normal[1] - V[1] + U[1], Normal[2] - V[2] + U[2]], V), 'isometric': ([Normal[0] - V[0] + U[0], Normal[1] - V[1] + U[1], Normal[2] - V[2] + U[2]], V)}
            View, Up = Direction_Map.get(Direction_Text, Direction_Map['top'])
            View = self._Vector_Normalize(View, Normal)
            Up = self._Vector_Subtract(Up, [View[0] * self._Vector_Dot(Up, View), View[1] * self._Vector_Dot(Up, View), View[2] * self._Vector_Dot(Up, View)])
            Up = self._Vector_Normalize(Up, V)
            Distance_Value = self._Number(Distance) if Distance is not None else self._Camera_Distance(Face.get('Camera', self.Camera()))
            Camera_Point = [Center[0] + View[0] * Distance_Value, Center[1] + View[1] * Distance_Value, Center[2] + View[2] * Distance_Value]
            Camera_Data = Face.get('Camera', self.Camera()) if isinstance(Face.get('Camera', self.Camera()), dict) else self.Camera()
            Camera_Result = self.Set_Camera(X=Camera_Point[0], Y=Camera_Point[1], Z=Camera_Point[2], Look_At_X=Center[0], Look_At_Y=Center[1], Look_At_Z=Center[2], Up_X=Up[0], Up_Y=Up[1], Up_Z=Up[2], Orthographic_Size=Camera_Data.get('Orthographic_Size', None), Projection=Camera_Data.get('Projection', None), Duration=Duration)
            Face['Camera'] = Camera_Result
            self._Aligned_Face = deepcopy(Face)
            return Camera_Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Aligned_Face_View -> {E}')
            return None

    def Top_View_From_Selected_Plane(self, Distance=None, Duration=0.5, Reverse=False):
        try:
            if getattr(self, '_Aligned_Face', None) is None:
                self.Align_Current_Face(Duration=0.0)
            return self.Aligned_Face_View(Direction='Bottom' if Reverse else 'Top', Distance=Distance, Duration=Duration)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Top_View_From_Selected_Plane -> {E}')
            return None

    def Top_View_Selected_Plane(self, Distance=None, Duration=0.5, Reverse=False):
        try:
            return self.Top_View_From_Selected_Plane(Distance=Distance, Duration=Duration, Reverse=Reverse)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Top_View_Selected_Plane -> {E}')
            return None

    def Rotate_Current_View(self, Angle=0.0, Duration=0.0):
        try:
            self._Camera_Roll(float(Angle))
            self._Render_Now()
            return self.Camera()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Rotate_Current_View -> {E}')
            return {}


    def Selected_Object(self):
        return self._Selected_Object

    def Reset_Camera(self, Render=True):
        try:
            self._LOD_Sync_Bounds()
            self.Cancel_Shape_Arrow_Drag()
            if self._Renderer is not None:
                self._Renderer.ResetCamera()
                Camera = self._Renderer.GetActiveCamera()
                Up = self._Safe_View_Up(Camera.GetPosition(), Camera.GetFocalPoint(), [self._Up_X, self._Up_Y, self._Up_Z])
                Camera.SetViewUp(float(Up[0]), float(Up[1]), float(Up[2]))
                Camera.ParallelProjectionOn()
                if float(self._Orthographic_Size or 0) > 0:
                    Camera.SetParallelScale(float(self._Orthographic_Size) * 0.5)
                self._Reset_Clipping_Range()
            if Render:
                self._Render_Soon()
            return self.Camera()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Reset_Camera -> {E}')
            return {}



    def Standard_View(self, Direction='Top', Distance=None, Duration=0.5):
        try:
            Current = self._Normalize_Camera_Data(self.Camera())
            Center = [float(Current.get('Look_At_X', self._Look_At_X)), float(Current.get('Look_At_Y', self._Look_At_Y)), float(Current.get('Look_At_Z', self._Look_At_Z))]
            Distance = self._Camera_Distance(Current) if Distance is None else float(Distance)
            Direction_Text = str(Direction).strip().lower()
            Map = {'top': ([0, 0, Distance], [0, 1, 0]), 'bottom': ([0, 0, -Distance], [0, -1, 0]), 'front': ([0, -Distance, 0], [0, 0, 1]), 'back': ([0, Distance, 0], [0, 0, 1]), 'left': ([-Distance, 0, 0], [0, 0, 1]), 'right': ([Distance, 0, 0], [0, 0, 1]), 'iso': ([Distance, -Distance, Distance], [0, 0, 1]), 'isometric': ([Distance, -Distance, Distance], [0, 0, 1])}
            Position, Up = Map.get(Direction_Text, Map['top'])
            return self.Set_Camera(X=Center[0] + Position[0], Y=Center[1] + Position[1], Z=Center[2] + Position[2], Look_At_X=Center[0], Look_At_Y=Center[1], Look_At_Z=Center[2], Up_X=Up[0], Up_Y=Up[1], Up_Z=Up[2], Duration=Duration)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Standard_View -> {E}')
            return self._Camera_Public()
    def Set_Camera(self, Camera=None, X=None, Y=None, Z=None, Look_At_X=None, Look_At_Y=None, Look_At_Z=None, Up_X=None, Up_Y=None, Up_Z=None, Duration=0.5, Orthographic_Size=None, Projection=None, **Input):
        try:
            self.Cancel_Shape_Arrow_Drag()
            if self._Renderer is None:
                return self._Camera_Public()
            Data = {}
            if isinstance(Camera, dict):
                Data.update(Camera)
            if isinstance(Camera, (list, tuple)) and len(Camera) >= 6:
                Data['Camera_X'] = Camera[0]
                Data['Camera_Y'] = Camera[1]
                Data['Camera_Z'] = Camera[2]
                Data['Scene_X'] = Camera[3]
                Data['Scene_Y'] = Camera[4]
                Data['Scene_Z'] = Camera[5]
                if len(Camera) >= 9:
                    Data['Up_X'] = Camera[6]
                    Data['Up_Y'] = Camera[7]
                    Data['Up_Z'] = Camera[8]
            if isinstance(Input, dict):
                Data.update(Input)
            X = self._Camera_Field(Data, ['Camera_X', 'X'], X)
            Y = self._Camera_Field(Data, ['Camera_Y', 'Y'], Y)
            Z = self._Camera_Field(Data, ['Camera_Z', 'Z'], Z)
            Look_At_X = self._Camera_Field(Data, ['Scene_X', 'Look_At_X', 'Target_X'], Look_At_X)
            Look_At_Y = self._Camera_Field(Data, ['Scene_Y', 'Look_At_Y', 'Target_Y'], Look_At_Y)
            Look_At_Z = self._Camera_Field(Data, ['Scene_Z', 'Look_At_Z', 'Target_Z'], Look_At_Z)
            Up_X = self._Camera_Field(Data, ['Up_X'], Up_X)
            Up_Y = self._Camera_Field(Data, ['Up_Y'], Up_Y)
            Up_Z = self._Camera_Field(Data, ['Up_Z'], Up_Z)
            Orthographic_Size = self._Camera_Field(Data, ['Orthographic_Size', 'Ortho_Size', 'Size'], Orthographic_Size)
            Projection = self._Camera_Field(Data, ['Projection'], Projection)
            Current = self._Camera_Internal()
            X = Current.get('X', self._Camera_X) if X is None else X
            Y = Current.get('Y', self._Camera_Y) if Y is None else Y
            Z = Current.get('Z', self._Camera_Z) if Z is None else Z
            Look_At_X = Current.get('Look_At_X', self._Look_At_X) if Look_At_X is None else Look_At_X
            Look_At_Y = Current.get('Look_At_Y', self._Look_At_Y) if Look_At_Y is None else Look_At_Y
            Look_At_Z = Current.get('Look_At_Z', self._Look_At_Z) if Look_At_Z is None else Look_At_Z
            Up_X = Current.get('Up_X', self._Up_X) if Up_X is None else Up_X
            Up_Y = Current.get('Up_Y', self._Up_Y) if Up_Y is None else Up_Y
            Up_Z = Current.get('Up_Z', self._Up_Z) if Up_Z is None else Up_Z
            self._Projection = 'Orthographic'
            if Orthographic_Size not in [False, None, '']:
                self._Orthographic_Size = self._Number(Orthographic_Size)
            Camera_Object = self._Renderer.GetActiveCamera()
            Camera_Object.SetPosition(float(X), float(Y), float(Z))
            Camera_Object.SetFocalPoint(float(Look_At_X), float(Look_At_Y), float(Look_At_Z))
            Up = self._Safe_View_Up([X, Y, Z], [Look_At_X, Look_At_Y, Look_At_Z], [Up_X, Up_Y, Up_Z])
            Camera_Object.SetViewUp(float(Up[0]), float(Up[1]), float(Up[2]))
            Camera_Object.ParallelProjectionOn()
            if self._Orthographic_Size not in [False, None, ''] and float(self._Orthographic_Size or 0.0) > 0:
                Camera_Object.SetParallelScale(float(self._Orthographic_Size) * 0.5)
            Camera_Object.OrthogonalizeViewUp()
            self._Reset_Clipping_Range()
            self._Update_Axes_Size()
            self._Render_Soon()
            Return = self._Camera_Public()
            if self._On_Camera:
                self._On_Camera(SimpleNamespace(value=Return, sender=self))
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Camera -> {E}')
            return self._Camera_Public()


    def Set_Camera_Pose(self, Camera=None, Duration=0.5, **Input):
        try:
            return self._Set_Camera_Pose_Core(Camera=Camera, Duration=Duration, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Camera_Pose -> {E}')
            return self._Camera_Public()

    def _Set_Camera_Pose_Core(self, Camera=None, Duration=0.5, **Input):
        try:
            return self.Set_Camera(Camera=Camera, Duration=Duration, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Camera_Pose -> {E}')
            return self._Camera_Public()
    def Camera(self, Camera=None, Duration=0.5, **Input):
        try:
            if Camera is not None or len(Input) > 0:
                return self.Set_Camera(Camera=Camera, Duration=Duration, **Input)
            return self._Camera_Public()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Camera -> {E}')
            return {}
    def Move_Camera(self, X=None, Y=None, Z=None, Look_At_X=None, Look_At_Y=None, Look_At_Z=None, Up_X=None, Up_Y=None, Up_Z=None, Duration=0.5):
        try:
            return self.Set_Camera(X=X, Y=Y, Z=Z, Look_At_X=Look_At_X, Look_At_Y=Look_At_Y, Look_At_Z=Look_At_Z, Up_X=Up_X, Up_Y=Up_Y, Up_Z=Up_Z, Duration=Duration)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Move_Camera -> {E}')
            return self._Camera_Public()
    def Get_Camera(self):
        return self.Camera()
    def Camera_Get(self):
        return self.Camera()
    def Camera_Set(self, Camera=None, **Input):
        try:
            return self.Set_Camera(Camera=Camera, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Camera_Set -> {E}')
            return self._Camera_Public()
    def Camera_Update(self, Timeout=4.0):
        try:
            return self._Camera_Public()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Camera_Update -> {E}')
            return self._Camera_Public()


    def _Vector_Subtract(self, A, B):
        return [float(A[0]) - float(B[0]), float(A[1]) - float(B[1]), float(A[2]) - float(B[2])]

    def _Vector_Add(self, A, B):
        return [float(A[0]) + float(B[0]), float(A[1]) + float(B[1]), float(A[2]) + float(B[2])]

    def _Vector_Multiply(self, A, Value):
        return [float(A[0]) * float(Value), float(A[1]) * float(Value), float(A[2]) * float(Value)]

    def _Vector_Dot(self, A, B):
        return float(A[0]) * float(B[0]) + float(A[1]) * float(B[1]) + float(A[2]) * float(B[2])

    def _Vector_Cross(self, A, B):
        return [float(A[1]) * float(B[2]) - float(A[2]) * float(B[1]), float(A[2]) * float(B[0]) - float(A[0]) * float(B[2]), float(A[0]) * float(B[1]) - float(A[1]) * float(B[0])]

    def _All_Points(self, Object_Id=False):
        try:
            return self._Point_Cloud_Array(Object_Id=Object_Id, DType='float64', Transformed=True).tolist()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _All_Points -> {E}')
            return []

    def _Format_Z_Height_Image(self, Image, Numpy=False, Empty_Value=None, Image_Order='YX', DType='float32'):
        try:
            if Numpy:
                Value = np.asarray([[Empty_Value if Each is None else Each for Each in Row] for Row in Image], dtype=DType)
                if str(Image_Order).upper() == 'XY':
                    Value = Value.T
                return Value
            if str(Image_Order).upper() == 'XY':
                return [list(Row) for Row in zip(*Image)]
            return Image
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Format_Z_Height_Image -> {E}')
            return Image

    def View_Z_Height_Cloud(self, Width=320, Height=240, Object_Id=False, Camera=None, Point_Size=None):
        try:
            Camera_Data = self._Normalize_Camera_Data(Camera) if Camera is not None else self._Normalize_Camera_Data(self.Camera())
            Points = self._All_Points(Object_Id=Object_Id)
            if not Points:
                return {'Image': [], 'Points': [], 'Colors': [], 'Filled': 0, 'Minimum': 0.0, 'Maximum': 0.0, 'Point_Size': self._Number(Point_Size if Point_Size is not None else self._Point_Size)}
            Camera_Point = [self._Number(Camera_Data.get('X', 0)), self._Number(Camera_Data.get('Y', 0)), self._Number(Camera_Data.get('Z', 0))]
            Target_Point = [self._Number(Camera_Data.get('Look_At_X', 0)), self._Number(Camera_Data.get('Look_At_Y', 0)), self._Number(Camera_Data.get('Look_At_Z', 0))]
            Up_Point = [self._Number(Camera_Data.get('Up_X', 0)), self._Number(Camera_Data.get('Up_Y', 0)), self._Number(Camera_Data.get('Up_Z', 1))]
            Forward = self._Vector_Normalize(self._Vector_Subtract(Target_Point, Camera_Point), [0, 0, 1])
            Right = self._Vector_Normalize(self._Vector_Cross(Forward, Up_Point), [1, 0, 0])
            Up = self._Vector_Normalize(self._Vector_Cross(Right, Forward), [0, 1, 0])
            Projected = []
            for Point in Points:
                Relative = self._Vector_Subtract(Point, Camera_Point)
                Projected.append([self._Vector_Dot(Relative, Right), self._Vector_Dot(Relative, Up), self._Vector_Dot(Relative, Forward)])
            Xs = [Point[0] for Point in Projected]
            Ys = [Point[1] for Point in Projected]
            Min_X = min(Xs)
            Max_X = max(Xs)
            Min_Y = min(Ys)
            Max_Y = max(Ys)
            Span_X = Max_X - Min_X if Max_X != Min_X else 1.0
            Span_Y = Max_Y - Min_Y if Max_Y != Min_Y else 1.0
            Width_Value = int(Width)
            Height_Value = int(Height)
            Image = [[None for Column in range(Width_Value)] for Row in range(Height_Value)]
            Depth = [[None for Column in range(Width_Value)] for Row in range(Height_Value)]
            for Point in Projected:
                Column = int(round((Point[0] - Min_X) / Span_X * (Width_Value - 1)))
                Row = int(round((Point[1] - Min_Y) / Span_Y * (Height_Value - 1)))
                if Row < 0 or Row >= Height_Value or Column < 0 or Column >= Width_Value:
                    continue
                Existing = Depth[Row][Column]
                if Existing is None or Point[2] < Existing:
                    Depth[Row][Column] = Point[2]
                    Image[Row][Column] = Point[2]
            Values = []
            for Row in Depth:
                for Value in Row:
                    if Value is not None:
                        Values.append(Value)
            if not Values:
                return {'Image': Image, 'Points': [], 'Colors': [], 'Filled': 0, 'Minimum': 0.0, 'Maximum': 0.0, 'Point_Size': self._Number(Point_Size if Point_Size is not None else self._Point_Size)}
            Minimum = min(Values)
            Maximum = max(Values)
            Span = Maximum - Minimum if Maximum != Minimum else 1.0
            Cloud_Points = []
            Cloud_Colors = []
            for Row in range(Height_Value):
                for Column in range(Width_Value):
                    Value = Depth[Row][Column]
                    if Value is None:
                        continue
                    X_Value = Min_X + (Column / max(Width_Value - 1, 1)) * Span_X
                    Y_Value = Min_Y + (Row / max(Height_Value - 1, 1)) * Span_Y
                    World = self._Vector_Add(Camera_Point, self._Vector_Add(self._Vector_Add(self._Vector_Multiply(Right, X_Value), self._Vector_Multiply(Up, Y_Value)), self._Vector_Multiply(Forward, Value)))
                    Ratio = (Value - Minimum) / Span
                    Cloud_Points.append(World)
                    Cloud_Colors.append([Ratio, 0.35, 1.0 - Ratio])
            return {'Image': Image, 'Points': Cloud_Points, 'Colors': Cloud_Colors, 'Filled': len(Cloud_Points), 'Minimum': Minimum, 'Maximum': Maximum, 'Point_Size': self._Number(Point_Size if Point_Size is not None else self._Point_Size), 'Camera': self._Camera_Public(Camera_Data)}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> View_Z_Height_Cloud -> {E}')
            return {'Image': [], 'Points': [], 'Colors': [], 'Filled': 0, 'Minimum': 0.0, 'Maximum': 0.0, 'Point_Size': self._Number(Point_Size if Point_Size is not None else self._Point_Size)}

    def View_Z_Height(self, Width=320, Height=240, Object_Id=False, Camera=None, Numpy=False, Empty_Value=None, Image_Order='YX', DType='float32'):
        try:
            Result = self.View_Z_Height_Cloud(Width=Width, Height=Height, Object_Id=Object_Id, Camera=Camera)
            return self._Format_Z_Height_Image(Result.get('Image', []), Numpy=Numpy, Empty_Value=Empty_Value, Image_Order=Image_Order, DType=DType)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> View_Z_Height -> {E}')
            return []

    def Z_Height(self, Object_Id=False, Width=320, Height=240, Camera=None, Numpy=True, Empty_Value=None, Image_Order='XY', DType='float32'):
        try:
            Target_Id = Object_Id
            if isinstance(Target_Id, (list, tuple, set)):
                Target_Z_Id = False
                for Each_Id in Target_Id:
                    if Each_Id in self._Objects and self._Objects[Each_Id].get('Type') == 'Z_Height':
                        Target_Z_Id = Each_Id
                        break
                if Target_Z_Id not in [False, None]:
                    Target_Id = Target_Z_Id
                else:
                    return self.View_Z_Height(Width=Width, Height=Height, Object_Id=Object_Id, Camera=Camera, Numpy=Numpy, Empty_Value=Empty_Value, Image_Order=Image_Order, DType=DType)
            if Target_Id in [False, None, '']:
                for Id, Object in self._Objects.items():
                    if Object.get('Type') == 'Z_Height':
                        Target_Id = Id
                        break
            if Target_Id not in [False, None, ''] and Target_Id in self._Objects and self._Objects[Target_Id].get('Type') == 'Z_Height':
                Object = self._Objects[Target_Id]
                Data = Object.get('Data', {}) if isinstance(Object.get('Data', {}), dict) else {}
                Shape = Data.get('Shape', [0, 0])
                X_Count = int(Shape[0]) if len(Shape) > 0 else 0
                Y_Count = int(Shape[1]) if len(Shape) > 1 else 0
                Image = [[None for X_Index in range(X_Count)] for Y_Index in range(Y_Count)]
                Points = Data.get('Points', [])
                Point_Data = Data.get('Point_Data', [])
                for Index, Point in enumerate(np.asarray(Points, dtype=np.float64).reshape((-1, 3)).tolist()):
                    Info = Point_Data[Index] if isinstance(Point_Data, (list, tuple)) and Index < len(Point_Data) and isinstance(Point_Data[Index], dict) else {}
                    X_Index = int(Info.get('X_Index', Info.get('Column', 0)))
                    Y_Index = int(Info.get('Y_Index', Info.get('Row', 0)))
                    if 0 <= Y_Index < Y_Count and 0 <= X_Index < X_Count:
                        Image[Y_Index][X_Index] = float(Point[2])
                return self._Format_Z_Height_Image(Image, Numpy=Numpy, Empty_Value=Empty_Value, Image_Order=Image_Order, DType=DType)
            return self.View_Z_Height(Width=Width, Height=Height, Object_Id=Object_Id, Camera=Camera, Numpy=Numpy, Empty_Value=Empty_Value, Image_Order=Image_Order, DType=DType)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Z_Height -> {E}')
            return []

    def Get_Z_Height(self, Object_Id=False, Width=320, Height=240, Camera=None, Numpy=True, Empty_Value=None, Image_Order='XY', DType='float32'):
        try:
            return self.Z_Height(Object_Id=Object_Id, Width=Width, Height=Height, Camera=Camera, Numpy=Numpy, Empty_Value=Empty_Value, Image_Order=Image_Order, DType=DType)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get_Z_Height -> {E}')
            return []

    def Get_Z_Height_Image(self, Object_Id=False, Width=320, Height=240, Camera=None, Numpy=True, Empty_Value=None, Image_Order='XY', DType='float32'):
        try:
            return self.Z_Height(Object_Id=Object_Id, Width=Width, Height=Height, Camera=Camera, Numpy=Numpy, Empty_Value=Empty_Value, Image_Order=Image_Order, DType=DType)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get_Z_Height_Image -> {E}')
            return []

    def Set_Point_Cloud(self, Object_Id, Points, Colors=None, Point_Size=None, Color=None, Point_Data=None, Fast=True, Refresh=True, Intensity=None, Color_Source='Solid', Palette='Grayscale', Minimum=None, Maximum=None):
        return self.Update_Point_Cloud(Intensity=Intensity, Color_Source=Color_Source, Palette=Palette, Minimum=Minimum, Maximum=Maximum, Object_Id=Object_Id, Points=Points, Colors=Colors, Point_Size=Point_Size, Color=Color, Point_Data=Point_Data, Fast=Fast, Refresh=Refresh)

    def Refresh_Fast_Point_Clouds(self):
        try:
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Refresh_Fast_Point_Clouds -> {E}')
            return False
    def Bind(self, **Input):
        try:
            if 'On_Select' in Input:
                self._On_Select = Input['On_Select']
                del Input['On_Select']
            if 'On_Camera' in Input:
                self._On_Camera = Input['On_Camera']
                del Input['On_Camera']
            if 'On_Change' in Input:
                self._On_Change = Input['On_Change']
                del Input['On_Change']
            if 'On_Point_Pick' in Input:
                self._On_Point_Pick = Input['On_Point_Pick']
                del Input['On_Point_Pick']
            if 'On_Navigation_Pivot' in Input:
                self._On_Navigation_Pivot = Input['On_Navigation_Pivot']
                del Input['On_Navigation_Pivot']
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if self._Frame is not None and len(Input) > 0:
                Event_Bind(self._Frame, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')

    def Config_Get(self, *Input):
        try:
            Return = {}
            for Each in self._Config:
                if Each in Input:
                    Return[Each] = getattr(self, '_' + Each)
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Get -> {E}')
            return {}

    def Config(self, **Input):
        try:
            self._LOD_Config_Validate(Input)
            Run = False
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    Value = Input[Each]
                    if str(Value).lower() in ['transparent', 'transparency']:
                        if Each=='Background':
                            Value = False
                        else:
                            Value = '#000000'
                    if Each in ['Point_Size', 'Point_Size_Min']:
                        Value = self._Point_Size_Value(Value)
                    setattr(self, '_' + Each, Value)
                    Run = True
            if Name_Changed:
                self._Sync_Name()
            if any(Name in Input for Name in ('Adaptive_Rendering', 'Render_Max_Points', 'Render_Moving_Points')):
                self._LOD_Config_Changed()
            if self._Initialized and Run:
                if self._Renderer is not None:
                    self._Renderer.SetBackground(*self._RGB(self._Background, '#111827'))
                self._Build_Grid()
                self._Add_Axes()
                self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')

    def Position(self, Left=None, Top=None, Right=None, Bottom=None):
        try:
            if Left is not None:
                self._Left = self._CSS_Value(Left)
            if Top is not None:
                self._Top = self._CSS_Value(Top)
            if Right is not None:
                self._Right = self._CSS_Value(Right)
            if Bottom is not None:
                self._Bottom = self._CSS_Value(Bottom)
            if Left is not None or Top is not None or Right is not None or Bottom is not None:
                self._Mode = 'Place'
                self._Apply()
            return [self._Left, self._Top, self._Right, self._Bottom]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Position -> {E}')

    def Size(self, Width=False, Height=False):
        try:
            if Width is not False:
                self._Width = self._CSS_Value(Width)
            if Height is not False:
                self._Height = self._CSS_Value(Height)
            if Width is not False or Height is not False:
                self._Apply()
            return [self._Width, self._Height]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Size -> {E}')

    def Place(self, Left=None, Top=None, Right=None, Bottom=None, Width=None, Height=None):
        try:
            self._Mode = 'Place'
            if Left is not None:
                self._Left = Left
            if Top is not None:
                self._Top = Top
            if Right is not None:
                self._Right = Right
            if Bottom is not None:
                self._Bottom = Bottom
            if Width is not None:
                self._Width = Width
            if Height is not None:
                self._Height = Height
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Place -> {E}')

    def Move(self, Left=None, Top=None):
        try:
            if Left is not None:
                self._Left = self._CSS_Add(self._Left, Left)
            if Top is not None:
                self._Top = self._CSS_Add(self._Top, Top)
            if Left is not None or Top is not None:
                self._Mode = 'Place'
                self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Move -> {E}')

    def Center(self, Left=None, Top=None):
        try:
            Width = self._Width or 0
            Height = self._Height or 0
            if Left is not None:
                self._Left = self._CSS_Subtract(Left, self._CSS_Scale(Width, 0.5))
            if Top is not None:
                self._Top = self._CSS_Subtract(Top, self._CSS_Scale(Height, 0.5))
            if Left is not None or Top is not None:
                self._Mode = 'Place'
                self._Apply()
            return [self._CSS_Add(self._Left, self._CSS_Scale(Width, 0.5)), self._CSS_Add(self._Top, self._CSS_Scale(Height, 0.5))]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Center -> {E}')

    def Box(self):
        try:
            return [self._Left, self._Top, self._Width, self._Height]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Box -> {E}')
            return [0, 0, 0, 0]

    def __init__(self, Main, *args, **kwargs):
        try:
            Base_Widget.__init__(self, Main)
            self._Type = 'Scene'
            self._Last_Name = False
            self._Frame = None
            self._Content = None
            self._GL_Widget = None
            self._Canvas_Image = None
            self._Canvas_Photo = None
            self._Render_Filter = None
            self._Render_Window = None
            self._Interactor = None
            self._Renderer = None
            self._Interactor_Style = None
            self._Axes_Actor = None
            self._Axes_Renderer = None
            self._Object_Axes_Actor = None
            self._Object_Axes_Renderer = None
            self._Camera_Frame_Overlay_Renderer = None
            self._Camera_Frame_Overlay_Actor = None
            self._Camera_Frame_Overlay_Data = None
            self._Camera_Frame_Overlay_Points = None
            self._Camera_Frame_Overlay_Config = None
            self._Grid_Actor = None
            self._Objects = {}
            self._LOD_Init()
            self._Object_Id_Next = 1
            self._Selected_Object = None
            self._Selected_Object_Id = None
            self._Selected_Original = None
            self._Selected_Face = None
            self._On_Select = False
            self._On_Camera = False
            self._On_Change = False
            self._Shape_Arrows_Init()
            self._On_Show = False
            self._On_Hide = False
            self._On_Animate = False
            self._Operation_Active = {}
            self._Operation_Frame = None
            self._Operation_Title_Label = None
            self._Operation_Meta_Label = None
            self._Operation_Progress = None
            self._Operation_Tick_Active = False
            self._Operation_Timer = None
            self._Operation_Auto_Depth = 0
            self._Animating = False
            self._Anim_Timer = None
            self._Current_Mode = None
            self._Scene_Observer_Tags = []
            self._Surface_Bindings = []
            self._Render_Queued = False
            self._Render_After = None
            self._Render_Sequence = 0
            self._Interaction_Render_Queued = False
            self._Interaction_Render_After = None
            self._Interaction_Render_Last = 0.0
            self._Interaction_Timer_Active = False
            self._Interaction_Timer_After = None
            self._Interaction_Event_Pending = False
            self._Interaction_Pending_X = 0
            self._Interaction_Pending_Y = 0
            self._Interaction_Surface_Mode = True
            self._Interaction_Point_Reduce_Active = False
            self._Is_Remote_Session = _Native_Remote_Session()
            self._Destroyed = False
            self._Interaction_Mode = None
            self._Manipulate_Object_Id = None
            self._Manipulate_Shape_Id = None
            self._Manipulate_Start_Object_Id = None
            self._Mouse_Start_X = 0
            self._Mouse_Start_Y = 0
            self._Mouse_Last_X = 0
            self._Mouse_Last_Y = 0
            self._Mouse_Moved = False
            self._Mouse_Pivot_Point = None
            self._Mouse_Pivot_Display_X = None
            self._Mouse_Pivot_Display_Y = None
            self._Mouse_Pivot_Display_Z = 0.5
            self._Mouse_Pivot_Actor = None
            self._Mouse_Captured_Widget = None
            self._Grid_Row = 0
            self._Grid_Column = 0
            self._Bind_Input = {}
            self._Aligned_Face = None
            self._Last_Pick_Point = None
            self._Last_Pick_Object_Id = None
            self._Point_Pick_Mode = 'Off'
            self._Point_Pick_Undo_Pending = False
            self._Point_Pick_Points = []
            self._Point_Pick_Objects = []
            self._Point_Pick_Markers = []
            self._Point_Pick_Line_Actor = None
            self._Point_Pick_Callback = None
            self._Navigation_Pivot_Point = None
            self._Navigation_Pivot_Object = None
            self._Navigation_Pivot_Actor = None
            self._Navigation_Pivot_Pick_Mode = 'Off'
            self._Navigation_Pivot_Callback = None
            self._On_Point_Pick = False
            self._On_Navigation_Pivot = False
            self._GL_Handle = None
            self._GL_Render_Pending = False
            self._Camera = {'X': float(self._Camera_X), 'Y': float(self._Camera_Y), 'Z': float(self._Camera_Z), 'Look_At_X': float(self._Look_At_X), 'Look_At_Y': float(self._Look_At_Y), 'Look_At_Z': float(self._Look_At_Z), 'Up_X': float(self._Up_X), 'Up_Y': float(self._Up_Y), 'Up_Z': float(self._Up_Z), 'Projection': str(self._Projection), 'Orthographic_Size': float(self._Orthographic_Size or 0.0), 'Aspect': 0.0, 'Fov': 30.0, 'Zoom': 1.0}
            if kwargs:
                self.Config(**kwargs)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Init -> {E}')

    def _Wx_Call_Later(self, Delay, Function, *Args):
        try:
            Delay = max(0, int(float(Delay)))
        except Exception:
            Delay = 0
        try:
            return UI.CallLater(Delay, Function, *Args)
        except Exception:
            try:
                UI.CallAfter(Function, *Args)
            except Exception:
                pass
            return None

    def _Wx_Cancel_Timer(self, Timer):
        try:
            if Timer is not None:
                Timer.Stop()
            return True
        except Exception:
            return False

    def _Clear_GL_Widget(self, Widget=None):
        try:
            if Widget is None or Widget is self._GL_Widget:
                self._GL_Widget = None
                self._Interactor = None
                self._GL_Handle = None
                self._GL_Render_Pending = False
            return True
        except Exception:
            return False

    def _GL_Widget_Alive(self):
        try:
            Widget = self._GL_Widget
            if self._Destroyed or Widget is None:
                return False
            if not self._Widget_Alive(Widget):
                self._Clear_GL_Widget(Widget)
                return False
            return True
        except Exception:
            self._Clear_GL_Widget()
            return False

    def _Wx_Attach_Widget_Compat(self, Widget):
        try:
            if Widget is None:
                return False
            def After(Delay, Function=None, *Args):
                if Function is None:
                    return None
                return self._Wx_Call_Later(Delay, Function, *Args)
            def After_Cancel(Timer):
                return self._Wx_Cancel_Timer(Timer)
            def Configure(**Input):
                try:
                    Color_Value = Input.get('fg_color', Input.get('bg', Input.get('background', None)))
                    if Color_Value is not None:
                        Widget.SetBackgroundColour(_Color(Color_Value, '#111827'))
                    if 'width' in Input or 'height' in Input:
                        Size = Widget.GetSize()
                        Width = int(Input.get('width', Size.width))
                        Height = int(Input.get('height', Size.height))
                        Widget.SetMinSize((max(1, Width), max(1, Height)))
                    Widget.Refresh()
                except Exception:
                    pass
            def Grid(*Args, **KArgs):
                try:
                    Widget.Show(True)
                    Parent = Widget.GetParent()
                    if Parent is not None:
                        Parent.Layout()
                except Exception:
                    pass
            def Grid_Configure(*Args, **KArgs):
                return Grid(*Args, **KArgs)
            def Place(*Args, **KArgs):
                try:
                    Width = int(KArgs.get('width', Widget.GetSize().width)) if KArgs.get('width', None) not in [None, False, ''] else Widget.GetSize().width
                    Height = int(KArgs.get('height', Widget.GetSize().height)) if KArgs.get('height', None) not in [None, False, ''] else Widget.GetSize().height
                    X = int(KArgs.get('x', Widget.GetPosition().x)) if KArgs.get('x', None) not in [None, False, ''] else Widget.GetPosition().x
                    Y = int(KArgs.get('y', Widget.GetPosition().y)) if KArgs.get('y', None) not in [None, False, ''] else Widget.GetPosition().y
                    if 'relx' in KArgs and Widget.GetParent() is not None:
                        Parent_Size = Widget.GetParent().GetClientSize()
                        X = int(float(KArgs.get('relx', 0)) * Parent_Size.width - Width * 0.5)
                    Widget.SetPosition((X, Y))
                    Widget.SetSize((max(1, Width), max(1, Height)))
                    Widget.Show(True)
                    Widget.Raise()
                except Exception:
                    pass
            def Place_Forget():
                try:
                    Widget.Hide()
                except Exception:
                    pass
            def Lift():
                try:
                    Widget.Raise()
                except Exception:
                    pass
            def Destroy():
                try:
                    Widget.Destroy()
                except Exception:
                    pass
            def Update_IdleTasks():
                try:
                    Widget.Update()
                except Exception:
                    pass
            def Focus_Set():
                try:
                    Widget.SetFocus()
                except Exception:
                    pass
            Widget.after = After
            Widget.after_cancel = After_Cancel
            Widget.configure = Configure
            Widget.config = Configure
            Widget.grid = Grid
            Widget.grid_configure = Grid_Configure
            Widget.place = Place
            Widget.place_forget = Place_Forget
            Widget.lift = Lift
            Widget.destroy = Destroy
            Widget.update_idletasks = Update_IdleTasks
            Widget.focus_set = Focus_Set
            Widget.winfo_width = lambda Widget=Widget: max(1, int(Widget.GetClientSize().width))
            Widget.winfo_height = lambda Widget=Widget: max(1, int(Widget.GetClientSize().height))
            Widget.winfo_exists = lambda Widget=Widget: bool(not Widget.IsBeingDeleted())
            return True
        except Exception:
            return False

    def _Wx_Size(self):
        try:
            Widget = self._GL_Widget if self._GL_Widget_Alive() else self._Content
            if Widget is not None:
                Size = Widget.GetClientSize()
                Scale = self._Wx_Content_Scale()
                return max(1, int(round(Size.width * Scale))), max(1, int(round(Size.height * Scale)))
            if self._Frame is not None:
                Size = self._Frame.GetClientSize()
                return max(1, int(Size.width)), max(1, int(Size.height))
            return 1, 1
        except Exception:
            return 1, 1

    def _Wx_Content_Scale(self):
        # UI window coordinates are logical on GTK; GL display coordinates are physical pixels.
        try:
            Widget = self._GL_Widget if self._GL_Widget_Alive() else self._Content
            Scale = float(Widget.GetContentScaleFactor()) if Widget is not None else 1.0
            return Scale if math.isfinite(Scale) and Scale > 0 else 1.0
        except Exception:
            return 1.0

    def _Sync_Render_Size(self):
        if self._Render_Window is None:
            return False
        Size = self._Wx_Size()
        if tuple(self._Render_Window.GetSize()) != Size:
            self._Render_Window.SetSize(*Size)
        if self._Interactor is not None:
            Interactor = getattr(self._Interactor, '_Iren', self._Interactor)
            if tuple(Interactor.GetSize()) != Size:
                Interactor.SetSize(*Size)
                Interactor.ConfigureEvent()
        return True

    def _Wx_Key_Name(self, Event):
        try:
            Code = Event.GetKeyCode()
            Map = {UI.WXK_DELETE: 'Delete', UI.WXK_BACK: 'BackSpace', UI.WXK_ESCAPE: 'Escape', UI.WXK_RETURN: 'Return'}
            if Code in Map:
                return Map[Code]
            if Code >= 0 and Code < 256:
                return chr(Code)
            return str(Code)
        except Exception:
            return ''

    def _Wx_Event_To_Surface(self, Event, Num=None):
        try:
            Position = Event.GetPosition()
            State = 0
            try:
                if Event.ShiftDown():
                    State = State | 0x0001
                if Event.ControlDown():
                    State = State | 0x0004
            except Exception:
                pass
            try:
                Delta = Event.GetWheelRotation()
            except Exception:
                Delta = 0
            Widget = self._GL_Widget if self._GL_Widget_Alive() else self._Content
            Scale = self._Wx_Content_Scale()
            return SimpleNamespace(x=int(round(Position.x * Scale)), y=int(round(Position.y * Scale)), state=State, delta=Delta, num=Num, keysym=self._Wx_Key_Name(Event), widget=Widget, event=Event)
        except Exception:
            Widget = self._GL_Widget if self._GL_Widget_Alive() else self._Content
            return SimpleNamespace(x=0, y=0, state=0, delta=0, num=Num, keysym='', widget=Widget, event=Event)

    def _Draw_Content(self, DC, Size):
        try:
            if self._Renderer is not None:
                return True
            if self._Grid:
                DC.SetPen(UI.Pen(_Color(self._Grid_Color, '#334155'), 1))
                Step = max(4, int(float(self._Grid_Size)))
                for X in range(0, Size.width, Step):
                    DC.DrawLine(X, 0, X, Size.height)
                for Y in range(0, Size.height, Step):
                    DC.DrawLine(0, Y, Size.width, Y)
            DC.SetTextForeground(_Color(self._Foreground, '#e5e7eb'))
            DC.SetFont(_Font(12, 'normal', 'Segoe UI'))
            DC.DrawText('Scene objects: ' + str(len(self._Objects)), 12, 12)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Create_Widget(self, Parent):
        try:
            Frame = Draw_Panel(Parent, self)
            Frame.SetDoubleBuffered(UI.Platform != 'x11')
            Frame.SetBackgroundColour(_Color(self._Background, '#111827'))
            self._Frame = Frame
            self._Wx_Attach_Widget_Compat(Frame)
            if _Scene_GL_Widget is not None:
                Content = UI.Panel(Frame)
                if UI.Platform == 'x11':
                    Content.SetDoubleBuffered(False)
                Content.SetBackgroundColour(_Color(self._Background, '#111827'))
                Frame_Sizer = UI.BoxSizer(UI.VERTICAL)
                Frame.SetSizer(Frame_Sizer)
                Content_Sizer = UI.BoxSizer(UI.VERTICAL)
                Content.SetSizer(Content_Sizer)
                Widget_Class = _Scene_GL_Widget
                Widget = Widget_Class(Content, self, -1, style=UI.WANTS_CHARS | UI.BORDER_NONE)
                Widget.SetBackgroundColour(_Color(self._Background, '#111827'))
                Content_Sizer.Add(Widget, 1, UI.EXPAND, 0)
                Frame_Sizer.Add(Content, 1, UI.ALL | UI.EXPAND, self._Inner_Inset())
                self._Content = Content
                self._GL_Widget = Widget
                self._Interactor = Widget
                self._Render_Window = Widget.GetRenderWindow()
                self._Wx_Attach_Widget_Compat(Content)
                self._Wx_Attach_Widget_Compat(Widget)
                self._Attach_GL_Window()
                try:
                    Frame.Bind(UI.EVT_SIZE, self._On_Frame_Size)
                    Content.Bind(UI.EVT_SIZE, self._On_GL_Size)
                    Widget.Bind(UI.EVT_SIZE, self._On_GL_Size)
                    Widget.Bind(UI.EVT_SHOW, self._On_GL_Show)
                    Frame.Bind(UI.EVT_SHOW, self._On_GL_Show)
                    Widget.Bind(UI.EVT_WINDOW_CREATE, self._On_GL_Window_Create)
                    if hasattr(UI, 'EVT_DPI_CHANGED'):
                        Widget.Bind(UI.EVT_DPI_CHANGED, self._On_GL_Size)
                except Exception:
                    pass
                return Frame
            self._Content = Frame
            self._GL_Widget = Frame
            return Frame
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Create_Widget -> {E}')
            if self._Frame is not None:
                self._Frame.Destroy()
            Frame = Draw_Panel(Parent, self)
            self._Frame = Frame
            self._Content = Frame
            self._GL_Widget = None
            self._Render_Window = None
            self._Interactor = None
            self._Wx_Attach_Widget_Compat(Frame)
            return Frame

    def _On_Frame_Size(self, Event=None):
        try:
            if Event is not None:
                Event.Skip()
            self._Render_Soon()
        except Exception:
            pass

    def _On_GL_Size(self, Event=None):
        try:
            if Event is not None:
                Event.Skip()
            self._Resize_Render_Window(Event)
        except Exception:
            pass

    def _On_GL_Show(self, Event=None):
        try:
            if Event is not None:
                Event.Skip()
            UI.CallAfter(self._Render_Soon)
        except Exception:
            pass

    def _On_GL_Window_Create(self, Event=None):
        try:
            if Event is not None:
                Event.Skip()
            UI.CallAfter(self._Embed_Render_Window)
        except Exception:
            pass

    def _Attach_GL_Window(self):
        return self._GL_Widget is not None

    def _Can_Render_GL(self):
        return self._GL_Widget is not None and self._GL_Widget.IsShownOnScreen()

    def _Render_GL(self):
        if not self._Can_Render_GL():
            return False
        self._GL_Widget.Render()
        return True

    def _Get_Parent(self):
        try:
            return Base_Widget._Get_Parent(self)
        except Exception:
            return None

    def _Surface_Place(self, Widget, Args):
        try:
            if Widget is None:
                return False
            Parent_Width, Parent_Height = self._Parent_Size()
            Width = self._Place_Value(self._Width, Parent_Width, 600)
            Height = self._Place_Value(self._Height, Parent_Height, 400)
            Left = self._Place_Value(self._Left, Parent_Width, 0)
            Top = self._Place_Value(self._Top, Parent_Height, 0)
            if self._Right not in [None, False, ''] and self._Left in [None, False, '']:
                Left = Parent_Width - self._Place_Value(self._Right, Parent_Width, 0) - Width
            if self._Bottom not in [None, False, ''] and self._Top in [None, False, '']:
                Top = Parent_Height - self._Place_Value(self._Bottom, Parent_Height, 0) - Height
            Widget.SetPosition((Left, Top))
            Widget.SetSize((max(1, Width), max(1, Height)))
            Widget.Show(bool(self._Display))
            Parent = Widget.GetParent()
            if Parent is not None:
                Parent.Layout()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Surface_Place -> {E}')
            return False

    def _Surface_Place_Forget(self, Widget):
        try:
            if Widget is not None:
                Widget.Hide()
            return True
        except Exception:
            return False

    def _Flow_Args(self):
        try:
            return {}
        except Exception:
            return {}

    def _Apply_Geometry(self):
        try:
            return Base_Widget._Apply_Geometry(self)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply_Geometry -> {E}')
            return self

    def _Widget_Config(self, **Input):
        try:
            if self._Frame is not None:
                Color_Value = Input.get('fg_color', Input.get('background', self._Background))
                self._Frame.SetBackgroundColour(_Color(Color_Value, '#111827'))
                self._Frame.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Widget_Config -> {E}')
            return False

    def _Create_Render_Window(self):
        try:
            if self._GL_Widget_Alive() and hasattr(self._GL_Widget, 'GetRenderWindow'):
                try:
                    return self._GL_Widget.GetRenderWindow()
                except Exception:
                    self._Clear_GL_Widget()
            return None
        except Exception:
            return None

    def _Apply_Render_Window_Display_Mode(self):
        try:
            if self._Render_Window is None:
                return False
            if self._GL_Widget_Alive() and hasattr(self._GL_Widget, 'GetHandle'):
                try:
                    self._Render_Window.SetOffScreenRendering(0)
                except Exception:
                    pass
                self._Attach_GL_Window()
                return True
            Offscreen = self._Use_OffScreen_Rendering()
            Show = self._Use_Show_Window()
            try:
                self._Render_Window.SetOffScreenRendering(1 if Offscreen else 0)
            except Exception:
                pass
            try:
                self._Render_Window.SetShowWindow(True if Show else False)
            except Exception:
                pass
            if not Show:
                try:
                    self._Render_Window.ShowWindowOff()
                except Exception:
                    pass
            return True
        except Exception:
            return False

    def _Apply(self):
        try:
            if self._Frame is None:
                return self
            Background = _Color(self._Background, '#111827')
            self._Frame.SetBackgroundColour(Background)
            if self._Content is not None and self._Content is not self._Frame:
                self._Content.SetBackgroundColour(Background)
            if self._GL_Widget_Alive() and self._GL_Widget is not self._Frame:
                try:
                    self._GL_Widget.SetBackgroundColour(Background)
                except Exception:
                    pass
            Sizer = self._Frame.GetSizer() if self._Frame is not None else None
            if Sizer is not None and self._Content is not None and self._Content is not self._Frame:
                Item = Sizer.GetItem(self._Content)
                if Item is not None:
                    Item.SetBorder(self._Inner_Inset())
                self._Frame.Layout()
            self._Apply_Geometry()
            if self._Renderer is not None:
                self._Renderer.SetBackground(*self._RGB(self._Background, '#111827'))
                self._Build_Grid()
                self._Add_Axes()
            self._Render_Soon()
            self._Frame.Refresh()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Apply -> {E}')
            return self

    def _Build_Renderer(self):
        try:
            if self._Render_Window is None:
                self._Render_Window = self._Create_Render_Window()
            if self._Render_Window is None:
                self._Report_Remote_Graphics_Status()
                return False
            try:
                self._Render_Window.SetDesiredUpdateRate(30.0)
            except Exception:
                pass
            try:
                self._Render_Window.SetStillUpdateRate(0.5)
            except Exception:
                pass
            self._Apply_Render_Window_Display_Mode()
            try:
                self._Render_Window.SetAlphaBitPlanes(1)
            except Exception:
                pass
            try:
                self._Render_Window.SetMultiSamples(0)
            except Exception:
                pass
            try:
                self._Render_Window.SetNumberOfLayers(3)
            except Exception:
                pass
            if self._Renderer is None:
                self._Renderer = Scene_Geometry.Renderer()
                try:
                    self._Renderer.SetLayer(0)
                except Exception:
                    pass
                self._Renderer.SetBackground(*self._RGB(self._Background, '#111827'))
                self._Render_Window.AddRenderer(self._Renderer)
            if self._GL_Widget_Alive():
                self._Interactor = self._GL_Widget
                self._Interactor_Style = None
                self._Interactor.SetInteractorStyle(None)
            self._Add_Axes()
            self._Build_Grid()
            return True
        except Exception as E:
            self._Report_Remote_Graphics_Status()
            self._GUI.Error(f'{self._Type} -> _Build_Renderer -> {E}')
            self._Renderer = None
            self._Render_Window = None
            self._Interactor = None
            return False

    def _Embed_Render_Window(self):
        try:
            if self._Content is None or self._Render_Window is None:
                self._Report_Remote_Graphics_Status()
                return False
            self._Bind_Surface_Events()
            if not self._Can_Render_GL():
                self._GL_Render_Pending = True
                return False
            self._Apply_Render_Window_Display_Mode()
            return self._Render()
        except Exception as E:
            self._Report_Remote_Graphics_Status()
            self._GUI.Error(f'{self._Type} -> _Embed_Render_Window -> {E}')
            return False

    def _Resize_Render_Window(self, Event=None):
        try:
            if Event is not None:
                try:
                    Event.Skip()
                except Exception:
                    pass
            if self._Render_Window is None:
                return False
            if self._Attach_GL_Window():
                self._Sync_Render_Size()
            self._Camera_Frame_Overlay_Geometry()
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Resize_Render_Window -> {E}')
            return False

    def _Axis_Viewport_Size(self):
        try:
            Width, Height = self._Wx_Size()
            Size = float(self._Number(getattr(self, '_Axis_Size', 112), 112))
            if Size <= 4:
                Size = 88.0 * max(Size, 0.05) / 0.55
            Scale = self._Wx_Content_Scale()
            Size = max(32.0 * Scale, min(Size * Scale, min(Width, Height) * 0.22))
            return Size, Width, Height
        except Exception:
            return 56.0, 1, 1

    def _Render_Soon(self):
        try:
            if self._Destroyed:
                return False
            if self._Render_Window is None or self._Frame is None:
                return False
            if self._Interaction_Mode is not None:
                self._Interaction_Render_Queued = True
                return self._Render_Interaction()
            if self._Render_Queued:
                return True
            self._Render_Queued = True
            self._Render_Sequence += 1
            self._Render_After = self._Wx_Call_Later(1, self._Render_Scheduled, self._Render_Sequence)
            return True
        except Exception:
            return False

    def _Update_Canvas_Image(self):
        try:
            return True
        except Exception:
            return False

    def _Render(self, Clip=True):
        try:
            if self._Destroyed:
                return False
            if not self._Can_Render_GL():
                self._GL_Render_Pending = True
                return False
            self._GL_Render_Pending = False
            self._Sync_Render_Size()
            self._LOD_Wake()
            # Initialize only after attachment; Start() can otherwise create an independent GL window.
            Interactor = getattr(self._Interactor, '_Iren', None)
            if Interactor is not None and not Interactor.GetInitialized():
                Enable_Render = Interactor.GetEnableRender()
                Interactor.EnableRenderOff()
                try:
                    Interactor.Initialize()
                finally:
                    Interactor.SetEnableRender(Enable_Render)
            if self._Renderer is not None:
                self._Renderer.SetBackground(*self._RGB(self._Background, '#111827'))
                if Clip:
                    self._Reset_Clipping_Range()
            self._Update_Axes_Size()
            self._Camera_Frame_Overlay_Geometry()
            self._Shape_Arrows_Sync()
            if self._Render_Window is not None:
                try:
                    self._Render_Window.SetAbortRender(0)
                except Exception:
                    pass
                if self._GL_Widget_Alive() and hasattr(self._GL_Widget, 'Render'):
                    try:
                        if self._GL_Widget.Render() is False:
                            return False
                    except Exception as Error:
                        if UI.Platform == 'x11':
                            return self._GL_Widget._Report_GL_Error(str(Error))
                        self._Clear_GL_Widget()
                        return False
                else:
                    self._Render_Window.Render()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Render -> {E}')
            return False

    def _Operation_Overlay_Create(self):
        try:
            if self._Frame is None:
                return False
            if self._Operation_Frame is not None:
                return True
            Frame_Width = 390
            Frame_Height = 62
            Panel = UI.Panel(self._Frame)
            Panel.SetBackgroundColour(_Color('#0f172a', '#0f172a'))
            Panel.SetSize((Frame_Width, Frame_Height))
            Panel.Hide()
            Sizer = UI.BoxSizer(UI.VERTICAL)
            Panel.SetSizer(Sizer)
            self._Operation_Title_Label = UI.StaticText(Panel, label='Working')
            self._Operation_Meta_Label = UI.StaticText(Panel, label='')
            self._Operation_Progress = UI.Gauge(Panel, range=1000, style=UI.GA_HORIZONTAL)
            self._Operation_Title_Label.SetForegroundColour(_Color('#ffffff', '#ffffff'))
            self._Operation_Meta_Label.SetForegroundColour(_Color('#bfdbfe', '#bfdbfe'))
            self._Operation_Title_Label.SetFont(_Font(13, 'bold', 'Helvetica'))
            self._Operation_Meta_Label.SetFont(_Font(11, 'normal', 'Helvetica'))
            Sizer.Add(self._Operation_Title_Label, 0, UI.LEFT | UI.RIGHT | UI.TOP | UI.EXPAND, 12)
            Sizer.Add(self._Operation_Meta_Label, 0, UI.LEFT | UI.RIGHT | UI.EXPAND, 12)
            Sizer.Add(self._Operation_Progress, 0, UI.LEFT | UI.RIGHT | UI.BOTTOM | UI.EXPAND, 12)
            self._Operation_Frame = Panel
            self._Wx_Attach_Widget_Compat(Panel)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Operation_Overlay_Create -> {E}')
            return False

    def _Operation_Start_Tick(self):
        try:
            if self._Operation_Tick_Active:
                return True
            if self._Frame is None:
                return False
            self._Operation_Tick_Active = True
            self._Operation_Timer = self._Wx_Call_Later(250, self._Operation_Tick)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Operation_Start_Tick -> {E}')
            return False

    def _Operation_Tick(self):
        try:
            if len(self._Operation_Active) <= 0:
                self._Operation_Tick_Active = False
                self._Operation_Timer = None
                self._Operation_Render()
                return False
            self._Operation_Render()
            self._Operation_Timer = self._Wx_Call_Later(250, self._Operation_Tick)
            return True
        except Exception as E:
            self._Operation_Tick_Active = False
            self._Operation_Timer = None
            self._GUI.Error(f'{self._Type} -> _Operation_Tick -> {E}')
            return False

    def _Operation_Render(self):
        try:
            if self._Operation_Frame is None:
                return False
            if len(self._Operation_Active) <= 0:
                self._Operation_Frame.Hide()
                return True
            Key_Value = sorted(self._Operation_Active.keys())[-1]
            Record = self._Operation_Active.get(Key_Value, {})
            Text = self._Operation_Text(Record.get('Text', 'Working'))
            Progress = Record.get('Progress', None)
            Start = float(Record.get('Start', time.perf_counter()) or time.perf_counter())
            Seconds = max(time.perf_counter() - Start, 0.0)
            Meta = str(Record.get('Type', Key_Value)) + f'  {Seconds:.1f}s'
            if self._Operation_Title_Label is not None:
                self._Operation_Title_Label.SetLabel(Text)
            if self._Operation_Meta_Label is not None:
                self._Operation_Meta_Label.SetLabel(Meta)
            if self._Operation_Progress is not None:
                Value = 0 if Progress in [False, None, ''] else max(0, min(1000, int(float(Progress) * 1000)))
                self._Operation_Progress.SetValue(Value)
            Size = self._Operation_Frame.GetSize()
            Parent_Size = self._Frame.GetClientSize()
            Left = max(0, int((Parent_Size.width - Size.width) * 0.5))
            self._Operation_Frame.SetPosition((Left, 10))
            self._Operation_Frame.Show(True)
            self._Operation_Frame.Raise()
            self._Operation_Frame.Layout()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Operation_Render -> {E}')
            return False

    def Operation_End(self, Text=None, Key='Scene', Delay=0, Status='Done', Data=None):
        try:
            Key_Value = self._Operation_Key(Key)
            Result = self._Operation_Result_Data(Key_Value, Status=Status, Text=Text, Data=Data)
            self._Operation_Callback(Result)
            def End():
                try:
                    self._Operation_Active.pop(Key_Value, None)
                    self._Operation_Render()
                except Exception:
                    pass
            if Delay not in [False, None, '', 0]:
                self._Wx_Call_Later(int(float(Delay)), End)
            else:
                End()
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Operation_End -> {E}')
            return False

    def _Bind_Surface_Events(self):
        try:
            Widget = self._GL_Widget if self._GL_Widget_Alive() else self._Content
            if Widget is None:
                return False
            self._Unbind_Surface_Events()
            Bindings = []
            def Bind(Binder, Handler):
                try:
                    Widget.Bind(Binder, Handler)
                    Bindings.append((Widget, Binder, Handler))
                except Exception:
                    pass
            Bind(UI.EVT_ENTER_WINDOW, lambda Event: self._Surface_Focus(Event))
            Bind(UI.EVT_LEFT_DOWN, lambda Event: self._Handle_Surface_Left_Button_Down(self._Wx_Event_To_Surface(Event, 1)))
            Bind(UI.EVT_LEFT_UP, lambda Event: self._Handle_Surface_Button_Up(self._Wx_Event_To_Surface(Event, 1)))
            Bind(UI.EVT_RIGHT_DOWN, lambda Event: self._Handle_Surface_Right_Button_Down(self._Wx_Event_To_Surface(Event, 3)))
            Bind(UI.EVT_RIGHT_UP, lambda Event: self._Handle_Surface_Button_Up(self._Wx_Event_To_Surface(Event, 3)))
            Bind(UI.EVT_MOTION, lambda Event: self._Handle_Surface_Mouse_Move(self._Wx_Event_To_Surface(Event, None)))
            Bind(UI.EVT_MOUSE_CAPTURE_LOST, lambda Event: self._Mouse_Capture_Lost(Event))
            Bind(UI.EVT_KILL_FOCUS, self._Point_Pick_Undo_Cancel)
            Bind(UI.EVT_MOUSEWHEEL, lambda Event: self._Handle_Surface_Wheel(self._Wx_Event_To_Surface(Event, None)))
            Bind(UI.EVT_KEY_DOWN, lambda Event: self._Handle_Surface_Key(self._Wx_Event_To_Surface(Event, None)))
            self._Surface_Bindings = Bindings
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Bind_Surface_Events -> {E}')
            return False

    def _Unbind_Surface_Events(self):
        try:
            for Widget, Binder, Handler in list(getattr(self, '_Surface_Bindings', [])):
                try:
                    Widget.Unbind(Binder, handler=Handler)
                except Exception:
                    pass
            self._Surface_Bindings = []
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Unbind_Surface_Events -> {E}')
            return False

    def _Surface_Focus(self, Event=None):
        try:
            Widget = self._GL_Widget if self._GL_Widget_Alive() else self._Content
            if Widget is not None:
                Widget.SetFocus()
            try:
                if Event is not None:
                    Event.Skip()
            except Exception:
                pass
            return 'break'
        except Exception:
            return 'break'

    def _Surface_Shift_Down(self, Event):
        try:
            if hasattr(Event, 'ShiftDown'):
                return bool(Event.ShiftDown())
            return bool(int(getattr(Event, 'state', 0)) & 0x0001)
        except Exception:
            return False

    def _Surface_Control_Down(self, Event):
        try:
            if hasattr(Event, 'ControlDown'):
                return bool(Event.ControlDown())
            return bool(int(getattr(Event, 'state', 0)) & 0x0004)
        except Exception:
            return False

    def _Surface_To_GL_Y(self, Y):
        try:
            Width, Height = self._Wx_Size()
            return Height - int(Y)
        except Exception:
            return int(Y)

    def _Camera_Internal(self):
        try:
            if self._Renderer is not None:
                Camera_Object = self._Renderer.GetActiveCamera()
                Position = Camera_Object.GetPosition()
                Focal = Camera_Object.GetFocalPoint()
                Up = Camera_Object.GetViewUp()
                Width, Height = self._Wx_Size()
                if not Camera_Object.GetParallelProjection():
                    Camera_Object.ParallelProjectionOn()
                Projection = 'Orthographic'
                Return = {'X': float(Position[0]), 'Y': float(Position[1]), 'Z': float(Position[2]), 'Look_At_X': float(Focal[0]), 'Look_At_Y': float(Focal[1]), 'Look_At_Z': float(Focal[2]), 'Up_X': float(Up[0]), 'Up_Y': float(Up[1]), 'Up_Z': float(Up[2]), 'Projection': Projection, 'Orthographic_Size': float(Camera_Object.GetParallelScale()) * 2.0, 'Aspect': float(Width) / float(Height), 'Fov': float(Camera_Object.GetViewAngle()), 'Zoom': 1.0}
                self._Camera = dict(Return)
                return Return
            if hasattr(self, '_Camera') and isinstance(self._Camera, dict):
                return dict(self._Camera)
            return {'X': float(self._Camera_X), 'Y': float(self._Camera_Y), 'Z': float(self._Camera_Z), 'Look_At_X': float(self._Look_At_X), 'Look_At_Y': float(self._Look_At_Y), 'Look_At_Z': float(self._Look_At_Z), 'Up_X': float(self._Up_X), 'Up_Y': float(self._Up_Y), 'Up_Z': float(self._Up_Z), 'Projection': 'Orthographic', 'Orthographic_Size': float(self._Orthographic_Size or 0.0), 'Aspect': 0.0, 'Fov': 30.0, 'Zoom': 1.0}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Camera_Internal -> {E}')
            return {'X': 0.0, 'Y': -10.0, 'Z': 5.0, 'Look_At_X': 0.0, 'Look_At_Y': 0.0, 'Look_At_Z': 0.0, 'Up_X': 0.0, 'Up_Y': 0.0, 'Up_Z': 1.0, 'Projection': 'Orthographic', 'Orthographic_Size': 0.0, 'Aspect': 0.0, 'Fov': 30.0, 'Zoom': 1.0}

    def Set_Orthographic_View_From_Bounds(self, Minimum=None, Maximum=None, X=None, Y=None, Z=None, Look_At_X=None, Look_At_Y=None, Look_At_Z=None, Up_X=None, Up_Y=None, Up_Z=None, Margin=1.18, Duration=0.0):
        try:
            if Minimum is None or Maximum is None:
                Bounds = self.BBox(Numpy=False)
                Minimum = Bounds[0]
                Maximum = Bounds[1]
            Minimum_Value = np.asarray(Minimum, dtype=np.float64).reshape(3)
            Maximum_Value = np.asarray(Maximum, dtype=np.float64).reshape(3)
            Center_Value = (Minimum_Value + Maximum_Value) * 0.5
            Diagonal = max(float(np.linalg.norm(Maximum_Value - Minimum_Value)), 0.000001)
            X = Center_Value[0] if X is None else X
            Y = Center_Value[1] - Diagonal if Y is None else Y
            Z = Center_Value[2] + Diagonal if Z is None else Z
            Look_At_X = Center_Value[0] if Look_At_X is None else Look_At_X
            Look_At_Y = Center_Value[1] if Look_At_Y is None else Look_At_Y
            Look_At_Z = Center_Value[2] if Look_At_Z is None else Look_At_Z
            Up_X = 0.0 if Up_X is None else Up_X
            Up_Y = 0.0 if Up_Y is None else Up_Y
            Up_Z = 1.0 if Up_Z is None else Up_Z
            Camera_Point = np.asarray([X, Y, Z], dtype=np.float64)
            Target_Point = np.asarray([Look_At_X, Look_At_Y, Look_At_Z], dtype=np.float64)
            Forward = Target_Point - Camera_Point
            Forward_Length = max(float(np.linalg.norm(Forward)), 0.000001)
            Forward = Forward / Forward_Length
            Up = np.asarray(self._Safe_View_Up(Camera_Point.tolist(), Target_Point.tolist(), [Up_X, Up_Y, Up_Z]), dtype=np.float64)
            Right = np.cross(Forward, Up)
            Right = Right / max(float(np.linalg.norm(Right)), 0.000001)
            Up = np.cross(Right, Forward)
            Up = Up / max(float(np.linalg.norm(Up)), 0.000001)
            Corners = []
            for X_Value in [Minimum_Value[0], Maximum_Value[0]]:
                for Y_Value in [Minimum_Value[1], Maximum_Value[1]]:
                    for Z_Value in [Minimum_Value[2], Maximum_Value[2]]:
                        Corners.append(np.asarray([X_Value, Y_Value, Z_Value], dtype=np.float64) - Center_Value)
            Right_Values = [float(np.dot(Point, Right)) for Point in Corners]
            Up_Values = [float(np.dot(Point, Up)) for Point in Corners]
            Span_Right = max(max(Right_Values) - min(Right_Values), 0.000001)
            Span_Up = max(max(Up_Values) - min(Up_Values), 0.000001)
            Render_Width, Render_Height = self._Wx_Size()
            Aspect = max(float(Render_Width) / float(Render_Height), 0.000001)
            View_Size = max(Span_Up, Span_Right / Aspect, Diagonal * 0.015, 0.000001) * max(float(Margin), 1.0)
            Distance = max(Forward_Length, Diagonal * 2.5, 1.0)
            Camera_Point = Center_Value - Forward * Distance
            return self.Set_Camera(X=float(Camera_Point[0]), Y=float(Camera_Point[1]), Z=float(Camera_Point[2]), Look_At_X=float(Center_Value[0]), Look_At_Y=float(Center_Value[1]), Look_At_Z=float(Center_Value[2]), Up_X=float(Up[0]), Up_Y=float(Up[1]), Up_Z=float(Up[2]), Projection='Orthographic', Orthographic_Size=View_Size, Duration=Duration)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set_Orthographic_View_From_Bounds -> {E}')
            return self.Camera()

    def Create(self):
        try:
            # Start a new lifetime without accepting deferred work from the deleted Scene.
            if self._Frame is None and self._Destroyed:
                Generation, Request = self._LOD_Generation, self._LOD_Request
                self._Destroyed = False
                self._LOD_Init()
                self._LOD_Generation, self._LOD_Request = Generation+1, Request+1
                self._GL_Render_Pending = False
            if self._Frame is None:
                Base_Widget.Create(self)
                self._Frame = self._Widget
                if not self._Build_Renderer():
                    self._Initialized = False
                    return self
                self._Embed_Render_Window()
                self._Initialized = True
            self._Apply()
            self._Sync_Name()
            if not self._Display:
                self.Hide()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Create -> {E}')
            return self

    def _Destroy_Render_Window(self, Event=None):
        try:
            if Event is not None:
                try:
                    Event.Skip()
                except Exception:
                    pass
            if self._Destroyed:
                return True
            self._LOD_Close()
            self._Shape_Arrows_Clear(Notify=False)
            self._Destroyed = True
            self._Render_Queued = False
            self._Render_Sequence += 1
            self._Wx_Cancel_Timer(self._Render_After)
            self._Render_After = None
            self._Interaction_Mode = None
            self._Mouse_Capture_End()
            self._Wx_Cancel_Timer(self._Operation_Timer)
            self._Interaction_Stop()
            self._Unbind_Surface_Events()
            self._Remove_Interactor_Observers()
            self.Clear_Camera_Frame(Render=False)
            self._Remove_Axes()
            if self._Interactor is not None:
                try:
                    self._Interactor.Disable()
                except Exception:
                    pass
                try:
                    self._Interactor.SetInteractorStyle(None)
                except Exception:
                    pass
            if self._Render_Window is not None:
                try:
                    self._Render_Window.SetAbortRender(1)
                except Exception:
                    pass
                try:
                    if self._Renderer is not None:
                        self._Render_Window.RemoveRenderer(self._Renderer)
                except Exception:
                    pass
                try:
                    self._Render_Window.SetSize(1, 1)
                except Exception:
                    pass
                try:
                    self._Render_Window.Finalize()
                except Exception:
                    pass
            self._Render_Filter = None
            self._Canvas_Image = None
            self._Canvas_Photo = None
            self._Axes_Renderer = None
            self._Object_Axes_Renderer = None
            self._Object_Axes_Actor = None
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Destroy_Render_Window -> {E}')
            return False

    def Delete(self):
        try:
            self._Measurement_Clear()
            self.Clear()
            self._Destroy_Render_Window()
            Result = Base_Widget.Delete(self)
            self._Frame = None
            self._Content = None
            self._GL_Widget = None
            self._Render_Window = None
            self._Interactor = None
            self._Renderer = None
            self._Render_Filter = None
            self._Canvas_Image = None
            self._Canvas_Photo = None
            self._Axes_Actor = None
            self._Axes_Renderer = None
            self._Object_Axes_Actor = None
            self._Object_Axes_Renderer = None
            self._Camera_Frame_Overlay_Renderer = None
            self._Camera_Frame_Overlay_Actor = None
            self._Camera_Frame_Overlay_Data = None
            self._Camera_Frame_Overlay_Points = None
            self._Camera_Frame_Overlay_Config = None
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Show(self, Object_Id=None):
        try:
            if Object_Id is not None:
                return self.Object_Visible(Object_Id, True)
            self._Display = True
            if self._Widget is not None:
                self._Widget.Show(True)
                self._Apply()
            if self._On_Show:
                self._On_Show()
            self._Render_Soon()
            self._LOD_Wake()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show -> {E}')

    def Hide(self, Object_Id=None):
        try:
            if Object_Id is not None:
                return self.Object_Visible(Object_Id, False)
            self._Shape_Arrows_Suspend()
            self._Display = False
            self._Wx_Cancel_Timer(self._LOD_Timer)
            self._LOD_Timer = None
            if self._Widget is not None:
                self._Widget.Show(False)
            self._Notify_Parent_Box()
            if self._On_Hide:
                self._On_Hide()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide -> {E}')

    def Focus(self):
        try:
            Widget = self._GL_Widget if self._GL_Widget_Alive() else self._Content
            if Widget is not None:
                Widget.SetFocus()
            self._GUI.Focus_Set(self, self._Type)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Focus -> {E}')

    def Widget(self):
        return self._Frame if self._Frame is not None else self._Widget

    def Scene_Widget(self):
        if self._GL_Widget_Alive():
            return self._GL_Widget
        return self._Content

    def Deselect(self, Render=True):
        try:
            self._Shape_Arrows_Suspend()
            if self._Selected_Object is not None and self._Selected_Original is not None:
                Object = self._Objects.get(self._Selected_Object)
                Actor = Object.get('Actor') if Object else None
                if Actor is not None:
                    Actor.GetProperty().SetColor(*self._Selected_Original.get('Color', Actor.GetProperty().GetColor()))
                    Actor.GetProperty().SetOpacity(self._Selected_Original.get('Opacity', Actor.GetProperty().GetOpacity()))
            self._Selected_Object = None
            self._Selected_Object_Id = None
            self._Selected_Original = None
            self._Selected_Face = None
            if Render:
                self._Render_Soon()
            if self._On_Select:
                self._On_Select(SimpleNamespace(value=None, sender=self, Object_Id=None, Object=None))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Deselect -> {E}')
            return False

    def _Select_Object(self, Object_Id):
        try:
            self.Deselect(Render=False)
            Object = self._Objects.get(Object_Id)
            if not Object:
                return False
            Actor = Object.get('Actor')
            self._Selected_Object = Object_Id
            self._Selected_Object_Id = Object_Id
            self._Selected_Original = {'Color': Actor.GetProperty().GetColor(), 'Opacity': Actor.GetProperty().GetOpacity()}
            try:
                if Object.get('Type') not in ['Box', 'Sphere', 'Cylinder']:
                    Actor.GetProperty().SetColor(*self._RGB(self._Selected_Color, '#f97316'))
                    Actor.GetProperty().SetOpacity(float(self._Selected_Opacity))
            except Exception:
                pass
            self._Render_Soon()
            if self._On_Select:
                self._On_Select(SimpleNamespace(value=Object_Id, sender=self, Object_Id=Object_Id, Object=Object))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Select_Object -> {E}')
            return False
