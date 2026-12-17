from copy import deepcopy
from types import SimpleNamespace
import math
import numpy as np
from . import X_Scene_Geometry as Scene_Geometry
from .X_Scene_Geometry import _Array_From_Numpy, _Array_To_Numpy
from . import X_Scene_Kernels as CPU

class _Scene_Arrows:
    def _Shape_Arrows_Init(self):
        # Keep manipulation overlays separate from scene objects and processing geometry.
        self._Shape_Arrow_Config = None
        self._Shape_Arrow_Handles = []
        self._Shape_Arrow_Drag = None
        self._Shape_Arrow_Hover = None
        self._Shape_Arrow_Sync_Key = None

    def _Shape_Arrows_Number(self, Value, Default, Minimum, Maximum):
        Number = float(Default if Value is None else Value)
        if not math.isfinite(Number):
            raise ValueError('Shape arrow values must be finite')
        return max(float(Minimum), min(float(Maximum), Number))

    def _Shape_Arrows_Style(self, Style=None):
        if Style is not None and not isinstance(Style, dict):
            raise ValueError('Shape arrow Style must be a dictionary')
        Result = {'X_Color': '#ef4444', 'Y_Color': '#22c55e', 'Z_Color': '#3b82f6', 'Hover_Color': '#facc15', 'Active_Color': '#ffffff', 'Disabled_Color': '#64748b', 'Text_Color': '#e5e7eb', 'Handle_Size': 42.0, 'Line_Width': 3.0, 'Hit_Size': 8.0, 'Font_Size': 12.0, 'Font_Family': 'Arial', 'Font_Bold': False, 'Action_Label': ''}
        Result.update({Key: Value for Key, Value in (Style or {}).items() if Key in Result})
        for Key in ['X_Color', 'Y_Color', 'Z_Color', 'Hover_Color', 'Active_Color', 'Disabled_Color', 'Text_Color']:
            Result[Key] = str(Result[Key])
        for Key, Minimum, Maximum in [('Handle_Size', 20.0, 160.0), ('Line_Width', 1.0, 12.0), ('Hit_Size', 3.0, 24.0), ('Font_Size', 6.0, 48.0)]:
            Result[Key] = self._Shape_Arrows_Number(Result[Key], Result[Key], Minimum, Maximum)
        Result['Font_Family'] = str(Result['Font_Family'])
        Result['Font_Bold'] = bool(Result['Font_Bold'])
        Result['Action_Label'] = str(Result['Action_Label'])
        return Result

    def Shape_Arrows(self, Object_Id=None, Action='Resize', Enabled=True, Locked_Axes=None, Style=None):
        # Select the action for six local-axis handles without changing the shape itself.
        try:
            if Object_Id in [None, False, ''] or not bool(Enabled):
                self._Shape_Arrows_Clear()
                self._Render_Soon()
                return True
            Action_Value = str(Action).strip().title()
            if Action_Value not in ['Resize', 'Rotate', 'Move']:
                raise ValueError('Shape arrow Action must be Resize, Rotate, or Move')
            if Locked_Axes is not None and not isinstance(Locked_Axes, (str, list, tuple, set)):
                raise ValueError('Shape arrow Locked_Axes must be an axis or a list of axes')
            Axis_Values = [Locked_Axes] if isinstance(Locked_Axes, str) else [] if Locked_Axes is None else list(Locked_Axes)
            Axes = sorted(set(str(Axis).strip().upper() for Axis in Axis_Values))
            if any(Axis not in ['X', 'Y', 'Z'] for Axis in Axes):
                raise ValueError('Shape arrow Locked_Axes accepts X, Y, and Z only')
            Value = int(Object_Id)
            Frame = self._Shape_Arrows_Frame(Value)
            if Frame is None:
                return False
            Config = {'Object_Id': Value, 'Action': Action_Value, 'Locked_Axes': Axes, 'Style': self._Shape_Arrows_Style(Style)}
            Current = getattr(self, '_Shape_Arrow_Config', None)
            if self._Shape_Arrow_Drag is not None and (not Current or any(Current.get(Key) != Config.get(Key) for Key in ['Object_Id', 'Action', 'Locked_Axes'])):
                self.Cancel_Shape_Arrow_Drag()
            self._Shape_Arrow_Config = Config
            self._Shape_Arrows_Sync()
            self._Render_Soon()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Arrows -> {E}')
            return False

    def Cancel_Shape_Arrow_Drag(self):
        # Escape and context changes restore the exact geometry captured before the drag.
        try:
            return self._Shape_Arrows_End(Cancel=True) if self._Shape_Arrow_Drag is not None else False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Cancel_Shape_Arrow_Drag -> {E}')
            return False

    def _Shape_Arrows_Matrix(self, Actor):
        Matrix = Actor.GetMatrix()
        return np.asarray([[Matrix.GetElement(Row, Column) for Column in range(4)] for Row in range(4)], dtype=np.float64)

    def _Shape_Arrows_Frame(self, Object_Id=None):
        # Obtain true face axes from geometry; selected-face picking describes the camera plane.
        try:
            Config = getattr(self, '_Shape_Arrow_Config', None) or {}
            Object = self._Objects.get(Config.get('Object_Id') if Object_Id is None else Object_Id)
            if not Object or Object.get('Type') not in ['Box', 'Plane_3D', 'Cylinder', 'Sphere']:
                return None
            Actor = Object.get('Actor')
            if Actor is None or Actor.GetUserMatrix() is not None or Actor.GetMapper() is None:
                return None
            Matrix = self._Shape_Arrows_Matrix(Actor)
            Scale = np.linalg.norm(Matrix[:3, :3], axis=0)
            if not np.all(np.isfinite(Matrix)) or np.any(Scale <= 1e-12) or np.any(np.asarray(Actor.GetScale()) <= 0.0):
                return None
            Data = Object.get('Data', {})
            Type = Object.get('Type')
            Source = Actor.GetMapper().GetInputAlgorithm()
            Axes = Matrix[:3, :3] / Scale
            Center_Local = np.asarray(self._Actor_Local_Center(Actor), dtype=np.float64)
            Center = (Matrix @ np.append(Center_Local, 1.0))[:3]
            Shape = deepcopy(self.Object_Get_Shape(Object.get('ID')))
            if not isinstance(Shape, dict):
                return None
            Points = None
            if Type == 'Box':
                if not all(hasattr(Source, Name) for Name in ['SetXLength', 'SetYLength', 'SetZLength']):
                    return None
                Dimensions = np.asarray([Source.GetXLength(), Source.GetYLength(), Source.GetZLength()], dtype=np.float64) * Scale
                Half = Dimensions * 0.5
                Shape['Size'] = Dimensions.tolist()
            elif Type == 'Sphere':
                if not hasattr(Source, 'SetRadius') or not np.allclose(Scale, Scale[0], rtol=1e-6, atol=1e-12):
                    return None
                Radius = float(Source.GetRadius()) * float(Scale[0])
                Half = np.full(3, Radius, dtype=np.float64)
                Shape['Radius'] = Radius
            elif Type == 'Cylinder':
                if not hasattr(Source, 'SetRadius') or not hasattr(Source, 'SetHeight') or not np.isclose(Scale[0], Scale[2], rtol=1e-6, atol=1e-12):
                    return None
                Axis = str(Data.get('Axis', 'Z')).strip().upper()
                Axis_Index = ['X', 'Y', 'Z'].index(Axis) if Axis in ['X', 'Y', 'Z'] else 2
                Basis = np.eye(3, dtype=np.float64)
                if Axis_Index == 2:
                    Basis = np.asarray([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])
                elif Axis_Index == 0:
                    Basis = np.asarray([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])
                Axes = Axes @ Basis
                Radius = float(Source.GetRadius()) * float(Scale[0])
                Height = float(Source.GetHeight()) * float(Scale[1])
                Half = np.full(3, Radius, dtype=np.float64)
                Half[Axis_Index] = Height * 0.5
                Shape.update({'Radius': Radius, 'Height': Height, 'Axis': Axis})
            else:
                Local = np.asarray(Data.get('Points', []), dtype=np.float64).reshape((-1, 3))
                if len(Local) != 4:
                    return None
                Points = (np.column_stack((Local, np.ones(4))) @ Matrix.T)[:, :3]
                Edge_X = Points[1] - Points[0]
                Edge_Y = Points[3] - Points[0]
                Width = float(np.linalg.norm(Edge_X))
                Height = float(np.linalg.norm(Edge_Y))
                if min(Width, Height) <= 1e-12 or not np.allclose(Points[2], Points[1] + Points[3] - Points[0], rtol=1e-6, atol=1e-8):
                    return None
                Axis_X = Edge_X / Width
                Axis_Y = Edge_Y / Height
                if abs(float(np.dot(Axis_X, Axis_Y))) > 1e-6:
                    return None
                Axes = np.column_stack((Axis_X, Axis_Y, np.cross(Axis_X, Axis_Y)))
                Center = np.mean(Points, axis=0)
                Center_Local = (np.linalg.inv(Matrix) @ np.append(Center, 1.0))[:3]
                Half = np.asarray([Width * 0.5, Height * 0.5, 0.0])
                Shape.update({'Points': Points.tolist(), 'Width': Width, 'Height': Height, 'Normal': Axes[:, 2].tolist(), 'Axis_X': Axes[:, 0].tolist(), 'Axis_Y': Axes[:, 1].tolist()})
            if not np.all(np.isfinite(Half)) or np.any(Half[:2] <= 1e-12) or Type != 'Plane_3D' and Half[2] <= 1e-12:
                return None
            Shape['Center'] = Center.tolist()
            return {'Object': Object, 'Actor': Actor, 'Source': Source, 'Type': Type, 'Matrix': Matrix, 'Scale': Scale, 'Center': Center, 'Center_Local': Center_Local, 'Axes': Axes, 'Half': Half, 'Points': Points, 'Shape': Shape}
        except Exception:
            return None

    def _Shape_Arrows_Active(self):
        Config = getattr(self, '_Shape_Arrow_Config', None)
        if not Config or getattr(self, '_Destroyed', False) or not getattr(self, '_Display', True) or self._Renderer is None:
            return False
        Object = self._Objects.get(Config.get('Object_Id'))
        return bool(Object and self._Selected_Object == Config.get('Object_Id') and Object.get('Visible', True) and Object.get('Actor') is not None and Object['Actor'].GetVisibility() and not self._Point_Pick_Active() and not self._Navigation_Pivot_Pick_Active())

    def _Shape_Arrows_Remove_Actors(self):
        for Handle in list(getattr(self, '_Shape_Arrow_Handles', [])):
            for Key in ['Actor', 'Label']:
                if self._Renderer is not None and Handle.get(Key) is not None:
                    self._Renderer.RemoveViewProp(Handle[Key])
        self._Shape_Arrow_Handles = []
        self._Shape_Arrow_Hover = None
        self._Shape_Arrow_Sync_Key = None

    def _Shape_Arrows_Clear(self, Notify=True):
        if getattr(self, '_Shape_Arrow_Drag', None) is not None:
            self._Shape_Arrows_End(Cancel=True, Notify=Notify)
        self._Shape_Arrow_Config = None
        self._Shape_Arrows_Remove_Actors()

    def _Shape_Arrows_Suspend(self):
        if getattr(self, '_Shape_Arrow_Drag', None) is not None:
            self.Cancel_Shape_Arrow_Drag()
        self._Shape_Arrows_Remove_Actors()

    def _Shape_Arrows_Create_Handles(self):
        for Axis in ['X', 'Y', 'Z']:
            for Sign in [-1, 1]:
                Data = Scene_Geometry.Poly()
                Points = Scene_Geometry.Points()
                Points.SetNumberOfPoints(7)
                Cells = Scene_Geometry.Cells()
                for Ids in [[0, 1, 2, 3], [4, 5, 6]]:
                    Cells.InsertNextCell(len(Ids))
                    for Id in Ids:
                        Cells.InsertCellPoint(Id)
                Data.SetPoints(Points)
                Data.SetPolys(Cells)
                Mapper = Scene_Geometry.Mapper()
                Mapper.SetInputData(Data)
                Actor = Scene_Geometry.Actor2D()
                Actor.SetMapper(Mapper)
                Actor.PickableOff()
                Actor.UseBoundsOff()
                Label = Scene_Geometry.TextActor()
                Label.PickableOff()
                Label.UseBoundsOff()
                self._Renderer.AddViewProp(Actor)
                self._Renderer.AddViewProp(Label)
                self._Shape_Arrow_Handles.append({'Axis': Axis, 'Sign': Sign, 'Actor': Actor, 'Label': Label, 'Data': Data, 'Points': Points, 'Geometry_Key': None, 'Enabled': False})

    def _Shape_Arrows_Draw_Handle(self, Handle, Start, End, Style, Visible=True):
        Direction = End - Start
        Length = max(float(np.linalg.norm(Direction)), 1e-12)
        Unit = Direction / Length
        Across = np.asarray([-Unit[1], Unit[0]])
        Geometry_Key = (tuple(Start), tuple(End), Style['Handle_Size'], Style['Line_Width'])
        if Handle['Geometry_Key'] != Geometry_Key:
            Head_Length = min(Length * 0.4, max(9.0, Style['Handle_Size'] * 0.24))
            Half_Width = float(Style['Line_Width']) * 0.5
            Head_Width = max(Half_Width * 2.5, Head_Length * 0.55)
            Neck = End - Unit * Head_Length
            Corners = [Start + Across * Half_Width, Neck + Across * Half_Width, Neck - Across * Half_Width, Start - Across * Half_Width, Neck + Across * Head_Width, End, Neck - Across * Head_Width]
            for Index, Point in enumerate(Corners):
                Handle['Points'].SetPoint(Index, float(Point[0]), float(Point[1]), 0.0)
            Handle['Points'].Modified()
            Handle['Geometry_Key'] = Geometry_Key
        Drag = getattr(self, '_Shape_Arrow_Drag', None)
        Active = bool(Drag and Drag['Axis'] == Handle['Axis'] and Drag['Sign'] == Handle['Sign'])
        Hover = self._Shape_Arrow_Hover == (Handle['Axis'], Handle['Sign'])
        Color = Style['Disabled_Color'] if not Handle['Enabled'] else Style['Active_Color'] if Active else Style['Hover_Color'] if Hover else Style[Handle['Axis'] + '_Color']
        Handle['Actor'].GetProperty().SetColor(*self._RGB(Color))
        Handle['Actor'].SetVisibility(bool(Visible))
        Text = ('+' if Handle['Sign'] > 0 else '-') + Handle['Axis']
        if Active:
            Text = (Style['Action_Label'] or Drag['Action']) + ' ' + Text + ' ' + format(float(Drag.get('Delta', 0.0)), '+.3f') + (' deg' if Drag['Action'] == 'Rotate' else '')
        Handle['Label'].SetInput(Text)
        Handle['Label'].SetDisplayPosition(int(round(End[0] + Unit[0] * 6.0)), int(round(End[1] + Unit[1] * 6.0)))
        Property = Handle['Label'].GetTextProperty()
        Property.SetColor(*self._RGB(Style['Text_Color'] if Handle['Enabled'] else Style['Disabled_Color']))
        Property.SetFontSize(int(round(Style['Font_Size'])))
        Property.SetBold(bool(Style['Font_Bold']))
        Family = str(Style['Font_Family']).lower()
        if 'courier' in Family or 'mono' in Family:
            Property.SetFontFamilyToCourier()
        elif 'times' in Family or 'serif' in Family and 'sans' not in Family:
            Property.SetFontFamilyToTimes()
        else:
            Property.SetFontFamilyToArial()
        Property.SetJustificationToCentered()
        Property.SetVerticalJustificationToCentered()
        Handle['Label'].SetVisibility(bool(Visible))

    def _Shape_Arrows_Sync(self):
        # Overlay coordinates use physical screen pixels and do not participate in camera fitting.
        try:
            if not self._Shape_Arrows_Active():
                if self._Shape_Arrow_Handles:
                    self._Shape_Arrows_Remove_Actors()
                return False
            Frame = self._Shape_Arrows_Frame()
            if Frame is None:
                self._Shape_Arrows_Remove_Actors()
                return False
            if not self._Shape_Arrow_Handles:
                self._Shape_Arrows_Create_Handles()
            Config = self._Shape_Arrow_Config
            Style = Config['Style']
            Width, Height = self._Wx_Size()
            Camera = self._Renderer.GetActiveCamera()
            Drag = self._Shape_Arrow_Drag
            Drag_Key = (Drag['Action'], Drag['Axis'], Drag['Sign'], Drag.get('Delta', 0.0)) if Drag is not None else None
            Sync_Key = (Config['Object_Id'], tuple(Frame['Center']), tuple(Frame['Axes'].ravel()), tuple(Frame['Half']), Camera.GetMTime(), tuple(self._Renderer.GetViewport()), Width, Height, Config['Action'], tuple(Config['Locked_Axes']), tuple(Style.items()), self._Shape_Arrow_Hover, Drag_Key)
            if self._Shape_Arrow_Sync_Key == Sync_Key:
                return True
            World_Per_Pixel = max(float(Camera.GetParallelScale()) * 2.0 / max(1.0, float(Height)), 1e-12)
            Center_Display = np.asarray(self._World_To_Display_Point(Frame['Center'])[:2])
            for Handle in self._Shape_Arrow_Handles:
                Index = ['X', 'Y', 'Z'].index(Handle['Axis'])
                World_Axis = Frame['Axes'][:, Index]
                Axis_Display = np.asarray(self._World_To_Display_Point(Frame['Center'] + World_Axis)[:2]) - Center_Display
                Axis_Pixels = float(np.linalg.norm(Axis_Display))
                View_Fraction = Axis_Pixels * World_Per_Pixel
                Direction = Axis_Display / max(Axis_Pixels, 1e-12) * Handle['Sign']
                Face = Frame['Center'] + World_Axis * float(Frame['Half'][Index]) * Handle['Sign']
                Face_Display = np.asarray(self._World_To_Display_Point(Face)[:2])
                Start = Face_Display + Direction * max(5.0, Style['Line_Width'] * 2.0)
                End = Start + Direction * Style['Handle_Size']
                Enabled = Handle['Axis'] not in Config['Locked_Axes'] and View_Fraction >= 0.12 and not (Frame['Type'] == 'Plane_3D' and Config['Action'] == 'Resize' and Handle['Axis'] == 'Z')
                Visible = bool(Axis_Pixels > 1e-10 and np.all(np.isfinite(Start)) and np.all(np.isfinite(End)))
                Handle.update({'World_Axis': World_Axis.tolist(), 'Display_Start': Start.tolist(), 'Display_End': End.tolist(), 'Projection': Axis_Display.tolist(), 'Enabled': bool(Enabled and Visible), 'Visible': Visible})
                self._Shape_Arrows_Draw_Handle(Handle, Start, End, Style, Visible=Visible)
            self._Shape_Arrow_Sync_Key = Sync_Key
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Arrows_Render -> {E}')
            self._Shape_Arrows_Remove_Actors()
            return False

    def _Shape_Arrows_Hit(self, X, Y):
        if not self._Shape_Arrows_Active():
            return None
        Point = np.asarray([float(X), float(Y)])
        Hit_Size = float(self._Shape_Arrow_Config['Style']['Hit_Size'])
        Best = None
        Best_Score = float('inf')
        for Handle in self._Shape_Arrow_Handles:
            if not Handle.get('Visible', False):
                continue
            Start = np.asarray(Handle['Display_Start'])
            End = np.asarray(Handle['Display_End'])
            Segment = End - Start
            Factor = max(0.0, min(1.0, float(np.dot(Point - Start, Segment)) / max(float(np.dot(Segment, Segment)), 1e-12)))
            Distance = float(np.linalg.norm(Point - (Start + Factor * Segment)))
            Score = Distance + float(np.linalg.norm(Point - End)) * 0.001
            if Distance <= Hit_Size and Score < Best_Score:
                Best = Handle
                Best_Score = Score
        return Best

    def _Shape_Arrows_Hover_Move(self, X, Y):
        Handle = self._Shape_Arrows_Hit(X, Y)
        Hover = (Handle['Axis'], Handle['Sign']) if Handle is not None else None
        if Hover != self._Shape_Arrow_Hover:
            self._Shape_Arrow_Hover = Hover
            self._Render_Soon()
        return Handle is not None

    def _Shape_Arrows_Begin(self, X, Y, Surface_Mode=False):
        if self._Shape_Arrow_Drag is not None:
            return True
        self._Shape_Arrows_Sync()
        Handle = self._Shape_Arrows_Hit(X, self._Surface_To_GL_Y(Y) if Surface_Mode else Y)
        if Handle is None:
            return False
        if not Handle['Enabled']:
            self._Interaction_Mode = 'Object_Arrow_Locked'
            self._Manipulate_Start_Object_Id = None
            self._Mouse_Start_X = self._Mouse_Last_X = int(X)
            self._Mouse_Start_Y = self._Mouse_Last_Y = int(Y)
            self._Mouse_Moved = False
            return True
        self._Shape_Arrows_Begin_Handle(Handle, X, Y, Surface_Mode=Surface_Mode)
        return True

    def _Shape_Arrows_Begin_Handle(self, Handle, X, Y, Surface_Mode=False):
        # A gesture owns immutable start geometry and a frozen positive local axis.
        if not self._Shape_Arrows_Active() or not Handle.get('Enabled', False) or self._Shape_Arrow_Drag is not None:
            return False
        Frame = self._Shape_Arrows_Frame()
        if Frame is None:
            return False
        if Handle.get('Axis') not in ['X', 'Y', 'Z'] or Handle.get('Sign') not in [-1, 1] or Handle['Axis'] in self._Shape_Arrow_Config['Locked_Axes']:
            return False
        if Frame['Type'] == 'Plane_3D' and self._Shape_Arrow_Config['Action'] == 'Resize' and Handle['Axis'] == 'Z':
            return False
        Actor = Frame['Actor']
        Object = Frame['Object']
        Source = Frame['Source']
        Values = {}
        if Frame['Type'] == 'Box':
            Values = {'Width': Source.GetXLength(), 'Depth': Source.GetYLength(), 'Height': Source.GetZLength()}
        elif Frame['Type'] == 'Cylinder':
            Values = {'Radius': Source.GetRadius(), 'Height': Source.GetHeight()}
        elif Frame['Type'] == 'Sphere':
            Values = {'Radius': Source.GetRadius()}
        self._Shape_Arrow_Drag = {'Object_Id': self._Shape_Arrow_Config['Object_Id'], 'Action': self._Shape_Arrow_Config['Action'], 'Axis': Handle['Axis'], 'Sign': int(Handle['Sign']), 'Frame': Frame, 'Start_Shape': deepcopy(Frame['Shape']), 'Data': deepcopy(Object.get('Data', {})), 'Transform': deepcopy(Object.get('Transform', {})), 'Position': tuple(Actor.GetPosition()), 'Rotation': tuple(Actor.GetOrientation()), 'Scale': tuple(Actor.GetScale()), 'Origin': tuple(Actor.GetOrigin()), 'Source_Values': Values, 'Projection': np.asarray(Handle['Projection'], dtype=np.float64), 'Mouse': np.asarray([float(X), float(self._Surface_To_GL_Y(Y) if Surface_Mode else Y)]), 'Delta': 0.0, 'Changed': False, 'Last_Notify': None}
        self._Interaction_Mode = 'Object_Arrow'
        self._Manipulate_Start_Object_Id = self._Shape_Arrow_Config['Object_Id']
        self._Mouse_Start_X = self._Mouse_Last_X = int(X)
        self._Mouse_Start_Y = self._Mouse_Last_Y = int(Y)
        self._Mouse_Moved = False
        self._Interaction_Surface_Mode = bool(Surface_Mode)
        self._Mouse_Rotate_Pivot_Clear(Render=False)
        if not self._Shape_Arrows_Notify('Object_Arrow_Start', self._Shape_Arrow_Drag):
            self.Cancel_Shape_Arrow_Drag()
            return False
        self._Render_Soon()
        return self._Shape_Arrow_Drag is not None

    def _Shape_Arrows_Set_Source(self, Drag, Values):
        Source = Drag['Frame']['Source']
        Type = Drag['Frame']['Type']
        if Type == 'Box':
            Source.SetXLength(float(Values['Width']))
            Source.SetYLength(float(Values['Depth']))
            Source.SetZLength(float(Values['Height']))
        elif Type in ['Cylinder', 'Sphere']:
            Source.SetRadius(float(Values['Radius']))
            if Type == 'Cylinder':
                Source.SetHeight(float(Values['Height']))
        if Type != 'Plane_3D':
            Source.Update()

    def _Shape_Arrows_Set_Plane(self, Object, Local):
        Poly = Object['Actor'].GetMapper().GetInput()
        Points = Poly.GetPoints()
        for Index, Point in enumerate(Local):
            Points.SetPoint(Index, float(Point[0]), float(Point[1]), float(Point[2]))
        Points.Modified()
        Poly.Modified()
        Object['Data']['Points'] = np.asarray(Local, dtype=np.float64).copy()

    def _Shape_Arrows_Restore_Pose(self, Drag):
        Actor = Drag['Frame']['Actor']
        Actor.SetOrigin(*Drag['Origin'])
        Actor.SetScale(*Drag['Scale'])
        Actor.SetOrientation(*Drag['Rotation'])
        Actor.SetPosition(*Drag['Position'])

    def _Shape_Arrows_Store_Transform(self, Object):
        Actor = Object['Actor']
        Transform = dict(Object.get('Transform', {}))
        for Names, Values in [(['X', 'Y', 'Z'], Actor.GetPosition()), (['RX', 'RY', 'RZ'], Actor.GetOrientation()), (['SX', 'SY', 'SZ'], Actor.GetScale())]:
            for Name, Value in zip(Names, Values):
                Transform[Name] = float(Value)
        Object['Transform'] = Transform

    def _Shape_Arrows_Rotate(self, Drag, Delta):
        Frame = Drag['Frame']
        Axis = Frame['Axes'][:, ['X', 'Y', 'Z'].index(Drag['Axis'])]
        Angle = math.radians(float(Delta))
        X, Y, Z = Axis.tolist()
        Cross = np.asarray([[0.0, -Z, Y], [Z, 0.0, -X], [-Y, X, 0.0]])
        Rotation = np.eye(3) * math.cos(Angle) + (1.0 - math.cos(Angle)) * np.outer(Axis, Axis) + math.sin(Angle) * Cross
        Matrix = Scene_Geometry.Matrix()
        Matrix.Identity()
        Orientation = Rotation @ (Frame['Matrix'][:3, :3] / Frame['Scale'])
        for Row in range(3):
            for Column in range(3):
                Matrix.SetElement(Row, Column, float(Orientation[Row, Column]))
        Transform = Scene_Geometry.Transform()
        Transform.SetMatrix(Matrix)
        Actor = Frame['Actor']
        Actor.SetOrientation(*Transform.GetOrientation())
        Current = (self._Shape_Arrows_Matrix(Actor) @ np.append(Frame['Center_Local'], 1.0))[:3]
        Actor.SetPosition(*(np.asarray(Actor.GetPosition()) + Frame['Center'] - Current).tolist())

    def _Shape_Arrows_Resize(self, Drag, Delta):
        Frame = Drag['Frame']
        Object = Frame['Object']
        Index = ['X', 'Y', 'Z'].index(Drag['Axis'])
        Axis = Frame['Axes'][:, Index]
        Values = dict(Drag['Source_Values'])
        Outward = float(Delta) * Drag['Sign']
        Radius_Mode = Frame['Type'] == 'Sphere' or Frame['Type'] == 'Cylinder' and Drag['Axis'] != str(Drag['Data'].get('Axis', 'Z')).upper()
        Start_Size = float(Frame['Half'][Index]) * (1.0 if Radius_Mode else 2.0)
        Size = max(1e-6, Start_Size + Outward)
        Outward = Size - Start_Size
        Factor = Size / max(Start_Size, 1e-12)
        if not math.isfinite(Size) or not math.isfinite(Factor):
            raise ValueError('Shape resize exceeds the supported numeric range')
        if Frame['Type'] == 'Box':
            Values[['Width', 'Depth', 'Height'][Index]] *= Factor
        elif Frame['Type'] in ['Cylinder', 'Sphere']:
            Values['Radius' if Radius_Mode else 'Height'] *= Factor
        if not Radius_Mode:
            Frame['Actor'].SetPosition(*(np.asarray(Drag['Position']) + Axis * Outward * Drag['Sign'] * 0.5).tolist())
        if Frame['Type'] == 'Plane_3D':
            Offset = Frame['Points'] - Frame['Center']
            Resized = Frame['Points'] + np.outer(Offset @ Axis, Axis) * (Factor - 1.0) + Axis * Outward * Drag['Sign'] * 0.5
            Inverse = np.linalg.inv(self._Shape_Arrows_Matrix(Frame['Actor']))
            Local = (np.column_stack((Resized, np.ones(len(Resized)))) @ Inverse.T)[:, :3]
            self._Shape_Arrows_Set_Plane(Object, Local)
        else:
            self._Shape_Arrows_Set_Source(Drag, Values)
            Object['Data'].update({Name: float(Value) for Name, Value in Values.items()})
        return Outward * Drag['Sign']

    def _Shape_Arrows_Move(self, X, Y):
        try:
            return self._Shape_Arrows_Apply(X, Y)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Arrows_Drag -> {E}')
            self.Cancel_Shape_Arrow_Drag()
            return False

    def _Shape_Arrows_Apply(self, X, Y):
        # Convert screen motion once against the start axis, with no DB or transform callbacks.
        Drag = getattr(self, '_Shape_Arrow_Drag', None)
        if Drag is None:
            return False
        if not self._Shape_Arrows_Active() or self._Objects.get(Drag['Object_Id']) is not Drag['Frame']['Object']:
            self.Cancel_Shape_Arrow_Drag()
            return False
        Difference = np.asarray([float(X), float(Y)]) - Drag['Mouse']
        if not np.all(np.isfinite(Difference)):
            return False
        if not Drag['Changed'] and float(np.linalg.norm(Difference)) < 3.0:
            return False
        Projection = Drag['Projection']
        Projection_Length = float(np.linalg.norm(Projection))
        if Projection_Length <= 1e-12:
            return False
        Delta = float(np.dot(Difference, Projection)) / (Projection_Length if Drag['Action'] == 'Rotate' else Projection_Length * Projection_Length)
        if Drag['Action'] == 'Rotate':
            Delta *= self._Shape_Arrows_Number(getattr(self, '_Manipulate_Rotate_Scale', 0.25), 0.25, 0.001, 20.0)
        if not math.isfinite(Delta):
            return False
        Frame = Drag['Frame']
        Object = Frame['Object']
        self._Shape_Arrows_Restore_Pose(Drag)
        Object['Data'] = deepcopy(Drag['Data'])
        if Drag['Action'] == 'Move':
            Axis = Frame['Axes'][:, ['X', 'Y', 'Z'].index(Drag['Axis'])]
            Frame['Actor'].SetPosition(*(np.asarray(Drag['Position']) + Axis * Delta).tolist())
        elif Drag['Action'] == 'Rotate':
            self._Shape_Arrows_Rotate(Drag, Delta)
        else:
            Delta = self._Shape_Arrows_Resize(Drag, Delta)
        self._Shape_Arrows_Store_Transform(Object)
        Drag['Delta'] = float(Delta)
        Drag['Changed'] = not math.isclose(float(Delta), 0.0, rel_tol=0.0, abs_tol=1e-10)
        if Drag.get('Last_Notify') is None or not math.isclose(float(Drag['Last_Notify']), float(Delta), rel_tol=1e-12, abs_tol=1e-10):
            Drag['Last_Notify'] = float(Delta)
            if not self._Shape_Arrows_Notify('Object_Arrow_Update', Drag):
                self.Cancel_Shape_Arrow_Drag()
                return False
        return True

    def _Shape_Arrows_Notify(self, Name, Drag):
        if not self._On_Change:
            return True
        Frame = self._Shape_Arrows_Frame(Drag['Object_Id'])
        Shape = deepcopy(Frame['Shape'] if Frame is not None else Drag['Start_Shape'])
        Data = {'Object_Id': Drag['Object_Id'], 'Action': Drag['Action'], 'Axis': Drag['Axis'], 'Sign': Drag['Sign'], 'Shape': Shape, 'Start_Shape': deepcopy(Drag['Start_Shape']), 'Delta': float(Drag.get('Delta', 0.0)), 'Changed': bool(Drag.get('Changed', False))}
        Event = SimpleNamespace(name=Name, value=Drag['Object_Id'], data=deepcopy(Data), sender=self, **Data)
        try:
            return self._On_Change(Event) is not False
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Shape_Arrows_Notify -> {E}')
            return False

    def _Shape_Arrows_Restore(self, Drag):
        Object = self._Objects.get(Drag['Object_Id'])
        if Object is Drag['Frame']['Object']:
            self._Shape_Arrows_Restore_Pose(Drag)
            Object['Data'] = deepcopy(Drag['Data'])
            Object['Transform'] = deepcopy(Drag['Transform'])
            if Drag['Frame']['Type'] == 'Plane_3D':
                self._Shape_Arrows_Set_Plane(Object, Drag['Data']['Points'])
            else:
                self._Shape_Arrows_Set_Source(Drag, Drag['Source_Values'])
            Drag['Delta'] = 0.0
            Drag['Changed'] = False
        return True

    def _Shape_Arrows_Finish(self, X, Y, Surface_Mode=False, Cancel=False):
        # Finalize geometry and callbacks before the one final full-quality frame.
        self._Render_Interaction_Final(X, Y, Surface_Mode=Surface_Mode, Render=False)
        self._Shape_Arrows_End(Cancel=Cancel, Render=False)
        return self._Render_Now(Clip=True, Notify=True)

    def _Shape_Arrows_End(self, Cancel=False, Notify=True, Render=True):
        Drag = getattr(self, '_Shape_Arrow_Drag', None)
        if Drag is None:
            return False
        self._Shape_Arrow_Drag = None
        self._Interaction_Mode = None
        self._Manipulate_Start_Object_Id = None
        self._Interaction_Stop()
        if Cancel:
            self._Shape_Arrows_Restore(Drag)
        self._Mouse_Capture_End()
        if Notify:
            Accepted = self._Shape_Arrows_Notify('Object_Arrow_Cancel' if Cancel else 'Object_Arrow_End', Drag)
            if not Cancel and not Accepted:
                self._Shape_Arrows_Restore(Drag)
                self._Shape_Arrows_Notify('Object_Arrow_Cancel', Drag)
        if Render:
            self._Shape_Arrows_Sync()
            self._Render_Soon()
        return True
