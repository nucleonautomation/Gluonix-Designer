from copy import deepcopy
from types import SimpleNamespace
import math
from heapq import heappop, heappush
from .X_Platform import Toolkit as UI, Base as _Base
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Wheel_Amount, _Wheel_Rotation
from .X_Tooltip import _Tooltip_Default, _Tooltip_Widget

from .X_Routing import (Flowchart_Route, _Route_Distance, _Route_Distance_To_Segment, _Route_Ranges_Overlap, _Route_Point_In_Rect, _Route_Segment_Hits_Rect, _Route_Point_In_Obstacles, _Route_Segment_Is_Clear, _Route_Edge_Clean_Points, _Route_Edge_Route_Candidates, _Route_Edge_Point_Neighbors, _Route_Edge_Find_Path)

class Flowchart(_Tooltip_Widget, Base_Widget):

    _Config_Default = {
        **_Tooltip_Default,
        'Node_Label_Mode': 'Both',
        'Node_Tooltip': False,
        'Port_Tooltip': False,
        'Name': False,
        'Background': False,
        'Foreground': '#000000',
        'Border_Color': '#000000',
        'Border_Size': 0,
        'Border_Radius': 0,
        'Display': True,
        'Left': None,
        'Top': None,
        'Right': None,
        'Bottom': None,
        'Width': 900,
        'Height': 600,
        'Canvas_Width': 1800,
        'Canvas_Height': 1200,
        'Node_Width': 200,
        'Node_Height': 100,
        'Node_Color': '#4F8EF7',
        'Node_Fill': '#FFF7D6',
        'Node_Foreground': '#000000',
        'Node_Background': '#FFF7D6',
        'Node_Border_Color': '#4F8EF7',
        'Node_Title_Color': '#000000',
        'Node_Description_Color': '#000000',
        'Node_Icon_Color': '#000000',
        'Node_Border_Size': 2,
        'Node_Radius': 10,
        'Node_Title_Size': 10,
        'Node_Text_Size': 8,
        'Node_Title_Gap': 8,
        'Node_Title_Description_Gap': 8,
        'Node_Text_Line_Gap': 5,
        'Node_Icon_Size': 22,
        'Node_Icon_Gap': 9,
        'Node_Content_Padding': 14,
        'Node_Show_Type': False,
        'Node_Anchor': 'Center',
        'Node_Thickness': 2,
        'Node_Font_Family': 'Helvetica',
        'Edge_Color': '#111827',
        'Preview_Edge_Color': '#000000',
        'Edge_Thickness': 2,
        'Edge_Route_Padding': 10,
        'Edge_Corner_Radius': 18,
        'Edge_Simplify': True,
        'Edge_Simplify_Tolerance': 3,
        'Edge_Shortcut': True,
        'Edge_Small_Bend_Tolerance': 10,
        'Edge_Avoid_Nodes': True,
        'Edge_Node_Cross_Fallback': True,
        'Ghost_Fill': '#E0F2FE',
        'Ghost_Outline': '#38bdf8',
        'Selected_Color': '#38bdf8',
        'Selected_Thickness': 4,
        'Disabled_Color': '#9ca3af',
        'Locked_Color': '#ef4444',
        'Port_Radius': 5,
        'Port_Offset': 12,
        'Port_Label_Margin': 8,
        'Port_Label_Size': 8,
        'Port_Input_Fill': '#e0f2fe',
        'Port_Output_Fill': '#dcfce7',
        'Port_Both_Fill': '#f8fafc',
        'Port_Input_Stroke': '#1F618D',
        'Port_Output_Stroke': '#117A65',
        'Port_Both_Stroke': '#64748b',
        'Port_Counts': {'Top': 3, 'Bottom': 3, 'Left': 2, 'Right': 2},
        'Port_Connections': 0,
        'Smooth_Edges': False,
        'Grid': True,
        'Snap_To_Grid': True,
        'Grid_Size': 20,
        'Grid_Color': '#17202C',
        'Zoom': 1.0,
        'Zoom_Min': 0.1,
        'Zoom_Max': 4.0,
        'Zoom_Step': 1.1,
        'Padding': 0,
        'Margin': 0,
        'Mode': 'Flow',
        'Classes': '',
        'Style': '',
        'Z_Index': None,
        'Shadow_X': 0,
        'Shadow_Y': 0,
        'Shadow_Blur': 0,
        'Shadow_Spread': 0,
        'Shadow_Color': '#000000',
        'Scrollbar_Active': True,
        'Scrollbar_Auto': True,
        'Scrollregion_Auto': True,
        'Drag_Start_Distance': 3,
    }

    def __init__(self, Main, *args, **kwargs):
        super().__init__(Main, *args, **kwargs)
        self._Nodes = {}
        self._Edges = {}
        self._Node_Id_Next = 1
        self._Edge_Id_Next = 1
        self._Selected_Node_Id = None
        self._Selected_Edge_Id = None
        self._Selected_Node_Ids = set()
        self._Selected_Edge_Ids = set()
        self._Copy_Buffer = None
        self._Undo_Stack = []
        self._Redo_Stack = []
        self._Pan_X = 0.0
        self._Pan_Y = 0.0
        self._Drag_Mode = ''
        self._Drag_Node_Id = None
        self._Drag_Start = None
        self._Drag_Original = None
        self._Drag_Multi_Original = {}
        self._Drag_Original_X = 0.0
        self._Drag_Original_Y = 0.0
        self._Drag_Ghost_X = None
        self._Drag_Ghost_Y = None
        self._Drag_Started = False
        self._Selection_Box_Start = None
        self._Selection_Box_Current = None
        self._Selection_Box_Started = False
        self._Pan_Start = None
        self._Pan_Original = None
        self._Connect_Start = None
        self._Connect_Point = None
        self._Move_Edge_Id = None
        self._Move_Edge_Snapshot = None
        self._Move_Did_Change = False
        self._Edge_Point_Cache = {}
        self._Edge_Route_Revision = 0
        self._Edge_Obstacle_Context = None
        self._Font_Zoom_Offset = 0.0
        self._Refresh_Suspended = False
        self._History_Suspended = False
        self._On_Select = False
        self._On_Node_Add = False
        self._On_Node_Delete = False
        self._On_Node_Move = False
        self._On_Node_Change = False
        self._On_Edge_Add = False
        self._On_Edge_Delete = False
        self._On_Edge_Change = False
        self._On_Error = False
        self._On_Change = False
        self._On_Copy = False
        self._On_Cut = False
        self._On_Paste = False
        self._On_Undo = False
        self._On_Redo = False
        self._On_Import = False
        self._On_Export = False
        self._On_Click = False
        self._On_Double_Click = False
        self._On_Right_Click = False
        self._On_Node_Click = False
        self._On_Node_Double_Click = False
        self._On_Node_Right_Click = False
        self._On_Edge_Click = False
        self._On_Edge_Double_Click = False
        self._On_Edge_Right_Click = False
        self._On_Port_Click = False
        self._On_Port_Double_Click = False
        self._On_Port_Right_Click = False
        self._On_Background_Click = False
        self._On_Background_Double_Click = False
        self._On_Background_Right_Click = False

    def __str__(self):
        return 'Native_Flowchart[]'

    def __repr__(self):
        return 'Native_Flowchart[]'

    def _Ensure_Multi_Selection(self):
        try:
            if not hasattr(self, '_Selected_Node_Ids') or self._Selected_Node_Ids is None:
                self._Selected_Node_Ids = set()
            if not hasattr(self, '_Selected_Edge_Ids') or self._Selected_Edge_Ids is None:
                self._Selected_Edge_Ids = set()
            if not hasattr(self, '_Drag_Multi_Original') or self._Drag_Multi_Original is None:
                self._Drag_Multi_Original = {}
            return True
        except Exception:
            self._Selected_Node_Ids = set()
            self._Selected_Edge_Ids = set()
            self._Drag_Multi_Original = {}
            return False

    def _Selected_Node_Set(self):
        try:
            self._Ensure_Multi_Selection()
            Clean = set()
            for Each in list(self._Selected_Node_Ids):
                try:
                    Node_Id = int(Each)
                    if Node_Id in self._Nodes:
                        Clean.add(Node_Id)
                except Exception:
                    pass
            if self._Selected_Node_Id is not None:
                try:
                    Node_Id = int(self._Selected_Node_Id)
                    if Node_Id in self._Nodes:
                        Clean.add(Node_Id)
                except Exception:
                    pass
            self._Selected_Node_Ids = Clean
            if len(Clean) <= 0:
                self._Selected_Node_Id = None
            elif self._Selected_Node_Id not in Clean:
                self._Selected_Node_Id = sorted(Clean)[-1]
            return Clean
        except Exception:
            return set()

    def _Selected_Edge_Set(self):
        try:
            self._Ensure_Multi_Selection()
            Clean = set()
            for Each in list(self._Selected_Edge_Ids):
                try:
                    Edge_Id = int(Each)
                    if Edge_Id in self._Edges:
                        Clean.add(Edge_Id)
                except Exception:
                    pass
            if self._Selected_Edge_Id is not None:
                try:
                    Edge_Id = int(self._Selected_Edge_Id)
                    if Edge_Id in self._Edges:
                        Clean.add(Edge_Id)
                except Exception:
                    pass
            self._Selected_Edge_Ids = Clean
            if len(Clean) <= 0:
                self._Selected_Edge_Id = None
            elif self._Selected_Edge_Id not in Clean:
                self._Selected_Edge_Id = sorted(Clean)[-1]
            return Clean
        except Exception:
            return set()

    def _Selected_Data_Multi(self):
        try:
            Nodes = sorted(list(self._Selected_Node_Set()))
            Edges = sorted(list(self._Selected_Edge_Set()))
            Node_Data = {str(Node_Id): self.Get_Node(Node_Id) for Node_Id in Nodes if Node_Id in self._Nodes}
            Edge_Data = {str(Edge_Id): self.Get_Edge(Edge_Id) for Edge_Id in Edges if Edge_Id in self._Edges}
            return {'Kind': 'Multi', 'ID': None, 'Node_Ids': Nodes, 'Edge_Ids': Edges, 'Nodes': Node_Data, 'Edges': Edge_Data, 'Data': {'Nodes': Node_Data, 'Edges': Edge_Data}}
        except Exception:
            return {'Kind': 'Multi', 'ID': None, 'Node_Ids': [], 'Edge_Ids': [], 'Nodes': {}, 'Edges': {}, 'Data': {'Nodes': {}, 'Edges': {}}}

    def _Selection_Fire_Data(self):
        try:
            Nodes = self._Selected_Node_Set()
            Edges = self._Selected_Edge_Set()
            Count = len(Nodes) + len(Edges)
            if Count > 1 or (len(Nodes) > 0 and len(Edges) > 0):
                return self._Selected_Data_Multi()
            if len(Nodes) == 1:
                Node_Id = sorted(Nodes)[0]
                Node = self.Get_Node(Node_Id)
                return {'Kind': 'Node', 'ID': Node_Id, 'Node_Id': Node_Id, 'Data': Node, 'Node': Node}
            if len(Edges) == 1:
                Edge_Id = sorted(Edges)[0]
                Edge = self.Get_Edge(Edge_Id)
                return {'Kind': 'Edge', 'ID': Edge_Id, 'Edge_Id': Edge_Id, 'Data': Edge, 'Edge': Edge}
            return {'Kind': 'None', 'ID': None, 'Data': None}
        except Exception:
            return {'Kind': 'None', 'ID': None, 'Data': None}

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._On_Button_Down)
        Widget.Bind(UI.EVT_MOTION, self._On_Button_Move)
        Widget.Bind(UI.EVT_LEFT_UP, self._On_Button_Up)
        Widget.Bind(UI.EVT_LEFT_DCLICK, self._On_Double_Click_Event)
        Widget.Bind(UI.EVT_RIGHT_UP, self._On_Right_Click_Event)
        Widget.Bind(UI.EVT_MOUSE_CAPTURE_LOST, self._On_Mouse_Capture_Lost)
        Widget.Bind(UI.EVT_MOUSEWHEEL, self._On_Mouse_Wheel)
        Widget.Bind(UI.EVT_KEY_DOWN, self._On_Key)
        Widget.SetFocus()
        return Widget

    def _Make_Event(self, Name='change', **Data):
        Event = SimpleNamespace()
        Event.name = Name
        Event.type = Name
        Event.sender = self
        Event.widget = self
        Event.args = dict(Data)
        for Key, Value in Data.items():
            setattr(Event, Key, Value)
        Event.value = Data.get('Value', Data.get('Data', None))
        return Event

    def _Fire(self, Name, **Data):
        try:
            Key = ''.join(['_' + Each.lower() if Each.isupper() else Each for Each in str(Name)]).strip('_')
            while '__' in Key:
                Key = Key.replace('__', '_')
            Title = '_'.join([Part.capitalize() for Part in Key.split('_')])
            Function = getattr(self, '_On_' + str(Name), False)
            if not Function:
                Function = getattr(self, '_On_' + Title, False)
            Event = self._Make_Event(Name, **Data)
            if Function:
                try:
                    Function(Event)
                except TypeError:
                    Function()
            return True
        except Exception as E:
            if self._On_Error:
                self._On_Error(self._Make_Event('Error', Error=E))
            else:
                self._GUI.Error(f'{self._Type} -> _Fire -> {E}')

    def _Push_Undo(self):
        try:
            if bool(getattr(self, '_History_Suspended', False)):
                return False
            self._Undo_Stack.append(self.Export(False))
            self._Redo_Stack = []
            return True
        except Exception:
            return False

    def _Refresh_Widget(self):
        try:
            if bool(getattr(self, '_Refresh_Suspended', False)):
                return False
            if self._Widget is not None:
                self._Widget.Refresh()
                return True
            return False
        except Exception:
            return False

    def _S(self, Value):
        return float(Value) * float(self._Zoom)

    def _W(self, Value):
        return (float(Value) - self._Pan_X) / float(self._Zoom)

    def _Screen(self, X, Y):
        return int(float(X) * float(self._Zoom) + self._Pan_X), int(float(Y) * float(self._Zoom) + self._Pan_Y)

    def _World(self, X, Y):
        return (float(X) - self._Pan_X) / float(self._Zoom), (float(Y) - self._Pan_Y) / float(self._Zoom)

    def _Snap(self, Value):
        try:
            if bool(getattr(self, '_Snap_To_Grid', True)):
                Size = max(1, float(self._Grid_Size))
                return round(float(Value) / Size) * Size
            return float(Value)
        except Exception:
            return float(Value)

    def _Normalize_Anchor(self, Anchor=None):
        try:
            if Anchor in [None, False, '']:
                Anchor = self._Node_Anchor
            Text = str(Anchor).strip().replace('-', '_').replace(' ', '_').lower()
            Map = {'center': 'Center', 'middle': 'Center', 'c': 'Center', 'nw': 'NW', 'north_west': 'NW', 'top_left': 'NW', 'left_top': 'NW', 'n': 'N', 'north': 'N', 'top': 'N', 'ne': 'NE', 'north_east': 'NE', 'top_right': 'NE', 'right_top': 'NE', 'w': 'W', 'west': 'W', 'left': 'W', 'e': 'E', 'east': 'E', 'right': 'E', 'sw': 'SW', 'south_west': 'SW', 'bottom_left': 'SW', 'left_bottom': 'SW', 's': 'S', 'south': 'S', 'bottom': 'S', 'se': 'SE', 'south_east': 'SE', 'bottom_right': 'SE', 'right_bottom': 'SE'}
            return Map.get(Text, 'Center')
        except Exception:
            return 'Center'

    def _Anchor_Ratio(self, Anchor=None):
        try:
            Anchor = self._Normalize_Anchor(Anchor)
            Map = {'NW': [0.0, 0.0], 'N': [0.5, 0.0], 'NE': [1.0, 0.0], 'W': [0.0, 0.5], 'Center': [0.5, 0.5], 'E': [1.0, 0.5], 'SW': [0.0, 1.0], 'S': [0.5, 1.0], 'SE': [1.0, 1.0]}
            return Map.get(Anchor, [0.5, 0.5])
        except Exception:
            return [0.5, 0.5]

    def _Node_Rect(self, Node):
        X = float(Node.get('X', 0))
        Y = float(Node.get('Y', 0))
        W = float(Node.get('Width', self._Node_Width))
        H = self._Node_Display_Height(Node)
        Anchor_X, Anchor_Y = self._Anchor_Ratio(Node.get('Anchor', self._Node_Anchor))
        X -= W * Anchor_X
        Y -= H * Anchor_Y
        return X, Y, W, H

    def _Node_Description_Only(self, Node):
        return self._Node_Label_Mode == 'Description' and bool(str(Node.get('Description', '')).strip())

    def _Node_Display_Height(self, Node):
        # Compact geometry is a view preference; stored node dimensions remain intact.
        Height = float(Node.get('Height', self._Node_Height))
        if self._Node_Label_Mode != 'Description':
            return Height
        Description = self._Node_Description_Only(Node)
        Size = self._Font_Zoomed_Size(Node.get('Text_Size', self._Node_Text_Size) if Description else Node.get('Title_Size', self._Node_Title_Size))
        Weight = 'normal' if Description else 'bold'
        Padding = float(Node.get('Content_Padding', self._Node_Content_Padding))
        Key = (Size, self._Node_Font_Family, self._GUI.Font_Size_Value(Size), self._GUI.Font_Weight_Value(Weight), self._GUI.Font_Family_Value())
        if getattr(self, '_Compact_Font_Key', None) != Key:
            Context = UI.ScreenDC()
            Context.SetFont(_Font(Size, Weight, self._Node_Font_Family))
            self._Compact_Font_Height = Context.GetTextExtent('Ag')[1]
            self._Compact_Font_Key = Key
        Counts = self._Node_Port_Counts(Node)
        Count = max(Counts.get('Left', 0), Counts.get('Right', 0))
        Gap = float(self._Port_Radius) * 2.0 + 2.0
        return max(Height / 2.0, float(self._Compact_Font_Height) + Padding * 2.0, (Count + 1) * Gap if Count else 0)

    def _Node_Tooltip_Cancel(self):
        if not getattr(self, '_Node_Tooltip', False) and not getattr(self, '_Port_Tooltip', False):
            return
        self._Tooltip_Node_Id = None
        self._Tooltip_Port = None
        self._Tooltip = False
        self._Tooltip_Apply()

    def _Node_Tooltip_Update(self, Event):
        # Ports and node bodies share the delayed tooltip and its lifecycle.
        if not self._Node_Tooltip and not self._Port_Tooltip:
            return
        if self._Drag_Mode or Event.LeftIsDown() or Event.RightIsDown() or Event.MiddleIsDown():
            self._Node_Tooltip_Cancel()
            return
        Port = self._Port_Hit(Event.GetX(), Event.GetY()) if self._Port_Tooltip else None
        Node_Id = Port[0] if Port else self._Node_Hit(Event.GetX(), Event.GetY()) if self._Node_Tooltip else None
        if Node_Id == getattr(self, '_Tooltip_Node_Id', None) and Port == getattr(self, '_Tooltip_Port', None) and self._Tooltip:
            return
        self._Node_Tooltip_Cancel()
        if Node_Id is None:
            return
        Node = self.Get_Node(Node_Id)
        if Port:
            Side, Index = Port[1], Port[2]
            Text = self._Port_Tooltip(Node, Side, Index) if callable(self._Port_Tooltip) else Side + ' ' + str(Index + 1) + ': ' + (self._Port_Name(Node, Side, Index).strip() or self._Port_Role(Side, Node, Index))
        else:
            Text = self._Node_Tooltip(Node) if callable(self._Node_Tooltip) else '\n'.join(str(Node.get(Key, '')) for Key in ('Title', 'Description') if Node.get(Key))
        if not isinstance(Text, str) or not Text.strip():
            return
        self._Tooltip_Node_Id = Node_Id
        self._Tooltip_Port = Port
        self._Tooltip = Text
        self._Tooltip_Apply()
        Manager = getattr(self._GUI, '_Tooltip_Manager', None)
        if Manager is not None:
            Manager._Cancel()
            Manager._Schedule(self)

    def _Node_Port_Counts(self, Node):
        return self._Normalize_Port_Counts(Node.get('Port_Counts', Node.get('PortCounts', self._Node_Port_Counts_Default())) if isinstance(Node, dict) else None)

    def _Node_Port_Counts_Default(self):
        try:
            Value = deepcopy(self._Port_Counts)
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                if Side not in Value:
                    Value[Side] = 0
            return Value
        except Exception:
            return {'Top': 3, 'Bottom': 3, 'Left': 2, 'Right': 2}

    def _Normalize_Port_Counts(self, Value=None):
        try:
            Default = self._Node_Port_Counts_Default()
            Input = dict(Value or {})
            Result = {}
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                Result[Side] = max(0, int(Input.get(Side, Default.get(Side, 0))))
            return Result
        except Exception:
            return self._Node_Port_Counts_Default()

    def _Normalize_Port_Connections(self, Value=None):
        try:
            if Value is None:
                Value = getattr(self, '_Port_Connections', 0)
            Result = {}
            def Set_Value(Key, Item):
                if Item is None or Item == '':
                    return
                Result[str(Key)] = max(0, int(Item))
            if isinstance(Value, dict):
                for Key, Item in Value.items():
                    Text_Key = str(Key)
                    if isinstance(Item, dict):
                        for Sub_Key, Sub_Value in Item.items():
                            Set_Value(f'{Text_Key}:{int(Sub_Key)}', Sub_Value)
                        continue
                    if isinstance(Item, (list, tuple)):
                        for Index, Sub_Value in enumerate(Item):
                            Set_Value(f'{Text_Key}:{int(Index)}', Sub_Value)
                        continue
                    Set_Value(Text_Key, Item)
                if 'Default' not in Result and 'All' not in Result:
                    Result['Default'] = 0
                return Result
            Result['Default'] = max(0, int(Value))
            return Result
        except Exception:
            return {'Default': 0}

    def _Normalize_Port_Roles(self, Value=None):
        try:
            Result = {}
            if not isinstance(Value, dict):
                return Result
            def Role_Value(Item):
                Text = str(Item).strip().lower()
                if Text in ['input', 'in', 'target', 'to']:
                    return 'Input'
                if Text in ['output', 'out', 'source', 'from']:
                    return 'Output'
                if Text in ['both', 'any', 'bidirectional', 'bi', 'inout', 'inputoutput', 'connection', 'connect']:
                    return 'Both'
                return None
            for Key, Item in Value.items():
                Text_Key = str(Key)
                if isinstance(Item, dict):
                    for Sub_Key, Sub_Value in Item.items():
                        Role = Role_Value(Sub_Value)
                        if Role is not None:
                            Result[f'{Text_Key}:{int(Sub_Key)}'] = Role
                    continue
                if isinstance(Item, (list, tuple)):
                    for Index, Sub_Value in enumerate(Item):
                        Role = Role_Value(Sub_Value)
                        if Role is not None:
                            Result[f'{Text_Key}:{int(Index)}'] = Role
                    continue
                Role = Role_Value(Item)
                if Role is not None:
                    Result[Text_Key] = Role
            return Result
        except Exception:
            return {}

    def _Port_Role(self, Side, Node=None, Index=0):
        try:
            Side = str(Side)
            Index = int(Index)
            Roles = self._Normalize_Port_Roles(Node.get('Port_Roles', Node.get('PortRoles', {}))) if isinstance(Node, dict) else {}
            Key = f'{Side}:{Index}'
            if Key in Roles:
                return Roles[Key]
            if Side in Roles:
                return Roles[Side]
            return 'Both'
        except Exception:
            return 'Both'

    def _Normalize_Ports(self, Ports=None):
        try:
            Default = {'Top': True, 'Bottom': True, 'Left': True, 'Right': True}
            Input = dict(Ports or {})
            Result = {}
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                Result[Side] = bool(Input.get(Side, Default.get(Side, True)))
            return Result
        except Exception:
            return {'Top': True, 'Bottom': True, 'Left': True, 'Right': True}

    def _Normalize_Port_Colors(self, Value):
        try:
            Result = {}
            if not isinstance(Value, dict):
                return Result
            for Key, Item in Value.items():
                Text_Key = str(Key)
                if Item in [None, False, '']:
                    continue
                if ':' in Text_Key:
                    Result[Text_Key] = str(Item)
                    continue
                if isinstance(Item, dict):
                    for Sub_Key, Sub_Value in Item.items():
                        if Sub_Value not in [None, False, '']:
                            Result[f'{Text_Key}:{int(Sub_Key)}'] = str(Sub_Value)
                    continue
                if isinstance(Item, (list, tuple)):
                    for Index, Sub_Value in enumerate(Item):
                        if Sub_Value not in [None, False, '']:
                            Result[f'{Text_Key}:{int(Index)}'] = str(Sub_Value)
                    continue
                Result[Text_Key] = str(Item)
            return Result
        except Exception:
            return {}

    def _Normalize_Node_Locks(self, Locks=None, Locked=None):
        try:
            Result = {'Move': False, 'Copy': False, 'Delete': False}
            def Bool_Value(Value):
                if isinstance(Value, str):
                    Text = Value.strip().lower()
                    if Text in ['false', '0', 'none', 'no', 'off', 'unlock', 'unlocked']:
                        return False
                    if Text in ['true', '1', 'yes', 'on', 'lock', 'locked']:
                        return True
                return bool(Value)
            def Apply_Name(Name, Value=True):
                Text = str(Name).strip().replace('_', '').replace('-', '').replace(' ', '').lower()
                if Text in ['all', 'true', 'lock', 'locked', 'locks']:
                    State = Bool_Value(Value)
                    for Key in Result:
                        Result[Key] = State
                    return
                if Text in ['move', 'movelocked', 'lockmove', 'lockmovement', 'movement', 'drag', 'draglocked', 'nomove', 'nodrag']:
                    Result['Move'] = Bool_Value(Value)
                    return
                if Text in ['copy', 'copylocked', 'lockcopy', 'duplicate', 'duplicatelocked', 'nocopy', 'noduplicate']:
                    Result['Copy'] = Bool_Value(Value)
                    return
                if Text in ['delete', 'deletelocked', 'lockdelete', 'remove', 'removelocked', 'nodelete', 'noremove']:
                    Result['Delete'] = Bool_Value(Value)
                    return
            if isinstance(Locks, bool):
                Apply_Name('All', Locks)
            elif isinstance(Locks, dict):
                for Key, Value in Locks.items():
                    Apply_Name(Key, Value)
            elif isinstance(Locks, (list, tuple, set)):
                for Item in Locks:
                    Apply_Name(Item, True)
            elif Locks not in [None, False, '']:
                for Item in str(Locks).replace('|', ',').split(','):
                    Apply_Name(Item, True)
            if Locked is not None and Bool_Value(Locked):
                Apply_Name('All', True)
            return Result
        except Exception:
            return {'Move': False, 'Copy': False, 'Delete': False}

    def _Node_Lock_Value(self, Node, Name):
        try:
            if not isinstance(Node, dict):
                return False
            Locks = self._Normalize_Node_Locks(Node.get('Locks', None), Node.get('Locked', None))
            return bool(Locks.get(str(Name), False))
        except Exception:
            return False

    def _Port_Is_Input(self, Side, Node=None, Index=0):
        return self._Port_Role(Side, Node, Index) in ['Input', 'Both']

    def _Port_Is_Output(self, Side, Node=None, Index=0):
        return self._Port_Role(Side, Node, Index) in ['Output', 'Both']

    def _Port_Is_Both(self, Side, Node=None, Index=0):
        return self._Port_Role(Side, Node, Index) == 'Both'

    def _Port_Color(self, Node, Side, Index, Output=False):
        try:
            Side = str(Side)
            Index = int(Index)
            Colors = self._Normalize_Port_Colors(Node.get('Port_Colors', Node.get('PortColors', {}))) if isinstance(Node, dict) else {}
            Key = f'{Side}:{Index}'
            if Key in Colors:
                return Colors[Key]
            if Side in Colors:
                return Colors[Side]
            Role = self._Port_Role(Side, Node, Index)
            if Role == 'Both':
                if 'Both' in Colors:
                    return Colors['Both']
                return getattr(self, '_Port_Both_Fill', self._Port_Output_Fill)
            Role = 'Output' if Output else 'Input'
            if Role in Colors:
                return Colors[Role]
            return self._Port_Output_Fill if Output else self._Port_Input_Fill
        except Exception:
            return self._Port_Output_Fill if Output else self._Port_Input_Fill

    def _Port_Name(self, Node, Side, Index):
        try:
            Names = Node.get('Port_Names', Node.get('PortNames', {}))
            Key = f'{Side}:{int(Index)}'
            if isinstance(Names, dict):
                if Key in Names:
                    return str(Names[Key])
                if Side in Names and isinstance(Names[Side], (list, tuple)) and int(Index) < len(Names[Side]):
                    return str(Names[Side][int(Index)])
                if Side in Names and not isinstance(Names[Side], (list, tuple, dict)):
                    return str(Names[Side])
            return ''
        except Exception:
            return ''

    def _Output_Port_Color(self, Node_Id, Side, Index):
        try:
            Node = self._Nodes.get(int(Node_Id), None)
            if Node is None:
                return self._Edge_Color
            Color = self._Port_Color(Node, Side, Index, Output=True)
            if Color in [None, False, '']:
                return self._Edge_Color
            return Color
        except Exception:
            return self._Edge_Color

    def _Port_Connection_Limit(self, Node, Side, Index):
        try:
            Side = str(Side)
            Index = int(Index)
            Connections = self._Normalize_Port_Connections(Node.get('Port_Connections', Node.get('PortConnections', getattr(self, '_Port_Connections', 0)))) if isinstance(Node, dict) else {'Default': 0}
            Key = f'{Side}:{Index}'
            if Key in Connections:
                return int(Connections[Key])
            if Side in Connections:
                return int(Connections[Side])
            Role = self._Port_Role(Side, Node, Index)
            if Role == 'Both' and 'Both' in Connections:
                return int(Connections['Both'])
            if Role == 'Both':
                Role = 'Output'
            if Role in Connections:
                return int(Connections[Role])
            if 'All' in Connections:
                return int(Connections['All'])
            return int(Connections.get('Default', 0))
        except Exception:
            return 0

    def _Port_Attached_Edge_Count(self, Node_Id, Side, Index, Ignore_Edge_Id=None):
        try:
            Count = 0
            Node_Id = int(Node_Id)
            Side = str(Side)
            Index = int(Index)
            Ignore_Edge_Id = int(Ignore_Edge_Id) if Ignore_Edge_Id is not None else None
            Node_Data = self._Nodes.get(Node_Id, {})
            for Edge_Id, Edge in self._Edges.items():
                if Ignore_Edge_Id is not None and int(Edge_Id) == Ignore_Edge_Id:
                    continue
                if self._Port_Is_Both(Side, Node_Data, Index):
                    if int(Edge.get('From_Node', -1)) == Node_Id and str(Edge.get('From_Side', '')) == Side and int(Edge.get('From_Index', -1)) == Index:
                        Count += 1
                    if int(Edge.get('To_Node', -1)) == Node_Id and str(Edge.get('To_Side', '')) == Side and int(Edge.get('To_Index', -1)) == Index:
                        Count += 1
                elif self._Port_Is_Output(Side, Node_Data, Index):
                    if int(Edge.get('From_Node', -1)) == Node_Id and str(Edge.get('From_Side', '')) == Side and int(Edge.get('From_Index', -1)) == Index:
                        Count += 1
                else:
                    if int(Edge.get('To_Node', -1)) == Node_Id and str(Edge.get('To_Side', '')) == Side and int(Edge.get('To_Index', -1)) == Index:
                        Count += 1
            return Count
        except Exception:
            return 0

    def _Connection_Info(self, From_Node, From_Side, From_Index, To_Node, To_Side, To_Index, Ignore_Edge_Id=None):
        Info = {'Valid': False, 'Code': 'invalid_connection', 'Message': 'Invalid connection', 'From_Node': From_Node, 'From_Side': From_Side, 'From_Index': From_Index, 'To_Node': To_Node, 'To_Side': To_Side, 'To_Index': To_Index, 'Ignore_Edge_Id': Ignore_Edge_Id}
        try:
            From_Node = int(From_Node)
            To_Node = int(To_Node)
            From_Side = str(From_Side)
            To_Side = str(To_Side)
            From_Index = int(From_Index)
            To_Index = int(To_Index)
            Info.update({'From_Node': From_Node, 'From_Side': From_Side, 'From_Index': From_Index, 'To_Node': To_Node, 'To_Side': To_Side, 'To_Index': To_Index})
            if From_Node not in self._Nodes or To_Node not in self._Nodes:
                Info.update({'Code': 'node_missing', 'Message': 'Connection failed because one of the nodes does not exist'})
                return Info
            From_Node_Data = self._Nodes.get(From_Node, {})
            To_Node_Data = self._Nodes.get(To_Node, {})
            if not self._Port_Is_Output(From_Side, From_Node_Data, From_Index):
                Info.update({'Code': 'from_port_not_output', 'Message': 'Connection must start from a valid connection point'})
                return Info
            if not self._Port_Is_Input(To_Side, To_Node_Data, To_Index):
                Info.update({'Code': 'to_port_not_input', 'Message': 'Connection must end on a valid connection point'})
                return Info
            if self._Port_Point(From_Node, From_Side, From_Index) is None:
                Info.update({'Code': 'from_port_missing', 'Message': 'Connection failed because the output port does not exist'})
                return Info
            if self._Port_Point(To_Node, To_Side, To_Index) is None:
                Info.update({'Code': 'to_port_missing', 'Message': 'Connection failed because the input port does not exist'})
                return Info
            Ignore_Value = int(Ignore_Edge_Id) if Ignore_Edge_Id is not None else None
            for Edge_Id, Edge in self._Edges.items():
                if Ignore_Value is not None and int(Edge_Id) == Ignore_Value:
                    continue
                if int(Edge.get('From_Node', Edge.get('FromID', -1))) == From_Node and str(Edge.get('From_Side', Edge.get('FromSide', ''))) == From_Side and int(Edge.get('From_Index', Edge.get('FromIndex', -1))) == From_Index and int(Edge.get('To_Node', Edge.get('ToID', -1))) == To_Node and str(Edge.get('To_Side', Edge.get('ToSide', ''))) == To_Side and int(Edge.get('To_Index', Edge.get('ToIndex', -1))) == To_Index:
                    Info.update({'Code': 'duplicate_connection', 'Message': 'Connection failed because this exact connection already exists', 'Edge_Id': int(Edge_Id)})
                    return Info
            From_Limit = self._Port_Connection_Limit(From_Node_Data, From_Side, From_Index)
            To_Limit = self._Port_Connection_Limit(To_Node_Data, To_Side, To_Index)
            From_Count = self._Port_Attached_Edge_Count(From_Node, From_Side, From_Index, Ignore_Edge_Id)
            To_Count = self._Port_Attached_Edge_Count(To_Node, To_Side, To_Index, Ignore_Edge_Id)
            Info.update({'From_Limit': From_Limit, 'To_Limit': To_Limit, 'From_Count': From_Count, 'To_Count': To_Count})
            if From_Limit > 0 and From_Count >= From_Limit:
                Info.update({'Code': 'from_port_connection_limit', 'Message': 'Connection failed because the output port connection limit has been reached', 'Node_Id': From_Node, 'Side': From_Side, 'Index': From_Index, 'Limit': From_Limit, 'Count': From_Count})
                return Info
            if To_Limit > 0 and To_Count >= To_Limit:
                Info.update({'Code': 'to_port_connection_limit', 'Message': 'Connection failed because the input port connection limit has been reached', 'Node_Id': To_Node, 'Side': To_Side, 'Index': To_Index, 'Limit': To_Limit, 'Count': To_Count})
                return Info
            Info.update({'Valid': True, 'Code': 'valid', 'Message': 'Connection is valid'})
            return Info
        except Exception as E:
            Info.update({'Code': 'connection_error', 'Message': str(E)})
            return Info

    def _Fire_Connection_Error(self, Info):
        try:
            Data = deepcopy(Info)
            self._Fire('error', Error=Data.get('Code'), Code=Data.get('Code'), Message=Data.get('Message'), Info=Data, Data=Data)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Fire_Connection_Error -> {E}')
            return False

    def _Connection_Is_Valid(self, From_Node, From_Side, From_Index, To_Node, To_Side, To_Index, Ignore_Edge_Id=None, Fire=False):
        try:
            Info = self._Connection_Info(From_Node, From_Side, From_Index, To_Node, To_Side, To_Index, Ignore_Edge_Id=Ignore_Edge_Id)
            if bool(Info.get('Valid', False)):
                return True
            if Fire:
                self._Fire_Connection_Error(Info)
            return False
        except Exception:
            return False

    def _Edge_Node_Id(self, Edge, Key, Legacy_Key):
        try:
            return int(Edge.get(Key, Edge.get(Legacy_Key, -1)))
        except Exception:
            return -1

    def _Edge_Index(self, Edge, Key, Legacy_Key):
        try:
            return int(Edge.get(Key, Edge.get(Legacy_Key, 0)))
        except Exception:
            return 0

    def _Edge_Side(self, Edge, Key, Legacy_Key, Default=''):
        try:
            return str(Edge.get(Key, Edge.get(Legacy_Key, Default)))
        except Exception:
            return str(Default)

    def _Edge_Sort_Key(self, Edge):
        try:
            Side_Order = {'Top': 0, 'Left': 1, 'Bottom': 2, 'Right': 3}
            From_Side = self._Edge_Side(Edge, 'From_Side', 'FromSide', '')
            To_Side = self._Edge_Side(Edge, 'To_Side', 'ToSide', '')
            return (self._Edge_Node_Id(Edge, 'From_Node', 'FromID'), self._Edge_Node_Id(Edge, 'To_Node', 'ToID'), Side_Order.get(From_Side, 9), self._Edge_Index(Edge, 'From_Index', 'FromIndex'), Side_Order.get(To_Side, 9), self._Edge_Index(Edge, 'To_Index', 'ToIndex'), int(Edge.get('ID', 0)))
        except Exception:
            return (0, 0, 0, 0, 0, 0, 0)

    def _Node_Position_Sort_Key(self, Node_Id):
        try:
            Node = self._Nodes.get(int(Node_Id), {})
            return (float(Node.get('Y', 0)), float(Node.get('X', 0)), int(Node_Id))
        except Exception:
            return (0.0, 0.0, 0)

    def _Port_By_Role(self, Node_Id, Role='Input', Preferred=None):
        try:
            Node_Id = int(Node_Id)
            Node = self._Nodes.get(Node_Id, None)
            if Node is None:
                return None
            Preferred = Preferred if isinstance(Preferred, (list, tuple)) else ['Top', 'Left', 'Bottom', 'Right']
            Counts = self._Node_Port_Counts(Node)
            for Side in Preferred:
                Count = int(Counts.get(Side, 0))
                for Index in range(Count):
                    if str(Role) == 'Output' and self._Port_Is_Output(Side, Node, Index) and self._Port_Point(Node_Id, Side, Index) is not None:
                        return [Side, Index]
                    if str(Role) != 'Output' and self._Port_Is_Input(Side, Node, Index) and self._Port_Point(Node_Id, Side, Index) is not None:
                        return [Side, Index]
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                Count = int(Counts.get(Side, 0))
                for Index in range(Count):
                    if str(Role) == 'Output' and self._Port_Is_Output(Side, Node, Index) and self._Port_Point(Node_Id, Side, Index) is not None:
                        return [Side, Index]
                    if str(Role) != 'Output' and self._Port_Is_Input(Side, Node, Index) and self._Port_Point(Node_Id, Side, Index) is not None:
                        return [Side, Index]
            return None
        except Exception:
            return None

    def _Edge_Connection_Record(self, From_Node, From_Side, From_Index, To_Node, To_Side, To_Index):
        try:
            return {'From_Node': int(From_Node), 'From_Side': str(From_Side), 'From_Index': int(From_Index), 'To_Node': int(To_Node), 'To_Side': str(To_Side), 'To_Index': int(To_Index)}
        except Exception:
            return None

    def _Edge_Already_Exists(self, From_Node, From_Side, From_Index, To_Node, To_Side, To_Index):
        try:
            Record = self._Edge_Connection_Record(From_Node, From_Side, From_Index, To_Node, To_Side, To_Index)
            if not isinstance(Record, dict):
                return False
            for Edge in self._Edges.values():
                if self._Edge_Node_Id(Edge, 'From_Node', 'FromID') == Record['From_Node'] and self._Edge_Side(Edge, 'From_Side', 'FromSide', '') == Record['From_Side'] and self._Edge_Index(Edge, 'From_Index', 'FromIndex') == Record['From_Index'] and self._Edge_Node_Id(Edge, 'To_Node', 'ToID') == Record['To_Node'] and self._Edge_Side(Edge, 'To_Side', 'ToSide', '') == Record['To_Side'] and self._Edge_Index(Edge, 'To_Index', 'ToIndex') == Record['To_Index']:
                    return True
            return False
        except Exception:
            return False

    def _Add_Edge_Record(self, Record):
        try:
            if not isinstance(Record, dict):
                return None
            if int(Record.get('From_Node', -1)) == int(Record.get('To_Node', -1)):
                return None
            if self._Edge_Already_Exists(Record.get('From_Node'), Record.get('From_Side'), Record.get('From_Index'), Record.get('To_Node'), Record.get('To_Side'), Record.get('To_Index')):
                return None
            return self.Add_Edge(From_Node=Record.get('From_Node'), From_Side=Record.get('From_Side'), From_Index=Record.get('From_Index'), To_Node=Record.get('To_Node'), To_Side=Record.get('To_Side'), To_Index=Record.get('To_Index'), Push=False, Fire=False)
        except Exception:
            return None

    def _Pair_Flow_Edges(self, Incoming, Outgoing):
        try:
            Incoming = list(Incoming or [])
            Outgoing = list(Outgoing or [])
            Pairs = []
            if len(Incoming) <= 0 or len(Outgoing) <= 0:
                return Pairs
            if len(Incoming) == 1:
                for Edge in Outgoing:
                    Pairs.append([Incoming[0], Edge])
            elif len(Outgoing) == 1:
                for Edge in Incoming:
                    Pairs.append([Edge, Outgoing[0]])
            else:
                for Index in range(min(len(Incoming), len(Outgoing))):
                    Pairs.append([Incoming[Index], Outgoing[Index]])
            return Pairs
        except Exception:
            return []

    def _Delete_Join_Records(self, Nodes, Edge_Set):
        try:
            Node_Set = set([int(Node_Id) for Node_Id in list(Nodes or []) if int(Node_Id) in self._Nodes])
            Edge_Set = set([int(Edge_Id) for Edge_Id in list(Edge_Set or [])])
            Incoming = []
            Outgoing = []
            for Edge_Id, Edge in self._Edges.items():
                From_Node = self._Edge_Node_Id(Edge, 'From_Node', 'FromID')
                To_Node = self._Edge_Node_Id(Edge, 'To_Node', 'ToID')
                if From_Node in Node_Set and To_Node in Node_Set:
                    continue
                if int(Edge_Id) not in Edge_Set:
                    continue
                if To_Node in Node_Set and From_Node not in Node_Set:
                    Incoming.append(deepcopy(Edge))
                elif From_Node in Node_Set and To_Node not in Node_Set:
                    Outgoing.append(deepcopy(Edge))
            Incoming = sorted(Incoming, key=self._Edge_Sort_Key)
            Outgoing = sorted(Outgoing, key=self._Edge_Sort_Key)
            Records = []
            Seen = set()
            for Input_Edge, Output_Edge in self._Pair_Flow_Edges(Incoming, Outgoing):
                Record = self._Edge_Connection_Record(self._Edge_Node_Id(Input_Edge, 'From_Node', 'FromID'), self._Edge_Side(Input_Edge, 'From_Side', 'FromSide', 'Right'), self._Edge_Index(Input_Edge, 'From_Index', 'FromIndex'), self._Edge_Node_Id(Output_Edge, 'To_Node', 'ToID'), self._Edge_Side(Output_Edge, 'To_Side', 'ToSide', 'Left'), self._Edge_Index(Output_Edge, 'To_Index', 'ToIndex'))
                if not isinstance(Record, dict):
                    continue
                Key = (Record['From_Node'], Record['From_Side'], Record['From_Index'], Record['To_Node'], Record['To_Side'], Record['To_Index'])
                if Record['From_Node'] == Record['To_Node'] or Key in Seen:
                    continue
                Seen.add(Key)
                Records.append(Record)
            return Records
        except Exception:
            return []

    def _Apply_Join_Records(self, Records):
        try:
            New_Edges = []
            for Record in list(Records or []):
                Edge_Id = self._Add_Edge_Record(Record)
                if Edge_Id is not None:
                    New_Edges.append(int(Edge_Id))
            return New_Edges
        except Exception:
            return []

    def _Paste_Target_Node_Id(self):
        try:
            Nodes = self._Selected_Node_Set()
            Edges = self._Selected_Edge_Set()
            if len(Nodes) == 1 and len(Edges) <= 0:
                Node_Id = sorted(Nodes)[0]
                if Node_Id in self._Nodes:
                    return int(Node_Id)
            return None
        except Exception:
            return None

    def _Node_Bounds(self, Node_Ids):
        try:
            Rects = []
            for Node_Id in list(Node_Ids or []):
                if int(Node_Id) in self._Nodes:
                    Rects.append(self._Node_Rect_Data(self._Nodes[int(Node_Id)]))
            if len(Rects) <= 0:
                return None
            return [min([Rect[0] for Rect in Rects]), min([Rect[1] for Rect in Rects]), max([Rect[2] for Rect in Rects]), max([Rect[3] for Rect in Rects])]
        except Exception:
            return None

    def _Rect_Overlaps(self, A, B, Gap=0):
        try:
            Gap = float(Gap)
            return not (float(A[2]) < float(B[0]) - Gap or float(A[0]) > float(B[2]) + Gap or float(A[3]) < float(B[1]) - Gap or float(A[1]) > float(B[3]) + Gap)
        except Exception:
            return False

    def _Paste_Free_Clearance(self, New_Nodes, Existing_Nodes):
        try:
            New_Set = set([int(Node_Id) for Node_Id in list(New_Nodes or []) if int(Node_Id) in self._Nodes])
            Existing_Set = set([int(Node_Id) for Node_Id in list(Existing_Nodes or []) if int(Node_Id) in self._Nodes and int(Node_Id) not in New_Set])
            if len(New_Set) <= 0 or len(Existing_Set) <= 0:
                return False
            Gap = max(18.0, float(getattr(self, '_Edge_Route_Padding', 10)) + float(getattr(self, '_Port_Offset', 12)) + float(getattr(self, '_Port_Radius', 5)))
            for Attempt in range(24):
                Bounds = self._Node_Bounds(New_Set)
                if Bounds is None:
                    return False
                Hit = False
                for Node_Id in Existing_Set:
                    Rect = self._Node_Rect_Data(self._Nodes.get(int(Node_Id), {}))
                    if self._Rect_Overlaps(Bounds, Rect, Gap):
                        Hit = True
                        break
                if not Hit:
                    self._Clear_Edge_Route_Cache()
                    return True
                Width = max(1.0, float(Bounds[2]) - float(Bounds[0]))
                Height = max(1.0, float(Bounds[3]) - float(Bounds[1]))
                self._Move_Nodes_By(New_Set, max(70.0, Width + Gap), max(24.0, min(Height + Gap, 90.0)))
            self._Clear_Edge_Route_Cache()
            return False
        except Exception:
            return False

    def _Move_Nodes_By(self, Node_Ids, Offset_X=0, Offset_Y=0):
        try:
            Changed = []
            for Node_Id in list(Node_Ids or []):
                Node_Id = int(Node_Id)
                if Node_Id not in self._Nodes:
                    continue
                self._Nodes[Node_Id]['X'] = self._Snap(float(self._Nodes[Node_Id].get('X', 0)) + float(Offset_X))
                self._Nodes[Node_Id]['Y'] = self._Snap(float(self._Nodes[Node_Id].get('Y', 0)) + float(Offset_Y))
                Changed.append(Node_Id)
            if len(Changed) > 0:
                self._Invalidate_Node_Edge_Routes(Changed)
            return Changed
        except Exception:
            return []

    def _Shift_Nodes_Below(self, Target_Node_Id, Exclude_Node_Ids=None, Offset_Y=0):
        try:
            Exclude = set([int(Node_Id) for Node_Id in list(Exclude_Node_Ids or [])])
            Exclude.add(int(Target_Node_Id))
            Target_Y = float(self._Nodes.get(int(Target_Node_Id), {}).get('Y', 0))
            Move = []
            for Node_Id, Node in self._Nodes.items():
                if int(Node_Id) in Exclude:
                    continue
                if float(Node.get('Y', 0)) > Target_Y:
                    Move.append(int(Node_Id))
            return self._Move_Nodes_By(Move, 0, Offset_Y)
        except Exception:
            return []

    def _Pasted_Root_Leaf_Nodes(self, Node_Ids, Edge_Ids):
        try:
            Node_Set = set([int(Node_Id) for Node_Id in list(Node_Ids or []) if int(Node_Id) in self._Nodes])
            Incoming = {Node_Id: 0 for Node_Id in Node_Set}
            Outgoing = {Node_Id: 0 for Node_Id in Node_Set}
            for Edge_Id in list(Edge_Ids or []):
                Edge = self._Edges.get(int(Edge_Id), None)
                if not isinstance(Edge, dict):
                    continue
                From_Node = self._Edge_Node_Id(Edge, 'From_Node', 'FromID')
                To_Node = self._Edge_Node_Id(Edge, 'To_Node', 'ToID')
                if From_Node in Node_Set and To_Node in Node_Set:
                    Outgoing[From_Node] = Outgoing.get(From_Node, 0) + 1
                    Incoming[To_Node] = Incoming.get(To_Node, 0) + 1
            Ordered = sorted(list(Node_Set), key=self._Node_Position_Sort_Key)
            Roots = [Node_Id for Node_Id in Ordered if Incoming.get(Node_Id, 0) <= 0]
            Leaves = [Node_Id for Node_Id in Ordered if Outgoing.get(Node_Id, 0) <= 0]
            if len(Roots) <= 0 and len(Ordered) > 0:
                Roots = [Ordered[0]]
            if len(Leaves) <= 0 and len(Ordered) > 0:
                Leaves = [Ordered[-1]]
            return Roots, Leaves
        except Exception:
            return [], []

    def _Node_Outgoing_Edges(self, Node_Id, Exclude_Node_Ids=None):
        try:
            Exclude = set([int(Each) for Each in list(Exclude_Node_Ids or [])])
            Output = []
            for Edge_Id, Edge in self._Edges.items():
                if self._Edge_Node_Id(Edge, 'From_Node', 'FromID') == int(Node_Id) and self._Edge_Node_Id(Edge, 'To_Node', 'ToID') not in Exclude:
                    Item = deepcopy(Edge)
                    Item['ID'] = int(Edge_Id)
                    Output.append(Item)
            return sorted(Output, key=self._Edge_Sort_Key)
        except Exception:
            return []

    def _Paste_Insert_Under_Target(self, Target_Node_Id, New_Nodes, New_Edges):
        try:
            if Target_Node_Id is None:
                return False
            Target_Node_Id = int(Target_Node_Id)
            New_Node_Set = set([int(Node_Id) for Node_Id in list(New_Nodes or []) if int(Node_Id) in self._Nodes])
            if Target_Node_Id not in self._Nodes or len(New_Node_Set) <= 0 or Target_Node_Id in New_Node_Set:
                return False
            Old_Outgoing = self._Node_Outgoing_Edges(Target_Node_Id, Exclude_Node_Ids=New_Node_Set)
            Bounds = self._Node_Bounds(New_Node_Set)
            Target_Bounds = self._Node_Bounds([Target_Node_Id])
            if Bounds is None or Target_Bounds is None:
                return False
            Gap = max(80.0, float(getattr(self, '_Node_Height', 80)) * 0.9)
            Block_Height = max(1.0, float(Bounds[3]) - float(Bounds[1]))
            self._Shift_Nodes_Below(Target_Node_Id, Exclude_Node_Ids=New_Node_Set, Offset_Y=Block_Height + Gap)
            Bounds = self._Node_Bounds(New_Node_Set)
            if Bounds is None:
                return False
            Target_Center_X = (float(Target_Bounds[0]) + float(Target_Bounds[2])) / 2.0
            Block_Center_X = (float(Bounds[0]) + float(Bounds[2])) / 2.0
            Offset_X = Target_Center_X - Block_Center_X
            Offset_Y = float(Target_Bounds[3]) + Gap - float(Bounds[1])
            self._Move_Nodes_By(New_Node_Set, Offset_X, Offset_Y)
            Roots, Leaves = self._Pasted_Root_Leaf_Nodes(New_Node_Set, New_Edges)
            Target_Output = None
            if len(Old_Outgoing) > 0:
                Target_Output = [self._Edge_Side(Old_Outgoing[0], 'From_Side', 'FromSide', 'Bottom'), self._Edge_Index(Old_Outgoing[0], 'From_Index', 'FromIndex')]
            if Target_Output is None:
                Target_Output = self._Port_By_Role(Target_Node_Id, Role='Output', Preferred=['Bottom', 'Right', 'Top', 'Left'])
            Root_Records = []
            if Target_Output is not None:
                for Root_Id in Roots:
                    Root_Input = self._Port_By_Role(Root_Id, Role='Input', Preferred=['Top', 'Left', 'Right', 'Bottom'])
                    if Root_Input is None:
                        continue
                    Record = self._Edge_Connection_Record(Target_Node_Id, Target_Output[0], Target_Output[1], Root_Id, Root_Input[0], Root_Input[1])
                    if isinstance(Record, dict):
                        Root_Records.append(Record)
            Leaf_Edges = []
            if len(Old_Outgoing) > 0 and len(Leaves) > 0:
                if len(Leaves) == 1:
                    for Edge in Old_Outgoing:
                        Leaf_Edges.append([Leaves[0], Edge])
                elif len(Old_Outgoing) == 1:
                    for Leaf_Id in Leaves:
                        Leaf_Edges.append([Leaf_Id, Old_Outgoing[0]])
                else:
                    for Index in range(min(len(Leaves), len(Old_Outgoing))):
                        Leaf_Edges.append([Leaves[Index], Old_Outgoing[Index]])
            Leaf_Records = []
            for Leaf_Id, Edge in Leaf_Edges:
                Leaf_Output = self._Port_By_Role(Leaf_Id, Role='Output', Preferred=['Bottom', 'Right', 'Top', 'Left'])
                if Leaf_Output is None:
                    continue
                Record = self._Edge_Connection_Record(Leaf_Id, Leaf_Output[0], Leaf_Output[1], self._Edge_Node_Id(Edge, 'To_Node', 'ToID'), self._Edge_Side(Edge, 'To_Side', 'ToSide', 'Top'), self._Edge_Index(Edge, 'To_Index', 'ToIndex'))
                if isinstance(Record, dict):
                    Leaf_Records.append(Record)
            if len(Old_Outgoing) <= 0:
                for Record in Root_Records:
                    self._Add_Edge_Record(Record)
                self._Clear_Edge_Route_Cache()
                return True
            if len(Root_Records) <= 0 or len(Leaf_Records) < len(Old_Outgoing):
                self._Clear_Edge_Route_Cache()
                return False
            Old_Edge_Map = {}
            for Edge in Old_Outgoing:
                Edge_Id = int(Edge.get('ID'))
                Old_Edge_Map[Edge_Id] = deepcopy(self._Edges.get(Edge_Id, Edge))
                self._Edges.pop(Edge_Id, None)
            Added_Edges = []
            Success = True
            for Record in Root_Records + Leaf_Records:
                Edge_Id = self._Add_Edge_Record(Record)
                if Edge_Id is None:
                    Success = False
                    break
                Added_Edges.append(int(Edge_Id))
            if not Success:
                for Edge_Id in Added_Edges:
                    self._Edges.pop(int(Edge_Id), None)
                for Edge_Id, Edge in Old_Edge_Map.items():
                    self._Edges[int(Edge_Id)] = deepcopy(Edge)
                self._Clear_Edge_Route_Cache()
                return False
            self._Clear_Edge_Route_Cache()
            return True
        except Exception:
            return False

    def _Node_Rect_Data(self, Node):
        try:
            X, Y, W, H = self._Node_Rect(Node)
            return [float(X), float(Y), float(X + W), float(Y + H)]
        except Exception:
            return [0.0, 0.0, 1.0, 1.0]

    def _Node_Port_Point_Data(self, Node, Side, Index=0):
        try:
            Ports = self._Normalize_Ports(Node.get('Ports', None))
            Side = str(Side)
            if not Ports.get(Side, False):
                return None
            Counts = self._Node_Port_Counts(Node)
            Count = int(Counts.get(Side, 0))
            if Count <= 0:
                return None
            Index = max(0, min(Count - 1, int(Index)))
            X1, Y1, X2, Y2 = self._Node_Rect_Data(Node)
            Offset = float(self._Port_Offset)
            Pad = float(max(14, min(28, (min(X2 - X1, Y2 - Y1) * 0.15))))
            Length = X2 - X1 if Side in ['Top', 'Bottom'] else Y2 - Y1
            Pad = 0.0 if self._Node_Label_Mode == 'Description' else min(Pad, max(0.0, Length / 2.0))
            Ratio = float(Index + 1) / float(Count + 1)
            if Side in ['Top', 'Bottom']:
                X = X1 + Pad + Ratio * max(0, X2 - X1 - 2 * Pad)
                Y = Y1 - Offset if Side == 'Top' else Y2 + Offset
                return [float(X), float(Y)]
            X = X1 - Offset if Side == 'Left' else X2 + Offset
            Y = Y1 + Pad + Ratio * max(0, Y2 - Y1 - 2 * Pad)
            return [float(X), float(Y)]
        except Exception:
            return None

    def _Port_Point(self, Node_Id, Side='Right', Index=0):
        try:
            Node = self._Nodes.get(int(Node_Id))
            if Node is None:
                return None
            return self._Node_Port_Point_Data(Node, Side, Index)
        except Exception:
            return None

    def _Node_Port_All_Points_Data(self, Node):
        Result = []
        try:
            Ports = self._Normalize_Ports(Node.get('Ports', None))
            Counts = self._Node_Port_Counts(Node)
            for Side in ['Top', 'Bottom', 'Left', 'Right']:
                if not Ports.get(Side, False):
                    continue
                for Index in range(max(0, int(Counts.get(Side, 0)))):
                    Point = self._Node_Port_Point_Data(Node, Side, Index)
                    if Point is not None:
                        Result.append([Side, int(Index), Point[0], Point[1]])
        except Exception:
            pass
        return Result

    def _Ranges_Overlap(self, A1, A2, B1, B2):
        try:
            return _Route_Ranges_Overlap(float(A1), float(A2), float(B1), float(B2))
        except Exception:
            return False

    def _Point_In_Rect(self, Point, Rect):
        try:
            return _Route_Point_In_Rect(float(Point[0]), float(Point[1]), Rect)
        except Exception:
            return False

    def _Segment_Hits_Rect(self, A, B, Rect):
        try:
            return _Route_Segment_Hits_Rect(float(A[0]), float(A[1]), float(B[0]), float(B[1]), Rect)
        except Exception:
            return False

    def _Point_In_Obstacles(self, X, Y, Obstacles):
        try:
            return _Route_Point_In_Obstacles(float(X), float(Y), Obstacles)
        except Exception:
            return False

    def _Segment_Clear(self, A, B, Obstacles):
        try:
            return _Route_Segment_Is_Clear(float(A[0]), float(A[1]), float(B[0]), float(B[1]), Obstacles)
        except Exception:
            return True

    def _Clean_Points(self, Points):
        try:
            return _Route_Edge_Clean_Points(Points)
        except Exception:
            return []

    def _Path_Clear(self, Points, Obstacles):
        try:
            Points = self._Clean_Points(Points)
            if len(Points) < 2:
                return False
            for Index in range(len(Points) - 1):
                if not self._Segment_Clear(Points[Index], Points[Index + 1], Obstacles):
                    return False
            return True
        except Exception:
            return False

    def _Edge_Side_Motion_Clear(self, A, B, Side, End=False):
        try:
            Side = str(Side)
            DX = float(B[0]) - float(A[0])
            DY = float(B[1]) - float(A[1])
            Tolerance = 0.001
            if not bool(End):
                if Side == 'Left' and DX > Tolerance:
                    return False
                if Side == 'Right' and DX < -Tolerance:
                    return False
                if Side == 'Top' and DY > Tolerance:
                    return False
                if Side == 'Bottom' and DY < -Tolerance:
                    return False
            else:
                if Side == 'Left' and DX < -Tolerance:
                    return False
                if Side == 'Right' and DX > Tolerance:
                    return False
                if Side == 'Top' and DY < -Tolerance:
                    return False
                if Side == 'Bottom' and DY > Tolerance:
                    return False
            return True
        except Exception:
            return True

    def _Edge_Simple_Path(self, Start, End, Obstacles, From_Side=None, To_Side=None):
        try:
            SX = float(Start[0])
            SY = float(Start[1])
            EX = float(End[0])
            EY = float(End[1])
            Candidates = []
            if abs(SX - EX) <= 0.001 or abs(SY - EY) <= 0.001:
                Candidates.append([[SX, SY], [EX, EY]])
            if From_Side in ['Left', 'Right']:
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
            elif From_Side in ['Top', 'Bottom']:
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
            elif abs(SX - EX) >= abs(SY - EY):
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
            else:
                Candidates.append([[SX, SY], [SX, EY], [EX, EY]])
                Candidates.append([[SX, SY], [EX, SY], [EX, EY]])
            for Path in Candidates:
                Clean = self._Clean_Points(Path)
                if len(Clean) < 2:
                    continue
                if not self._Edge_Side_Motion_Clear(Clean[0], Clean[1], From_Side, End=False):
                    continue
                if not self._Edge_Side_Motion_Clear(Clean[-2], Clean[-1], To_Side, End=True):
                    continue
                if self._Path_Clear(Clean, Obstacles):
                    return Clean
            return []
        except Exception:
            return []

    def _Edge_Node_Rects(self):
        # Share visible node geometry only during the current paint.
        Context = getattr(self, '_Edge_Obstacle_Context', None)
        if isinstance(Context, dict) and 'Nodes' in Context:
            return Context['Nodes']
        Result = []
        for Node_Id, Node in self._Nodes.items():
            if bool(Node.get('Visible', True)):
                Result.append((int(Node_Id), tuple(self._Node_Rect_Data(Node))))
        if isinstance(Context, dict):
            Context['Nodes'] = Result
        return Result

    def _Edge_Port_Rects(self, Radius):
        # Keep immutable port bounds so every edge receives independent obstacles.
        Context = getattr(self, '_Edge_Obstacle_Context', None)
        if isinstance(Context, dict) and Radius in Context.get('Ports', {}):
            return Context['Ports'][Radius]
        Result = []
        for Node_Id, Node in self._Nodes.items():
            if not bool(Node.get('Visible', True)):
                continue
            for Side, Index, X, Y in self._Node_Port_All_Points_Data(Node):
                Key = (int(Node_Id), str(Side), int(Index))
                Rect = (float(X) - Radius, float(Y) - Radius, float(X) + Radius, float(Y) + Radius)
                Result.append((Key, Rect))
        if isinstance(Context, dict):
            Context.setdefault('Ports', {})[Radius] = Result
        return Result

    def _Obstacle_Rects(self, Ignore=None, Pad=None):
        Result = []
        try:
            Ignore_Set = set([int(Each) for Each in (Ignore or [])])
            if Pad is None:
                Pad = max(8.0, float(self._Edge_Route_Padding) + float(self._Port_Offset) + 8.0)
            for Node_Id, Rect in self._Edge_Node_Rects():
                if Node_Id in Ignore_Set:
                    continue
                X1, Y1, X2, Y2 = Rect
                Result.append([X1 - float(Pad), Y1 - float(Pad), X2 + float(Pad), Y2 + float(Pad)])
        except Exception:
            pass
        return Result

    def _Edge_Node_Obstacles(self, From_Node=None, To_Node=None):
        try:
            Padding = float(max(2.0, float(getattr(self, '_Edge_Route_Padding', 10))))
            Port_Padding = float(max(1.0, min(Padding, float(self._Port_Offset) - 1.0)))
            Endpoint_Nodes = set()
            if From_Node not in [None, False, '']:
                Endpoint_Nodes.add(int(From_Node))
            if To_Node not in [None, False, '']:
                Endpoint_Nodes.add(int(To_Node))
            Obstacles = []
            for Node_Id, Rect in self._Edge_Node_Rects():
                X1, Y1, X2, Y2 = Rect
                Use_Padding = Port_Padding if Node_Id in Endpoint_Nodes else Padding
                Obstacles.append([float(X1) - Use_Padding, float(Y1) - Use_Padding, float(X2) + Use_Padding, float(Y2) + Use_Padding])
            return Obstacles
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Edge_Node_Obstacles -> {E}')
            return []

    def _Edge_Node_Obstacles_Ignore(self, From_Node=None, To_Node=None):
        try:
            Ignore = []
            if From_Node not in [None, False, '']:
                Ignore.append(int(From_Node))
            if To_Node not in [None, False, '']:
                Ignore.append(int(To_Node))
            return self._Obstacle_Rects(Ignore=Ignore, Pad=max(2.0, float(self._Edge_Route_Padding)))
        except Exception:
            return []

    def _Edge_Port_Obstacles(self, From_Node=None, From_Side=None, From_Index=0, To_Node=None, To_Side=None, To_Index=0, Pad=None):
        try:
            Ignore = set()
            if From_Node not in [None, False, ''] and From_Side not in [None, False, '']:
                Ignore.add((int(From_Node), str(From_Side), int(From_Index)))
            if To_Node not in [None, False, ''] and To_Side not in [None, False, '']:
                Ignore.add((int(To_Node), str(To_Side), int(To_Index)))
            if Pad is None:
                Pad = max(2.0, float(getattr(self, '_Edge_Route_Padding', 10)) * 0.55)
            Radius = float(self._Port_Radius) + float(getattr(self, '_Edge_Thickness', 2)) + float(Pad)
            Obstacles = []
            for Key, Rect in self._Edge_Port_Rects(Radius):
                if Key not in Ignore:
                    Obstacles.append(list(Rect))
            return Obstacles
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Edge_Port_Obstacles -> {E}')
            return []

    def _Edge_Parallel_Offset(self, Edge):
        try:
            Edge_Id = int(Edge.get('ID', -1))
            From_Node = int(Edge.get('From_Node', Edge.get('FromID', 0)))
            To_Node = int(Edge.get('To_Node', Edge.get('ToID', 0)))
            Related = []
            for Each_Id, Each_Edge in self._Edges.items():
                Each_From = int(Each_Edge.get('From_Node', Each_Edge.get('FromID', 0)))
                Each_To = int(Each_Edge.get('To_Node', Each_Edge.get('ToID', 0)))
                if Each_From == From_Node and Each_To == To_Node:
                    Related.append(int(Each_Id))
            Related = sorted(Related)
            if len(Related) <= 1 or Edge_Id not in Related:
                return 0.0
            Index = Related.index(Edge_Id)
            Spacing = float(max(44.0, float(self._Port_Radius) * 7.0, float(self._Edge_Thickness) * 12.0))
            return float(Index - ((len(Related) - 1) / 2.0)) * Spacing
        except Exception:
            return 0.0

    def _Edge_Route_Candidates(self, SX, SY, EX, EY, Stagger, Obstacles):
        try:
            Gap = float(max(24.0, float(getattr(self, '_Edge_Route_Padding', 10)) * 2.0, float(self._Port_Offset) * 2.0))
            return _Route_Edge_Route_Candidates(float(SX), float(SY), float(EX), float(EY), float(Stagger), Obstacles, Gap)
        except Exception:
            return [[float(SX), float(EX)], [float(SY), float(EY)]]

    def _Edge_Find_Path(self, SX, SY, EX, EY, Stagger, Obstacles):
        try:
            Gap = float(max(24.0, float(getattr(self, '_Edge_Route_Padding', 10)) * 2.0, float(self._Port_Offset) * 2.0))
            return _Route_Edge_Find_Path(float(SX), float(SY), float(EX), float(EY), float(Stagger), Obstacles, Gap, float(self._Canvas_Width), float(self._Canvas_Height))
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Edge_Find_Path -> {E}')
            return []

    def _Best_Fallback_Path(self, Start, End, Obstacles):
        try:
            Extra = max(32.0, float(self._Edge_Route_Padding) + float(self._Port_Offset) + float(self._Port_Radius) + float(self._Edge_Thickness) + 18.0)
            if len(Obstacles) > 0:
                Left = min([float(Rect[0]) for Rect in Obstacles]) - Extra
                Right = max([float(Rect[2]) for Rect in Obstacles]) + Extra
                Top = min([float(Rect[1]) for Rect in Obstacles]) - Extra
                Bottom = max([float(Rect[3]) for Rect in Obstacles]) + Extra
            else:
                Left = min(float(Start[0]), float(End[0])) - Extra
                Right = max(float(Start[0]), float(End[0])) + Extra
                Top = min(float(Start[1]), float(End[1])) - Extra
                Bottom = max(float(Start[1]), float(End[1])) + Extra
            Candidates = [[Start, [Start[0], End[1]], End], [Start, [End[0], Start[1]], End], [Start, [Start[0], Top], [End[0], Top], End], [Start, [Start[0], Bottom], [End[0], Bottom], End], [Start, [Left, Start[1]], [Left, End[1]], End], [Start, [Right, Start[1]], [Right, End[1]], End], [Start, [Start[0], Top], [Right, Top], [Right, End[1]], End], [Start, [Start[0], Bottom], [Right, Bottom], [Right, End[1]], End], [Start, [Left, Start[1]], [Left, Top], [End[0], Top], End], [Start, [Right, Start[1]], [Right, Bottom], [End[0], Bottom], End]]
            Best = []
            Best_Length = None
            for Path in Candidates:
                Clean = self._Clean_Points(Path)
                if not self._Path_Clear(Clean, Obstacles):
                    continue
                Length = 0.0
                for Index in range(len(Clean) - 1):
                    Length += math.hypot(Clean[Index + 1][0] - Clean[Index][0], Clean[Index + 1][1] - Clean[Index][1])
                if Best_Length is None or Length < Best_Length:
                    Best_Length = Length
                    Best = Clean
            return Best
        except Exception:
            return []

    def _Edge_Finalize_Points(self, Points, Obstacles):
        try:
            Clean = self._Clean_Points(Points)
            if self._Path_Clear(Clean, Obstacles):
                return Clean
            return []
        except Exception:
            return self._Clean_Points(Points)

    def _Edge_Emergency_Path(self, FX, FY, SX, SY, EX, EY, TX, TY):
        try:
            if abs(float(SX) - float(EX)) >= abs(float(SY) - float(EY)):
                Middle = (float(SX) + float(EX)) / 2.0
                return self._Clean_Points([[FX, FY], [SX, SY], [Middle, SY], [Middle, EY], [EX, EY], [TX, TY]])
            Middle = (float(SY) + float(EY)) / 2.0
            return self._Clean_Points([[FX, FY], [SX, SY], [SX, Middle], [EX, Middle], [EX, EY], [TX, TY]])
        except Exception:
            return self._Clean_Points([[FX, FY], [TX, TY]])

    def _Font_Zoom_Size(self, Value, Default=8):
        try:
            Size = max(6.0, min(48.0, float(Value if Value not in [None, False, ''] else Default)))
            return int(Size) if float(Size).is_integer() else round(Size, 2)
        except Exception:
            return int(Default)

    def _Font_Zoomed_Size(self, Value):
        try:
            return self._Font_Zoom_Size(float(Value) + float(getattr(self, '_Font_Zoom_Offset', 0.0)), Value)
        except Exception:
            return self._Font_Zoom_Size(Value)

    def _Font_Zoom(self, Steps=1):
        try:
            Steps = int(Steps)
            if Steps == 0:
                return False
            Base_Size = float(getattr(self, '_Node_Text_Size', 8))
            Size = self._Font_Zoom_Size(Base_Size + float(getattr(self, '_Font_Zoom_Offset', 0.0)), Base_Size)
            New_Size = self._Font_Zoom_Size(float(Size) + Steps, Size)
            if New_Size == Size:
                return False
            self._Font_Zoom_Offset = float(New_Size) - Base_Size
            if self._Node_Label_Mode == 'Description':
                self._Clear_Edge_Route_Cache()
            self._Refresh_Widget()
            return True
        except Exception:
            return False

    def _Clear_Edge_Route_Cache(self):
        try:
            self._Node_Tooltip_Cancel()
            self._Edge_Point_Cache = {}
            self._Edge_Route_Revision = int(getattr(self, '_Edge_Route_Revision', 0)) + 1
            Context = getattr(self, '_Edge_Obstacle_Context', None)
            if isinstance(Context, dict):
                Context.clear()
            return True
        except Exception:
            self._Edge_Point_Cache = {}
            self._Edge_Route_Revision = 0
            return False

    def _Invalidate_Edge_Route_Cache(self, Edge_Id=None):
        try:
            if not hasattr(self, '_Edge_Point_Cache'):
                self._Edge_Point_Cache = {}
            if Edge_Id in [None, False, '']:
                return self._Clear_Edge_Route_Cache()
            self._Edge_Point_Cache.pop(int(Edge_Id), None)
            return True
        except Exception:
            return self._Clear_Edge_Route_Cache()

    def _Connected_Edge_Ids(self, Node_Ids=None):
        try:
            if Node_Ids in [None, False, '']:
                return []
            if not isinstance(Node_Ids, (list, tuple, set)):
                Node_Ids = [Node_Ids]
            Node_Set = set()
            for Node_Id in Node_Ids:
                try:
                    Node_Set.add(int(Node_Id))
                except Exception:
                    pass
            Result = []
            if len(Node_Set) <= 0:
                return Result
            for Edge_Id, Edge in self._Edges.items():
                try:
                    From_Node = int(Edge.get('From_Node', Edge.get('FromID', 0)))
                    To_Node = int(Edge.get('To_Node', Edge.get('ToID', 0)))
                    if From_Node in Node_Set or To_Node in Node_Set:
                        Result.append(int(Edge_Id))
                except Exception:
                    pass
            return sorted(list(set(Result)))
        except Exception:
            return []

    def _Invalidate_Node_Edge_Routes(self, Node_Ids=None):
        # A moved node can obstruct connections between other nodes as well.
        try:
            Result = self._Connected_Edge_Ids(Node_Ids)
            if Node_Ids:
                self._Clear_Edge_Route_Cache()
            return Result
        except Exception:
            return []

    def _Edge_Point_Signature(self, Edge_Id, Edge):
        try:
            From_Node = int(Edge.get('From_Node', Edge.get('FromID', 0)))
            To_Node = int(Edge.get('To_Node', Edge.get('ToID', 0)))
            Return = [int(getattr(self, '_Edge_Route_Revision', 0)), int(Edge_Id if Edge_Id not in [None, False, ''] else Edge.get('ID', 0)), From_Node, To_Node, str(Edge.get('From_Side', Edge.get('FromSide', 'Right'))), str(Edge.get('To_Side', Edge.get('ToSide', 'Left'))), int(Edge.get('From_Index', Edge.get('FromIndex', 0))), int(Edge.get('To_Index', Edge.get('ToIndex', 0))), round(float(Edge.get('Thickness', self._Edge_Thickness)), 3), round(float(self._Edge_Parallel_Offset(Edge)), 3), round(float(getattr(self, '_Port_Offset', 12)), 3), round(float(getattr(self, '_Port_Radius', 5)), 3), round(float(getattr(self, '_Edge_Route_Padding', 10)), 3), int(bool(getattr(self, '_Edge_Shortcut', True)))]
            for Node_Id in sorted(list(set([From_Node, To_Node]))):
                Node = self._Nodes.get(Node_Id, {})
                Return.append(int(Node_Id))
                Return.append(bool(Node.get('Visible', True)))
                if not bool(Node.get('Visible', True)):
                    continue
                Return.extend([round(float(Value), 3) for Value in self._Node_Rect_Data(Node)])
                Return.append(str(Node.get('Ports', {})))
                Return.append(str(Node.get('Port_Counts', Node.get('PortCounts', {}))))
            return tuple(Return)
        except Exception:
            return None

    def _Route_Edge_Cached(self, Edge_Id, Edge):
        try:
            if not hasattr(self, '_Edge_Point_Cache'):
                self._Edge_Point_Cache = {}
            Cache_Id = Edge_Id if Edge_Id not in [None, False, ''] else Edge.get('ID', None)
            Signature = self._Edge_Point_Signature(Cache_Id, Edge) if Cache_Id not in [None, False, ''] else None
            if Signature is not None:
                Cache_Id = int(Cache_Id)
                Cached = self._Edge_Point_Cache.get(Cache_Id, None)
                if Cached is not None and Cached.get('Signature') == Signature:
                    return Cached.get('Points', [])
            Points = self._Route_Edge(Edge)
            if Signature is not None:
                self._Edge_Point_Cache[int(Cache_Id)] = {'Signature': Signature, 'Points': Points}
            return Points
        except Exception:
            return self._Route_Edge(Edge)

    def _Route_Edge(self, Edge):
        Settings = {Key:getattr(self,'_'+Key,Default) for Key,Default in [('Canvas_Width',1800),('Canvas_Height',1200),('Node_Label_Mode','Both'),('Node_Anchor','Center'),('Node_Width',100),('Node_Height',50),('Port_Counts',{}),('Port_Offset',5),('Port_Radius',5),('Edge_Route_Padding',10),('Edge_Thickness',2),('Edge_Shortcut',True),('Edge_Avoid_Nodes',True),('Edge_Node_Cross_Fallback',True),('Edge_Simplify',True),('Edge_Simplify_Tolerance',3),('Edge_Small_Bend_Tolerance',10)]}
        Nodes = {Key:dict(Node,Height=self._Node_Display_Height(Node)) for Key,Node in self._Nodes.items()}
        Edges = dict(self._Edges)
        Key = int(Edge.get('ID',-1))
        Edges[Key] = Edge
        return Flowchart_Route(Nodes,Edges,Settings,Key)[str(Key)]

    def _Drag_Ghost_Active(self):
        try:
            if self._Drag_Mode != 'Move_Node':
                return False
            if not bool(getattr(self, '_Drag_Started', False)):
                return False
            if self._Drag_Node_Id not in self._Nodes:
                return False
            if self._Drag_Ghost_X is None or self._Drag_Ghost_Y is None:
                return False
            return True
        except Exception:
            return False

    def _Drag_Ghost_Targets(self):
        try:
            if not self._Drag_Ghost_Active():
                return set()
            Targets = set()
            if isinstance(getattr(self, '_Drag_Multi_Original', None), dict) and len(self._Drag_Multi_Original) > 0:
                for Node_Id in self._Drag_Multi_Original.keys():
                    if int(Node_Id) in self._Nodes:
                        Targets.add(int(Node_Id))
            if len(Targets) <= 0 and self._Drag_Node_Id in self._Nodes:
                Targets.add(int(self._Drag_Node_Id))
            return Targets
        except Exception:
            return set()

    def _Selection_Box_Rect(self):
        try:
            if self._Selection_Box_Start is None or self._Selection_Box_Current is None:
                return None
            X1, Y1 = self._Selection_Box_Start
            X2, Y2 = self._Selection_Box_Current
            return [min(float(X1), float(X2)), min(float(Y1), float(Y2)), max(float(X1), float(X2)), max(float(Y1), float(Y2))]
        except Exception:
            return None

    def _Selection_Box_Node_Ids(self, Rect=None):
        try:
            Rect = self._Selection_Box_Rect() if Rect is None else Rect
            if Rect is None:
                return []
            Result = []
            for Node_Id, Node in self._Nodes.items():
                if not bool(Node.get('Visible', True)):
                    continue
                if self._Rect_Overlaps(Rect, self._Node_Rect_Data(Node), 0):
                    Result.append(int(Node_Id))
            return sorted(Result)
        except Exception:
            return []

    def _Selection_Box_Select(self, Rect=None):
        try:
            Node_Ids = self._Selection_Box_Node_Ids(Rect)
            if len(Node_Ids) <= 0:
                return []
            Old_Nodes = self._Selected_Node_Set()
            Old_Edges = self._Selected_Edge_Set()
            New_Nodes = set(Old_Nodes)
            for Node_Id in Node_Ids:
                New_Nodes.add(int(Node_Id))
            if New_Nodes == Old_Nodes:
                return Node_Ids
            self._Selected_Node_Ids = New_Nodes
            self._Selected_Edge_Ids = Old_Edges
            self._Selected_Node_Id = sorted(New_Nodes)[-1] if len(New_Nodes) > 0 else None
            self._Selected_Edge_Id = sorted(Old_Edges)[-1] if len(Old_Edges) > 0 else None
            if self._Widget is not None:
                self._Widget.Refresh()
            self._Fire('Select', Selection=self.Selected())
            return Node_Ids
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Selection_Box_Select -> {E}')
            return []

    def _Draw_Ghost(self, DC):
        try:
            if not self._Drag_Ghost_Active():
                return False
            DX = float(self._Drag_Ghost_X) - float(self._Drag_Original_X)
            DY = float(self._Drag_Ghost_Y) - float(self._Drag_Original_Y)
            Targets = self._Drag_Multi_Original if isinstance(getattr(self, '_Drag_Multi_Original', None), dict) and len(self._Drag_Multi_Original) > 0 else {int(self._Drag_Node_Id): [float(self._Drag_Original_X), float(self._Drag_Original_Y)]}
            Ghost_Fill = _Color(getattr(self, '_Ghost_Fill', '#E0F2FE'), '#E0F2FE')
            Ghost_Outline = _Color(getattr(self, '_Ghost_Outline', self._Selected_Color), '#38bdf8')
            DC.SetBrush(UI.Brush(Ghost_Fill))
            DC.SetPen(UI.Pen(Ghost_Outline, max(2, int(float(self._Selected_Thickness) * float(self._Zoom)))))
            for Node_Id, Origin in Targets.items():
                if int(Node_Id) not in self._Nodes:
                    continue
                Node = deepcopy(self._Nodes[int(Node_Id)])
                Node['X'] = float(Origin[0]) + DX
                Node['Y'] = float(Origin[1]) + DY
                X, Y, W, H = self._Node_Rect(Node)
                SX, SY = self._Screen(X, Y)
                SW = int(W * float(self._Zoom))
                SH = int(H * float(self._Zoom))
                Radius = int(float(Node.get('Radius', self._Node_Radius)) * float(self._Zoom))
                if Radius > 0:
                    DC.DrawRoundedRectangle(SX, SY, max(1, SW), max(1, SH), Radius)
                else:
                    DC.DrawRectangle(SX, SY, max(1, SW), max(1, SH))
                Port_Radius = max(2, int(float(self._Port_Radius) * float(self._Zoom)))
                DC.SetBrush(UI.Brush(Ghost_Fill))
                DC.SetPen(UI.Pen(Ghost_Outline, 2))
                for Side, Index, PX, PY in self._Node_Port_All_Points_Data(Node):
                    X_Port, Y_Port = self._Screen(PX, PY)
                    DC.DrawCircle(X_Port, Y_Port, Port_Radius)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Ghost -> {E}')
            return False

    def _Draw_Selection_Box(self, DC):
        try:
            if self._Drag_Mode != 'Select_Box':
                return False
            Rect = self._Selection_Box_Rect()
            if Rect is None:
                return False
            SX1, SY1 = self._Screen(Rect[0], Rect[1])
            SX2, SY2 = self._Screen(Rect[2], Rect[3])
            X = min(SX1, SX2)
            Y = min(SY1, SY2)
            W = abs(SX2 - SX1)
            H = abs(SY2 - SY1)
            Color = _Color(getattr(self, '_Selected_Color', '#38bdf8'), '#38bdf8')
            Width = max(1, int(max(1.0, float(getattr(self, '_Selected_Thickness', 4)) / 2.0)))
            DC.SetBrush(UI.TRANSPARENT_BRUSH)
            DC.SetPen(UI.Pen(Color, Width, UI.PENSTYLE_DOT))
            DC.DrawRectangle(int(X), int(Y), max(1, int(W)), max(1, int(H)))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Selection_Box -> {E}')
            return False

    def _Draw_Content(self, DC, Size):
        Previous_Context = getattr(self, '_Edge_Obstacle_Context', None)
        Previous_Revision = getattr(self, '_Edge_Route_Revision', 0)
        self._Edge_Obstacle_Context = {}
        try:
            if self._Grid:
                DC.SetPen(UI.Pen(_Color(self._Grid_Color, '#17202C'), 1))
                Step = max(2, int(float(self._Grid_Size) * float(self._Zoom)))
                Start_X = int(self._Pan_X % Step)
                Start_Y = int(self._Pan_Y % Step)
                for X in range(Start_X, Size.width, Step):
                    DC.DrawLine(X, 0, X, Size.height)
                for Y in range(Start_Y, Size.height, Step):
                    DC.DrawLine(0, Y, Size.width, Y)
            for Edge_Id, Edge in self._Edges.items():
                self._Draw_Edge(DC, Edge_Id, Edge)
            for Node_Id, Node in self._Nodes.items():
                self._Draw_Node(DC, Node_Id, Node)
            self._Draw_Ghost(DC)
            self._Draw_Preview(DC)
            self._Draw_Selection_Box(DC)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False
        finally:
            if isinstance(Previous_Context, dict) and Previous_Revision != getattr(self, '_Edge_Route_Revision', 0):
                Previous_Context.clear()
            self._Edge_Obstacle_Context = Previous_Context

    def _Draw_Preview(self, DC):
        try:
            if self._Drag_Mode in ['Move_Edge_From', 'Move_Edge_To'] and self._Move_Edge_Id in self._Edges and self._Connect_Point is not None:
                Edge = self._Edges.get(self._Move_Edge_Id, {})
                if self._Drag_Mode == 'Move_Edge_From':
                    From_Point = self._Connect_Point
                    To_Point = self._Port_Point(Edge.get('To_Node'), Edge.get('To_Side', 'Left'), Edge.get('To_Index', 0))
                else:
                    From_Point = self._Port_Point(Edge.get('From_Node'), Edge.get('From_Side', 'Right'), Edge.get('From_Index', 0))
                    To_Point = self._Connect_Point
                if From_Point is None or To_Point is None:
                    return False
                X1, Y1 = self._Screen(*From_Point)
                X2, Y2 = self._Screen(*To_Point)
                DC.SetPen(UI.Pen(_Color(self._Preview_Edge_Color, '#000000'), max(1, int(float(self._Edge_Thickness)))))
                DC.DrawLine(X1, Y1, X2, Y2)
                Port = [Edge.get('To_Node'), Edge.get('To_Side', 'Left'), Edge.get('To_Index', 0)] if self._Drag_Mode == 'Move_Edge_From' else None
                self._Draw_Edge_Arrow(DC, X1, Y1, X2, Y2, self._Preview_Edge_Color, Port)
                return True
            if self._Connect_Start is None or self._Connect_Point is None:
                return False
            Node_Id, Side, Index = self._Connect_Start
            Point = self._Port_Point(Node_Id, Side, Index)
            if Point is None:
                return False
            X1, Y1 = self._Screen(*Point)
            X2, Y2 = self._Screen(*self._Connect_Point)
            DC.SetPen(UI.Pen(_Color(self._Preview_Edge_Color, '#000000'), max(1, int(float(self._Edge_Thickness)))))
            DC.DrawLine(X1, Y1, X2, Y2)
            self._Draw_Edge_Arrow(DC, X1, Y1, X2, Y2, self._Preview_Edge_Color)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Preview -> {E}')
            return False

    def _Draw_Edge(self, DC, Edge_Id, Edge):
        Points = self._Clean_Points(self._Route_Edge_Cached(Edge_Id, Edge))
        if len(Points) < 2:
            return False
        Thickness = int(float(Edge.get('Thickness', self._Edge_Thickness)) * float(self._Zoom))
        if Edge_Id in self._Selected_Edge_Ids:
            Thickness = max(Thickness, int(self._Selected_Thickness))
            Color = self._Selected_Color
        else:
            Color = Edge.get('Color', self._Edge_Color)
        DC.SetPen(UI.Pen(_Color(Color, '#111827'), max(1, Thickness)))
        for Index in range(len(Points) - 1):
            X1, Y1 = self._Screen(Points[Index][0], Points[Index][1])
            X2, Y2 = self._Screen(Points[Index + 1][0], Points[Index + 1][1])
            DC.DrawLine(X1, Y1, X2, Y2)
        for Index in range(len(Points) - 2, -1, -1):
            X1, Y1 = self._Screen(Points[Index][0], Points[Index][1])
            if X1 != X2 or Y1 != Y2:
                self._Draw_Edge_Arrow(DC, X1, Y1, X2, Y2, Color, [Edge.get('To_Node'), Edge.get('To_Side', 'Left'), Edge.get('To_Index', 0)])
                break
        return True

    def _Draw_Edge_Arrow(self, DC, X1, Y1, X2, Y2, Color, Port=None):
        # Paint the destination head from the existing final segment without changing its route.
        DX = X2 - X1
        DY = Y2 - Y1
        Distance = math.sqrt(DX * DX + DY * DY)
        Gap = 0.0
        Zoom = float(self._Zoom)
        Stroke = max(1, min(3, int(2.0 * Zoom)))
        if Distance <= 0.0:
            return False
        DX, DY = DX / Distance, DY / Distance
        if Port is not None:
            Gap = max(2, int(float(self._Port_Radius) * Zoom)) + max(1, int(2.0 * Zoom)) / 2.0
            Node = self._Nodes.get(int(Port[0]), {})
            if self._Port_Role(Port[1], Node, Port[2]) == 'Input':
                Gap /= max(abs(DX), abs(DY))
        Length = min(max(7.0, min(24.0, 12.0 * Zoom)), Distance - Gap - Stroke)
        if Length <= 1.0:
            return False
        Width = Length * 0.48
        Tip_X, Tip_Y = X2 - DX * (Gap + Stroke / 2.0), Y2 - DY * (Gap + Stroke / 2.0)
        Base_X, Base_Y = Tip_X - DX * Length, Tip_Y - DY * Length
        Fill = _Color(Color, '#111827')
        Pen = UI.Pen(Fill, int(Stroke))
        Pen.SetJoin(UI.JOIN_ROUND)
        DC.SetPen(Pen)
        DC.SetBrush(UI.Brush(Fill))
        DC.DrawPolygon([UI.Point(int(round(Tip_X)), int(round(Tip_Y))), UI.Point(int(round(Base_X - DY * Width)), int(round(Base_Y + DX * Width))), UI.Point(int(round(Base_X + DY * Width)), int(round(Base_Y - DX * Width)))])
        return True

    def _Node_Text_Pixel_Width(self, DC, Text=''):
        try:
            Size = DC.GetTextExtent(str(Text))
            try:
                return int(Size[0])
            except:
                return int(Size.width)
        except:
            return len(str(Text)) * 8

    def _Split_Node_Word(self, DC, Word='', Width=100):
        try:
            Width = max(1, int(Width))
            Pieces = []
            Part = ''
            for Char in str(Word):
                Candidate = Part + Char
                if Part != '' and self._Node_Text_Pixel_Width(DC, Candidate) > Width:
                    Pieces.append(Part)
                    Part = Char
                else:
                    Part = Candidate
            if Part != '':
                Pieces.append(Part)
            return Pieces
        except:
            return [str(Word)]

    def _Wrap_Node_Text(self, DC, Text='', Width=100):
        try:
            Width = max(1, int(Width))
            Lines = []
            for Paragraph in str(Text).replace('\r\n', '\n').replace('\r', '\n').split('\n'):
                Words = str(Paragraph).split()
                if len(Words) <= 0:
                    Lines.append('')
                    continue
                Line = ''
                for Word in Words:
                    Candidate = str(Word) if Line == '' else Line + ' ' + str(Word)
                    if self._Node_Text_Pixel_Width(DC, Candidate) <= Width:
                        Line = Candidate
                        continue
                    if Line != '':
                        Lines.append(Line)
                    if self._Node_Text_Pixel_Width(DC, Word) <= Width:
                        Line = str(Word)
                    else:
                        Pieces = self._Split_Node_Word(DC, Word, Width)
                        Lines.extend(Pieces[:-1])
                        Line = Pieces[-1] if len(Pieces) > 0 else str(Word)
                if Line != '':
                    Lines.append(Line)
            return Lines if len(Lines) > 0 else ['']
        except:
            return [str(Text)]

    def _Node_Text_Total_Height(self, Lines):
        try:
            Total = 0.0
            for Index, Line in enumerate(Lines):
                Total += float(Line[2])
                if Index < len(Lines) - 1:
                    Total += float(Line[3])
            return Total
        except:
            return 0.0

    def _Ellipsize_Node_Text(self, DC, Text='', Width=100):
        try:
            Width = max(1, int(Width))
            Text = str(Text).strip()
            Ellipsis = '...'
            Candidate = Text if Text.endswith(Ellipsis) else Text + Ellipsis
            if Text == '':
                return Ellipsis
            if self._Node_Text_Pixel_Width(DC, Candidate) <= Width:
                return Candidate
            while Text != '' and self._Node_Text_Pixel_Width(DC, Text + Ellipsis) > Width:
                Text = Text[:-1].rstrip()
            return (Text + Ellipsis) if Text != '' else Ellipsis
        except:
            return str(Text)

    def _Node_Draw_Lines(self, DC, Blocks, Text_Width=100, Max_Height=100):
        try:
            Lines = []
            for Block_Index, Block in enumerate(Blocks):
                Kind, Text, Size, Weight, Gap = Block
                DC.SetFont(_Font(max(1, int(float(Size) * float(self._Zoom))), Weight, self._Node_Font_Family))
                Wrapped = self._Wrap_Node_Text(DC, Text, Text_Width)
                for Line_Index, Text_Line in enumerate(Wrapped):
                    Gap_After = 0.0
                    if Line_Index < len(Wrapped) - 1:
                        Gap_After = float(Block[4])
                    elif Block_Index < len(Blocks) - 1:
                        Gap_After = float(Gap)
                    Lines.append([Kind, Text_Line, float(Size), Gap_After, Weight])
            Removed = False
            Max_Height = max(1.0, float(Max_Height))
            while len(Lines) > 1 and self._Node_Text_Total_Height(Lines) > Max_Height:
                Lines.pop()
                Removed = True
            if Removed and len(Lines) > 0:
                Weight = Lines[-1][4]
                Size = Lines[-1][2]
                DC.SetFont(_Font(max(1, int(float(Size) * float(self._Zoom))), Weight, self._Node_Font_Family))
                Lines[-1][1] = self._Ellipsize_Node_Text(DC, Lines[-1][1], Text_Width)
            return Lines
        except:
            return []

    def _Draw_Node(self, DC, Node_Id, Node):
        X, Y, W, H = self._Node_Rect(Node)
        SX, SY = self._Screen(X, Y)
        SW = int(W * float(self._Zoom))
        SH = int(H * float(self._Zoom))
        Fill = Node.get('Fill', Node.get('Background', self._Node_Fill))
        Border = Node.get('Border_Color', self._Node_Border_Color)
        Border_Size = int(float(Node.get('Border_Size', self._Node_Border_Size)))
        if Node_Id in self._Selected_Node_Ids:
            Border = self._Selected_Color
            Border_Size = max(Border_Size, int(self._Selected_Thickness))
        DC.SetBrush(UI.Brush(_Color(Fill, '#FFF7D6')))
        DC.SetPen(UI.Pen(_Color(Border, '#4F8EF7'), max(1, Border_Size)))
        Radius = int(float(self._Node_Radius) * float(self._Zoom))
        if Radius > 0:
            DC.DrawRoundedRectangle(SX, SY, max(1, SW), max(1, SH), Radius)
        else:
            DC.DrawRectangle(SX, SY, max(1, SW), max(1, SH))
        Title = str(Node.get('Title', ''))
        Description = str(Node.get('Description', ''))
        Type = str(Node.get('Type', ''))
        Content_Padding = float(Node.get('Content_Padding', getattr(self, '_Node_Content_Padding', 14)))
        Title_Size = float(self._Font_Zoomed_Size(Node.get('Title_Size', self._Node_Title_Size)))
        Text_Size = float(self._Font_Zoomed_Size(Node.get('Text_Size', self._Node_Text_Size)))
        Title_Gap = float(Node.get('Title_Description_Gap', Node.get('Title_Gap', getattr(self, '_Node_Title_Description_Gap', self._Node_Title_Gap))))
        Text_Line_Gap = float(Node.get('Text_Line_Gap', self._Node_Text_Line_Gap))
        Text_Left = X + Content_Padding
        Text_Width = max(20, int(max(1, W - Content_Padding * 2.0) * float(self._Zoom)))
        Text_Max_Height = max(1.0, H - Content_Padding * 2.0)
        Blocks = []
        if Title and not self._Node_Description_Only(Node):
            Blocks.append(['Title', Title, Title_Size, 'bold', Title_Gap])
        if Description:
            Blocks.append(['Description', Description, Text_Size, 'normal', Text_Line_Gap])
        if Type and bool(getattr(self, '_Node_Show_Type', False)):
            Blocks.append(['Type', Type, Text_Size, 'normal', Text_Line_Gap])
        if self._Node_Description_Only(Node):
            DC.SetFont(_Font(max(1, int(Text_Size * float(self._Zoom))), 'normal', self._Node_Font_Family))
            Lines = [['Description', self._Ellipsize_Node_Text(DC, Description, Text_Width) if self._Node_Text_Pixel_Width(DC, Description) > Text_Width else Description, Text_Size, 0, 'normal']]
        else:
            Lines = self._Node_Draw_Lines(DC, Blocks, Text_Width, Text_Max_Height)
        Total_Height = self._Node_Text_Total_Height(Lines)
        Current_Y = (Y + H / 2.0) - (Total_Height / 2.0)
        if _Base == 'WB':
            DC.text_background = _Color(Fill, '#FFF7D6')
        try:
            for Index, Line in enumerate(Lines):
                Kind, Text, Size, Gap_After, Weight = Line
                Current_Y += float(Size) / 2.0
                Color = Node.get('Title_Color', self._Node_Title_Color) if Kind == 'Title' else Node.get('Description_Color', self._Node_Description_Color)
                Font_Size = max(1, int(float(Size) * float(self._Zoom)))
                Line_Height = max(Font_Size + 4, int((float(Size) + 4.0) * float(self._Zoom)))
                X_Text, Y_Text = self._Screen(Text_Left, Current_Y)
                DC.SetTextForeground(_Color(Color, '#000000'))
                DC.SetFont(_Font(Font_Size, Weight, self._Node_Font_Family))
                Rect = UI.Rect(int(X_Text), int(Y_Text - Line_Height / 2.0), int(Text_Width), int(Line_Height))
                DC.DrawLabel(Text, Rect, UI.ALIGN_CENTER | UI.ALIGN_CENTER_VERTICAL)
                if Index < len(Lines) - 1:
                    Current_Y += float(Size) / 2.0
                    Current_Y += float(Gap_After)
            self._Draw_Node_Ports(DC, Node_Id, Node)
        finally:
            if _Base == 'WB':
                DC.text_background = None

    def _Draw_Node_Ports(self, DC, Node_Id, Node):
        Radius = max(2, int(float(self._Port_Radius) * float(self._Zoom)))
        X1, Y1, W, H = self._Node_Rect(Node)
        X2 = X1 + W
        Y2 = Y1 + H
        Label_Margin = float(max(float(Node.get('Port_Label_Margin', self._Port_Label_Margin)), 2.0))
        Label_Size = float(self._Font_Zoomed_Size(Node.get('Port_Label_Size', self._Port_Label_Size)))
        for Side, Index, X, Y in self._Node_Port_All_Points_Data(Node):
            Role = self._Port_Role(Side, Node, Index)
            Output = Role == 'Output'
            Both = Role == 'Both'
            Fill = self._Port_Color(Node, Side, Index, Output=Output)
            Stroke = self._Port_Both_Stroke if Both else self._Port_Output_Stroke if Output else self._Port_Input_Stroke
            SX, SY = self._Screen(X, Y)
            DC.SetBrush(UI.Brush(_Color(Fill, '#f8fafc')))
            DC.SetPen(UI.Pen(_Color(Stroke, '#64748b'), max(1, int(2 * float(self._Zoom)))))
            if Both:
                DC.DrawCircle(SX, SY, Radius)
            elif Output:
                Points = []
                for Angle in [0, 60, 120, 180, 240, 300]:
                    Points.append(UI.Point(int(round(SX + Radius * math.cos(math.radians(Angle)))), int(round(SY + Radius * math.sin(math.radians(Angle))))))
                DC.DrawPolygon(Points)
            else:
                DC.DrawRectangle(int(SX - Radius), int(SY - Radius), int(Radius * 2), int(Radius * 2))
            Name = self._Port_Name(Node, Side, Index).strip()
            if Name and self._Node_Label_Mode != 'Description':
                TX = X
                TY = Y
                Anchor = 'Center'
                if Side == 'Left':
                    TX = X1 + Label_Margin
                    Anchor = 'W'
                elif Side == 'Right':
                    TX = X2 - Label_Margin
                    Anchor = 'E'
                elif Side == 'Top':
                    TY = Y1 + Label_Margin
                    Anchor = 'N'
                elif Side == 'Bottom':
                    TY = Y2 - Label_Margin
                    Anchor = 'S'
                T_SX, T_SY = self._Screen(TX, TY)
                DC.SetTextForeground(_Color(Fill, '#000000'))
                DC.SetFont(_Font(max(1, int(Label_Size * float(self._Zoom))), 'normal', self._Node_Font_Family))
                Text_W, Text_H = DC.GetTextExtent(Name)
                Draw_X = T_SX - int(Text_W / 2)
                Draw_Y = T_SY - int(Text_H / 2)
                if Anchor == 'W':
                    Draw_X = T_SX
                elif Anchor == 'E':
                    Draw_X = T_SX - Text_W
                elif Anchor == 'N':
                    Draw_Y = T_SY
                elif Anchor == 'S':
                    Draw_Y = T_SY - Text_H
                DC.DrawText(Name, int(Draw_X), int(Draw_Y))

    def _Node_Hit(self, X, Y):
        WX, WY = self._World(X, Y)
        for Node_Id, Node in reversed(list(self._Nodes.items())):
            NX, NY, NW, NH = self._Node_Rect(Node)
            if WX >= NX and WX <= NX + NW and WY >= NY and WY <= NY + NH:
                return Node_Id
        return None

    def _Port_Hit(self, X, Y):
        try:
            WX, WY = self._World(X, Y)
            Limit = max(float(self._Port_Radius) * 2.0, 8.0) / max(0.001, float(self._Zoom))
            for Node_Id, Node in reversed(list(self._Nodes.items())):
                Best, Best_Distance = None, Limit
                Counts = self._Node_Port_Counts(Node)
                for Side in ['Top', 'Bottom', 'Left', 'Right']:
                    for Index in range(max(0, int(Counts.get(Side, 0)))):
                        Point = self._Port_Point(Node_Id, Side, Index)
                        if Point is None:
                            continue
                        PX, PY = Point
                        Distance = math.hypot(WX - PX, WY - PY)
                        if Distance <= Limit and (Best is None or Distance < Best_Distance):
                            Best, Best_Distance = [Node_Id, Side, Index], Distance
                if Best is not None:
                    return Best
            return None
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Port_Hit -> {E}')
            return None

    def _Edge_Hit(self, X, Y):
        WX, WY = self._World(X, Y)
        Best = None
        Best_Distance = 999999
        for Edge_Id, Edge in self._Edges.items():
            Points = self._Clean_Points(self._Route_Edge_Cached(Edge_Id, Edge))
            if len(Points) < 2:
                continue
            Total = 0.0
            Lengths = []
            for Index in range(len(Points) - 1):
                A = Points[Index]
                B = Points[Index + 1]
                Length = math.hypot(B[0] - A[0], B[1] - A[1])
                Lengths.append(Length)
                Total += Length
            Travel = 0.0
            for Index in range(len(Points) - 1):
                A = Points[Index]
                B = Points[Index + 1]
                Distance = self._Distance_To_Segment(WX, WY, A[0], A[1], B[0], B[1])
                if Distance < Best_Distance and Distance <= 8.0 / float(self._Zoom):
                    Ratio = 0.5
                    Segment = Lengths[Index] if Index < len(Lengths) else 0.0
                    if Total > 0 and Segment > 0:
                        DX = B[0] - A[0]
                        DY = B[1] - A[1]
                        Length2 = DX * DX + DY * DY
                        Part_Ratio = 0.0 if Length2 <= 0 else max(0.0, min(1.0, ((WX - A[0]) * DX + (WY - A[1]) * DY) / Length2))
                        Ratio = (Travel + Segment * Part_Ratio) / Total
                    Part = 'Body'
                    if Ratio <= 0.25:
                        Part = 'From'
                    elif Ratio >= 0.75:
                        Part = 'To'
                    Best = [Edge_Id, Part]
                    Best_Distance = Distance
                Travel += Lengths[Index] if Index < len(Lengths) else 0.0
        return Best

    def _Distance_To_Segment(self, X, Y, X1, Y1, X2, Y2):
        try:
            return _Route_Distance_To_Segment(float(X), float(Y), float(X1), float(Y1), float(X2), float(Y2))
        except Exception:
            return math.hypot(float(X) - float(X1), float(Y) - float(Y1))

    def _On_Button_Down(self, Event=None):
        try:
            self._Node_Tooltip_Cancel()
            self.Focus()
            Ctrl = Event.ControlDown() if hasattr(Event, 'ControlDown') else False
            Port = self._Port_Hit(Event.GetX(), Event.GetY())
            if Port is not None:
                Node_Id, Side, Index = Port
                self.Select_Node(Node_Id)
                Node = self._Nodes.get(Node_Id, {})
                if not self._Port_Is_Output(Side, Node, Index):
                    self._Fire('Port_Click', Node_Id=Node_Id, Side=Side, Index=Index, Port={'Node_Id': Node_Id, 'Side': Side, 'Index': Index})
                    self._Fire('Click')
                    return
                self._Connect_Start = [Node_Id, Side, Index]
                self._Connect_Point = self._World(Event.GetX(), Event.GetY())
                self._Drag_Mode = 'Connect'
                self._Fire('Port_Click', Node_Id=Node_Id, Side=Side, Index=Index, Port={'Node_Id': Node_Id, 'Side': Side, 'Index': Index})
                self._Fire('Click')
                if self._Widget is not None and not self._Widget.HasCapture():
                    self._Widget.CaptureMouse()
                if self._Widget is not None:
                    self._Widget.Refresh()
                return
            Node_Id = self._Node_Hit(Event.GetX(), Event.GetY())
            Edge_Id = None if Node_Id is not None else self._Edge_Hit(Event.GetX(), Event.GetY())
            if Node_Id is not None:
                if Ctrl:
                    self.Select_Node(Node_Id, Toggle=True)
                    self._Fire('Node_Click', Node=deepcopy(self._Nodes[Node_Id]), ID=Node_Id, Node_Id=Node_Id)
                    self._Fire('Click')
                    return
                if Node_Id not in self._Selected_Node_Set():
                    self.Select_Node(Node_Id)
                Node = self._Nodes[Node_Id]
                self._Drag_Mode = 'Move_Node'
                self._Drag_Node_Id = Node_Id
                self._Drag_Start = self._World(Event.GetX(), Event.GetY())
                self._Drag_Original = (Node.get('X', 0), Node.get('Y', 0))
                self._Drag_Original_X = float(Node.get('X', 0))
                self._Drag_Original_Y = float(Node.get('Y', 0))
                self._Drag_Ghost_X = self._Drag_Original_X
                self._Drag_Ghost_Y = self._Drag_Original_Y
                self._Drag_Started = False
                self._Drag_Multi_Original = {}
                for Each_Id in self._Selected_Node_Set():
                    Each_Node = self._Nodes.get(int(Each_Id), None)
                    if Each_Node is not None and not bool(Each_Node.get('Locked', False)) and not self._Node_Lock_Value(Each_Node, 'Move'):
                        self._Drag_Multi_Original[int(Each_Id)] = (float(Each_Node.get('X', 0)), float(Each_Node.get('Y', 0)))
                if Node_Id not in self._Drag_Multi_Original:
                    self._Drag_Multi_Original[Node_Id] = (float(Node.get('X', 0)), float(Node.get('Y', 0)))
                self._Fire('Node_Click', Node=deepcopy(Node), ID=Node_Id, Node_Id=Node_Id)
                if self._Widget is not None and not self._Widget.HasCapture():
                    self._Widget.CaptureMouse()
            elif Edge_Id is not None:
                Edge_Info = Edge_Id if isinstance(Edge_Id, (list, tuple)) else [Edge_Id, 'Body']
                Edge_Id = int(Edge_Info[0])
                Edge_Part = str(Edge_Info[1]) if len(Edge_Info) > 1 else 'Body'
                if Ctrl:
                    self.Select_Edge(Edge_Id, Toggle=True)
                    self._Fire('Edge_Click', Edge=deepcopy(self._Edges[Edge_Id]), ID=Edge_Id, Edge_Id=Edge_Id)
                    self._Fire('Click')
                    return
                self.Select_Edge(Edge_Id)
                self._Fire('Edge_Click', Edge=deepcopy(self._Edges[Edge_Id]), ID=Edge_Id, Edge_Id=Edge_Id)
                if Edge_Part in ['From', 'To']:
                    self._Drag_Mode = 'Move_Edge_From' if Edge_Part == 'From' else 'Move_Edge_To'
                    self._Move_Edge_Id = Edge_Id
                    self._Move_Edge_Snapshot = self.Export(False)
                    self._Move_Did_Change = False
                    self._Connect_Point = self._World(Event.GetX(), Event.GetY())
                    if self._Widget is not None and not self._Widget.HasCapture():
                        self._Widget.CaptureMouse()
            else:
                if Ctrl:
                    self._Drag_Mode = 'Select_Box'
                    self._Selection_Box_Start = self._World(Event.GetX(), Event.GetY())
                    self._Selection_Box_Current = self._Selection_Box_Start
                    self._Selection_Box_Started = False
                else:
                    self.Deselect()
                    self._Drag_Mode = 'Pan_View'
                    self._Pan_Start = (Event.GetX(), Event.GetY())
                    self._Pan_Original = (self._Pan_X, self._Pan_Y)
                if self._Widget is not None and not self._Widget.HasCapture():
                    self._Widget.CaptureMouse()
                self._Fire('Background_Click')
            self._Fire('Click')
            Event.Skip()
        except Exception:
            pass

    def _On_Button_Move(self, Event=None):
        try:
            self._Node_Tooltip_Update(Event)
            if self._Drag_Mode == 'Connect' and self._Connect_Start is not None:
                self._Connect_Point = self._World(Event.GetX(), Event.GetY())
                if self._Widget is not None:
                    self._Widget.Refresh()
                Event.Skip()
                return
            if self._Drag_Mode in ['Move_Edge_From', 'Move_Edge_To'] and self._Move_Edge_Id in self._Edges:
                self._Connect_Point = self._World(Event.GetX(), Event.GetY())
                self._Move_Did_Change = True
                if self._Widget is not None:
                    self._Widget.Refresh()
                Event.Skip()
                return
            if self._Drag_Mode == 'Pan_View' and self._Pan_Start is not None and self._Pan_Original is not None and Event.Dragging():
                self._Pan_X = self._Pan_Original[0] + Event.GetX() - self._Pan_Start[0]
                self._Pan_Y = self._Pan_Original[1] + Event.GetY() - self._Pan_Start[1]
                if self._Widget is not None:
                    self._Widget.Refresh()
                Event.Skip()
                return
            if self._Drag_Mode == 'Select_Box' and self._Selection_Box_Start is not None:
                if not Event.Dragging():
                    Event.Skip()
                    return
                self._Selection_Box_Current = self._World(Event.GetX(), Event.GetY())
                DX = (self._Selection_Box_Current[0] - self._Selection_Box_Start[0]) * float(self._Zoom)
                DY = (self._Selection_Box_Current[1] - self._Selection_Box_Start[1]) * float(self._Zoom)
                if math.hypot(DX, DY) >= float(getattr(self, '_Drag_Start_Distance', 3)):
                    self._Selection_Box_Started = True
                if self._Widget is not None:
                    self._Widget.Refresh()
                Event.Skip()
                return
            if self._Drag_Node_Id is None or self._Drag_Start is None or self._Drag_Original is None or not Event.Dragging():
                Event.Skip()
                return
            WX, WY = self._World(Event.GetX(), Event.GetY())
            DX = WX - self._Drag_Start[0]
            DY = WY - self._Drag_Start[1]
            Distance = math.hypot(DX * float(self._Zoom), DY * float(self._Zoom))
            if not bool(getattr(self, '_Drag_Started', False)) and Distance < float(getattr(self, '_Drag_Start_Distance', 3)):
                Event.Skip()
                return
            self._Drag_Started = True
            self._Drag_Ghost_X = self._Snap(float(self._Drag_Original_X) + DX)
            self._Drag_Ghost_Y = self._Snap(float(self._Drag_Original_Y) + DY)
            if self._Widget is not None:
                self._Widget.Refresh()
            Event.Skip()
        except Exception:
            pass

    def _On_Button_Up(self, Event=None):
        try:
            if self._Drag_Mode == 'Connect' and self._Connect_Start is not None:
                Target = self._Port_Hit(Event.GetX(), Event.GetY())
                From_Node, From_Side, From_Index = self._Connect_Start
                if Target is not None:
                    To_Node, To_Side, To_Index = Target
                    if To_Node != From_Node or To_Side != From_Side or To_Index != From_Index:
                        self.Add_Edge(From_Node=From_Node, From_Side=From_Side, From_Index=From_Index, To_Node=To_Node, To_Side=To_Side, To_Index=To_Index)
                self._Connect_Start = None
                self._Connect_Point = None
                self._Drag_Mode = ''
                if self._Widget is not None:
                    if self._Widget.HasCapture():
                        self._Widget.ReleaseMouse()
                    self._Widget.Refresh()
                Event.Skip()
                return
            if self._Drag_Mode in ['Move_Edge_From', 'Move_Edge_To'] and self._Move_Edge_Id in self._Edges:
                Edge_Id = int(self._Move_Edge_Id)
                Edge = self._Edges.get(Edge_Id, None)
                Target = self._Port_Hit(Event.GetX(), Event.GetY())
                Changed = False
                Old_Edge = self.Get_Edge(Edge_Id)
                if Edge is not None and Target is not None:
                    Node_Id, Side, Index = Target
                    if self._Drag_Mode == 'Move_Edge_To':
                        From_Node = Edge.get('From_Node')
                        From_Side = Edge.get('From_Side')
                        From_Index = Edge.get('From_Index')
                        if self._Connection_Is_Valid(From_Node, From_Side, From_Index, Node_Id, Side, Index, Ignore_Edge_Id=Edge_Id, Fire=True):
                            self._Push_Undo()
                            Edge['To_Node'] = int(Node_Id)
                            Edge['To_Side'] = str(Side)
                            Edge['To_Index'] = int(Index)
                            self._Invalidate_Edge_Route_Cache(Edge_Id)
                            Changed = True
                    else:
                        To_Node = Edge.get('To_Node')
                        To_Side = Edge.get('To_Side')
                        To_Index = Edge.get('To_Index')
                        if self._Connection_Is_Valid(Node_Id, Side, Index, To_Node, To_Side, To_Index, Ignore_Edge_Id=Edge_Id, Fire=True):
                            self._Push_Undo()
                            Edge['From_Node'] = int(Node_Id)
                            Edge['From_Side'] = str(Side)
                            Edge['From_Index'] = int(Index)
                            if bool(Edge.get('Auto_Color', False)):
                                Edge['Color'] = self._Output_Port_Color(Edge.get('From_Node'), Edge.get('From_Side'), Edge.get('From_Index'))
                            self._Invalidate_Edge_Route_Cache(Edge_Id)
                            Changed = True
                self._Drag_Mode = ''
                self._Move_Edge_Id = None
                self._Move_Edge_Snapshot = None
                self._Move_Did_Change = False
                self._Connect_Point = None
                if self._Widget is not None:
                    if self._Widget.HasCapture():
                        self._Widget.ReleaseMouse()
                    self._Widget.Refresh()
                if Changed:
                    self._Fire('Edge_Change', ID=Edge_Id, Edge_Id=Edge_Id, Edge=self.Get_Edge(Edge_Id), Old_Edge=Old_Edge, New_Edge=self.Get_Edge(Edge_Id))
                    self._Fire('Change')
                Event.Skip()
                return
            if self._Drag_Mode == 'Select_Box':
                if self._Selection_Box_Start is not None:
                    self._Selection_Box_Current = self._World(Event.GetX(), Event.GetY())
                    Rect = self._Selection_Box_Rect()
                    if bool(getattr(self, '_Selection_Box_Started', False)) and Rect is not None:
                        self._Selection_Box_Select(Rect)
                self._Selection_Box_Start = None
                self._Selection_Box_Current = None
                self._Selection_Box_Started = False
                self._Drag_Mode = ''
                if self._Widget is not None and self._Widget.HasCapture():
                    self._Widget.ReleaseMouse()
                if self._Widget is not None:
                    self._Widget.Refresh()
                Event.Skip()
                return
            if self._Drag_Mode == 'Move_Node' and self._Drag_Node_Id is not None:
                Targets = self._Drag_Multi_Original if isinstance(self._Drag_Multi_Original, dict) and len(self._Drag_Multi_Original) > 0 else {self._Drag_Node_Id: self._Drag_Original}
                Changed = False
                Updates = {}
                Old_Nodes = {}
                if bool(getattr(self, '_Drag_Started', False)):
                    DX = 0.0 if self._Drag_Ghost_X is None else float(self._Drag_Ghost_X) - float(self._Drag_Original_X)
                    DY = 0.0 if self._Drag_Ghost_Y is None else float(self._Drag_Ghost_Y) - float(self._Drag_Original_Y)
                    for Each_Id, Origin in Targets.items():
                        Each_Id = int(Each_Id)
                        if Each_Id in self._Nodes:
                            Old_Nodes[Each_Id] = deepcopy(self._Nodes[Each_Id])
                            New_X = self._Snap(float(Origin[0]) + DX)
                            New_Y = self._Snap(float(Origin[1]) + DY)
                            Updates[Each_Id] = [New_X, New_Y]
                            if float(self._Nodes[Each_Id].get('X', 0)) != New_X or float(self._Nodes[Each_Id].get('Y', 0)) != New_Y:
                                Changed = True
                if Changed:
                    self._Push_Undo()
                    for Each_Id, Position in Updates.items():
                        self._Nodes[Each_Id]['X'] = Position[0]
                        self._Nodes[Each_Id]['Y'] = Position[1]
                    self._Invalidate_Node_Edge_Routes(Updates.keys())
                    for Each_Id, Old_Node in Old_Nodes.items():
                        if Each_Id in self._Nodes and Old_Node != self._Nodes.get(Each_Id, {}):
                            self._Fire('Node_Move', ID=Each_Id, Node_Id=Each_Id, Node=deepcopy(self._Nodes.get(Each_Id, {})), Old_Node=Old_Node, New_Node=deepcopy(self._Nodes.get(Each_Id, {})))
                    self._Fire('Change')
            self._Drag_Node_Id = None
            self._Drag_Start = None
            self._Drag_Original = None
            self._Drag_Multi_Original = {}
            self._Drag_Ghost_X = None
            self._Drag_Ghost_Y = None
            self._Drag_Started = False
            self._Selection_Box_Start = None
            self._Selection_Box_Current = None
            self._Selection_Box_Started = False
            self._Drag_Mode = ''
            self._Pan_Start = None
            self._Pan_Original = None
            if self._Widget is not None and self._Widget.HasCapture():
                self._Widget.ReleaseMouse()
            if self._Widget is not None:
                self._Widget.Refresh()
            Event.Skip()
        except Exception:
            pass

    def _On_Mouse_Capture_Lost(self, Event=None):
        try:
            self._Connect_Start = None
            self._Connect_Point = None
            self._Move_Edge_Id = None
            self._Move_Edge_Snapshot = None
            self._Move_Did_Change = False
            self._Drag_Node_Id = None
            self._Drag_Start = None
            self._Drag_Original = None
            self._Drag_Multi_Original = {}
            self._Drag_Ghost_X = None
            self._Drag_Ghost_Y = None
            self._Drag_Started = False
            self._Selection_Box_Start = None
            self._Selection_Box_Current = None
            self._Selection_Box_Started = False
            self._Drag_Mode = ''
            self._Pan_Start = None
            self._Pan_Original = None
            if self._Widget is not None:
                self._Widget.Refresh()
            return True
        except Exception:
            return False

    def _On_Double_Click_Event(self, Event=None):
        try:
            Node_Id = self._Node_Hit(Event.GetX(), Event.GetY())
            Edge_Id = None if Node_Id is not None else self._Edge_Hit(Event.GetX(), Event.GetY())
            if Node_Id is not None:
                self._Fire('Node_Double_Click', ID=Node_Id, Node=deepcopy(self._Nodes[Node_Id]))
            elif Edge_Id is not None:
                Edge_Info = Edge_Id if isinstance(Edge_Id, (list, tuple)) else [Edge_Id, 'Body']
                Edge_Id = int(Edge_Info[0])
                self._Fire('Edge_Double_Click', ID=Edge_Id, Edge=deepcopy(self._Edges[Edge_Id]))
            else:
                self._Fire('Background_Double_Click')
            self._Fire('Double_Click')
        except Exception:
            pass

    def _On_Right_Click_Event(self, Event=None):
        try:
            Node_Id = self._Node_Hit(Event.GetX(), Event.GetY())
            Edge_Id = None if Node_Id is not None else self._Edge_Hit(Event.GetX(), Event.GetY())
            if Node_Id is not None:
                self._Fire('Node_Right_Click', ID=Node_Id, Node=deepcopy(self._Nodes[Node_Id]))
            elif Edge_Id is not None:
                Edge_Info = Edge_Id if isinstance(Edge_Id, (list, tuple)) else [Edge_Id, 'Body']
                Edge_Id = int(Edge_Info[0])
                self._Fire('Edge_Right_Click', ID=Edge_Id, Edge=deepcopy(self._Edges[Edge_Id]))
            else:
                self._Fire('Background_Right_Click')
            self._Fire('Right_Click')
        except Exception:
            pass

    def _On_Mouse_Wheel(self, Event=None):
        try:
            Rotation = _Wheel_Rotation(Event)
            if Rotation == 0:
                return False
            if Event is not None and Event.ControlDown():
                Steps = _Wheel_Amount(self, Event, Key='Font')
                if Steps:
                    self._Font_Zoom(Steps)
                return True
            Old_Zoom = float(self._Zoom)
            World_X, World_Y = self._World(Event.GetX(), Event.GetY())
            New_Zoom = self.Zoom_Set(self._Zoom * math.pow(float(self._Zoom_Step), Rotation))
            if float(New_Zoom) != Old_Zoom:
                self._Pan_X = float(Event.GetX()) - World_X * float(self._Zoom)
                self._Pan_Y = float(Event.GetY()) - World_Y * float(self._Zoom)
                if self._Widget is not None:
                    self._Widget.Refresh()
        except Exception:
            pass

    def _On_Key(self, Event=None):
        try:
            Key = Event.GetKeyCode()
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
            self._GUI.Error(f'{self._Type} -> _On_Key -> {E}')

    def Zoom(self):
        return self._Zoom

    def Get_Zoom(self):
        return self._Zoom

    def View_Size(self):
        try:
            if self._Widget is not None:
                Size = self._Widget.GetClientSize()
                return [Size.width, Size.height]
            return [self._Width, self._Height]
        except Exception:
            return [self._Width, self._Height]

    def Local_To_World(self, X=0, Y=0):
        return list(self._World(X, Y))

    def Viewport_To_World(self, Ratio_X=0.5, Ratio_Y=0.5):
        Size = self.View_Size()
        return list(self._World(float(Size[0]) * float(Ratio_X), float(Size[1]) * float(Ratio_Y)))

    def Drop_To_World(self, Data=None):
        try:
            if Data is None:
                return self.Viewport_To_World()
            if hasattr(Data, 'args'):
                Data = getattr(Data, 'args', {})
            elif not isinstance(Data, dict):
                Input = {}
                for Key in ['Drop_Target', 'Drop_X', 'Drop_Y', 'Drop_Ratio_X', 'Drop_Ratio_Y', 'X', 'Y', 'x', 'y', 'Destination_X', 'Destination_Y', 'Destination_Ratio_X', 'Destination_Ratio_Y']:
                    try:
                        Input[Key] = getattr(Data, Key)
                    except Exception:
                        pass
                Data = Input
            Target = Data.get('Drop_Target', None)
            if isinstance(Target, dict):
                Data = Target
            X = Data.get('Drop_X', Data.get('X', Data.get('x', Data.get('Destination_X', None))))
            Y = Data.get('Drop_Y', Data.get('Y', Data.get('y', Data.get('Destination_Y', None))))
            if X in [None, False, ''] or Y in [None, False, '']:
                Ratio_X = Data.get('Drop_Ratio_X', Data.get('Ratio_X', Data.get('Destination_Ratio_X', None)))
                Ratio_Y = Data.get('Drop_Ratio_Y', Data.get('Ratio_Y', Data.get('Destination_Ratio_Y', None)))
                if Ratio_X not in [None, False, ''] and Ratio_Y not in [None, False, '']:
                    return self.Viewport_To_World(Ratio_X, Ratio_Y)
                return None
            return self.Local_To_World(float(X), float(Y))
        except Exception:
            return None

    def Destination_To_World(self, Data=None):
        return self.Drop_To_World(Data)

    def Create(self):
        try:
            Base_Widget.Create(self)
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Create -> {E}')

    def Delete(self):
        try:
            self._Node_Tooltip_Cancel()
            return super().Delete()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete -> {E}')

    def Show(self):
        try:
            self._Display = True
            if self._Widget is None:
                self.Create()
            if self._Widget is not None:
                self._Widget.Show(True)
                self._Apply()
            if self._On_Show:
                self._On_Show()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Show -> {E}')

    def Hide(self):
        try:
            self._Node_Tooltip_Cancel()
            self._Display = False
            if self._Widget is not None:
                self._Widget.Show(False)
            if self._On_Hide:
                self._On_Hide()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Hide -> {E}')

    def Focus(self):
        try:
            if self._Widget is not None:
                self._Widget.SetFocus()
                return True
            return False
        except Exception:
            return False

    def Widget(self):
        return self._Widget

    def Body(self):
        return self._Widget

    def Config_Get(self, *Input):
        try:
            Return = {}
            if len(Input) == 0:
                for Each in self._Config:
                    Return[Each] = getattr(self, '_' + Each)
                return Return
            for Each in self._Config:
                if Each in Input:
                    Return[Each] = getattr(self, '_' + Each)
            return Return
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Get -> {E}')
            return {}

    def _First_Visible_Color(self, *Values):
        try:
            for Value in Values:
                if Value not in [None, False, '', 'transparent', 'transparency']:
                    return Value
            return None
        except Exception:
            return None

    def Config(self, **Input):
        try:
            if 'Node_Label_Mode' in Input and Input['Node_Label_Mode'] not in ('Both', 'Description'):
                raise ValueError('Node_Label_Mode must be Both or Description')
            if 'Node_Tooltip' in Input and type(Input['Node_Tooltip']) is not bool and not callable(Input['Node_Tooltip']):
                raise ValueError('Node_Tooltip must be a boolean or callable')
            if 'Port_Tooltip' in Input and type(Input['Port_Tooltip']) is not bool and not callable(Input['Port_Tooltip']):
                raise ValueError('Port_Tooltip must be a boolean or callable')
            if 'Node_Tooltip' in Input or 'Port_Tooltip' in Input or 'Node_Label_Mode' in Input:
                self._Node_Tooltip_Cancel()
            Input = self._Tooltip_Config(Input)
            Run = False
            Name_Changed = False
            for Each in self._Config:
                if Each in Input:
                    if Each == 'Name' and self._Name != Input[Each]:
                        Name_Changed = True
                    Value = Input[Each]
                    if str(Value).lower() in ['transparent', 'transparency']:
                        if Each == 'Background':
                            Value = False
                        else:
                            Value = '#000000'
                    setattr(self, '_' + Each, Value)
                    Run = True
            if 'Node_Background' in Input and 'Node_Fill' not in Input:
                self._Node_Fill = self._Node_Background
            if 'Node_Fill' in Input and 'Node_Background' not in Input:
                self._Node_Background = self._Node_Fill
            if 'Node_Border_Color' in Input and 'Node_Color' not in Input:
                self._Node_Color = self._Node_Border_Color
            if 'Node_Color' in Input and 'Node_Border_Color' not in Input:
                self._Node_Border_Color = self._Node_Color
            if 'Node_Border_Size' in Input and 'Node_Thickness' not in Input:
                self._Node_Thickness = self._Node_Border_Size
            if 'Node_Thickness' in Input and 'Node_Border_Size' not in Input:
                self._Node_Border_Size = self._Node_Thickness
            if 'Node_Title_Description_Gap' in Input and 'Node_Title_Gap' not in Input:
                self._Node_Title_Gap = self._Node_Title_Description_Gap
            if 'Node_Title_Gap' in Input and 'Node_Title_Description_Gap' not in Input:
                self._Node_Title_Description_Gap = self._Node_Title_Gap
            Shared_Node_Color = self._First_Visible_Color(Input.get('Node_Title_Color', None), Input.get('Node_Description_Color', None), Input.get('Node_Icon_Color', None), Input.get('Node_Foreground', None))
            if Shared_Node_Color is not None:
                if 'Node_Title_Color' not in Input:
                    self._Node_Title_Color = Shared_Node_Color
                if 'Node_Description_Color' not in Input:
                    self._Node_Description_Color = Shared_Node_Color
                if 'Node_Icon_Color' not in Input:
                    self._Node_Icon_Color = Shared_Node_Color
                if 'Node_Foreground' not in Input:
                    self._Node_Foreground = Shared_Node_Color
            if Name_Changed:
                self._Sync_Name()
            if Run:
                self._Clear_Edge_Route_Cache()
            if self._Initialized and Run:
                self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config -> {E}')
            return False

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

    def Pack(self, Classes=None, Style=None, Margin=None, Padding=None):
        try:
            self._Mode = 'Flow'
            self._Left = None
            self._Top = None
            self._Right = None
            self._Bottom = None
            if Margin is not None:
                self._Margin = Margin
            if Padding is not None:
                self._Padding = Padding
            self._Apply()
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Pack -> {E}')

    def Clear(self, Keep_History=False):
        try:
            if not Keep_History:
                self._Push_Undo()
            self._Nodes = {}
            self._Edges = {}
            self._Node_Id_Next = 1
            self._Edge_Id_Next = 1
            self._Selected_Node_Id = None
            self._Selected_Edge_Id = None
            self._Selected_Node_Ids = set()
            self._Selected_Edge_Ids = set()
            self._Clear_Edge_Route_Cache()
            if self._Widget is not None:
                self._Widget.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Clear -> {E}')
            return False

    def Add_Node(self, X=100, Y=100, Width=None, Height=None, Color=None, Fill=None, Foreground=None, Title='', Description='', Type='', Path=None, Ports=None, Port_Counts=None, Port_Connections=None, Port_Names=None, Port_Colors=None, Port_Roles=None, Value=None, ID=None, Push=True, Fire=True, Locks=None, Move_Locked=None, Copy_Locked=None, Delete_Locked=None, Background=None, Border_Color=None, Title_Color=None, Description_Color=None, Icon_Color=None, Border_Size=None, Title_Gap=None, Title_Description_Gap=None, Text_Line_Gap=None, Anchor=None):
        try:
            if Push:
                self._Push_Undo()
            Node_Id = int(ID) if ID is not None else int(self._Node_Id_Next)
            self._Node_Id_Next = max(int(self._Node_Id_Next), Node_Id + 1)
            Node_Locks = self._Normalize_Node_Locks(Locks)
            if Move_Locked is not None:
                Node_Locks['Move'] = self._Normalize_Node_Locks({'Move': Move_Locked}).get('Move', False)
            if Copy_Locked is not None:
                Node_Locks['Copy'] = self._Normalize_Node_Locks({'Copy': Copy_Locked}).get('Copy', False)
            if Delete_Locked is not None:
                Node_Locks['Delete'] = self._Normalize_Node_Locks({'Delete': Delete_Locked}).get('Delete', False)
            Background_Value = Background if Background is not None else Fill if Fill is not None else self._Node_Fill
            Border_Value = Border_Color if Border_Color is not None else Color if Color is not None else self._Node_Border_Color
            Foreground_Value = self._First_Visible_Color(Title_Color, Description_Color, Icon_Color, Foreground, self._Node_Foreground)
            Border_Size_Value = Border_Size if Border_Size is not None else self._Node_Border_Size
            Anchor_Value = self._Normalize_Anchor(Anchor)
            Node = {'ID': Node_Id, 'X': self._Snap(float(X)), 'Y': self._Snap(float(Y)), 'Anchor': Anchor_Value, 'Width': float(Width if Width is not None else self._Node_Width), 'Height': float(Height if Height is not None else self._Node_Height), 'Background': Background_Value, 'Border_Color': Border_Value, 'Title_Color': Title_Color if Title_Color is not None else Foreground_Value, 'Description_Color': Description_Color if Description_Color is not None else Foreground_Value, 'Icon_Color': Icon_Color if Icon_Color is not None else Foreground_Value, 'Border_Size': Border_Size_Value, 'Color': Border_Value, 'Fill': Background_Value, 'Foreground': Foreground_Value, 'Title': str(Title), 'Description': str(Description), 'Type': str(Type), 'Path': deepcopy(Path), 'Ports': self._Normalize_Ports(Ports), 'Port_Counts': self._Normalize_Port_Counts(Port_Counts), 'Port_Connections': self._Normalize_Port_Connections(Port_Connections), 'Port_Names': deepcopy(Port_Names or {}), 'Port_Colors': self._Normalize_Port_Colors(Port_Colors or {}), 'Port_Roles': self._Normalize_Port_Roles(Port_Roles or {}), 'Value': deepcopy(Value), 'Visible': True, 'Locked': False, 'Disabled': False, 'Locks': Node_Locks, 'Move_Locked': Move_Locked, 'Copy_Locked': Copy_Locked, 'Delete_Locked': Delete_Locked, 'Radius': self._Node_Radius, 'Thickness': Border_Size_Value, 'Title_Size': self._Node_Title_Size, 'Text_Size': self._Node_Text_Size, 'Icon_Size': self._Node_Icon_Size, 'Icon_Gap': self._Node_Icon_Gap, 'Content_Padding': self._Node_Content_Padding, 'Title_Gap': self._Node_Title_Gap if Title_Gap is None else Title_Gap, 'Title_Description_Gap': getattr(self, '_Node_Title_Description_Gap', self._Node_Title_Gap) if Title_Description_Gap is None else Title_Description_Gap, 'Text_Line_Gap': self._Node_Text_Line_Gap if Text_Line_Gap is None else Text_Line_Gap, 'Port_Label_Size': self._Port_Label_Size, 'Port_Label_Margin': self._Port_Label_Margin}
            self._Nodes[Node_Id] = Node
            self._Clear_Edge_Route_Cache()
            self._Selected_Node_Id = Node_Id
            self._Selected_Edge_Id = None
            self._Selected_Node_Ids = set([Node_Id])
            self._Selected_Edge_Ids = set()
            self._Refresh_Widget()
            if Fire:
                self._Fire('Node_Add', ID=Node_Id, Node_Id=Node_Id, Node=deepcopy(Node), New_Node=deepcopy(Node))
                self._Fire('Change')
            return Node_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Node -> {E}')

    def Add_Edge(self, From_Node=None, From_Side='Right', To_Node=None, To_Side='Left', From_Index=0, To_Index=0, Color=None, Thickness=None, Value=None, ID=None, Push=True, Fire=True):
        try:
            Info = self._Connection_Info(From_Node, From_Side, From_Index, To_Node, To_Side, To_Index)
            if not bool(Info.get('Valid', False)):
                if Fire:
                    self._Fire_Connection_Error(Info)
                return None
            if Push:
                self._Push_Undo()
            Edge_Id = int(ID) if ID is not None else int(self._Edge_Id_Next)
            self._Edge_Id_Next = max(int(self._Edge_Id_Next), Edge_Id + 1)
            Auto_Color = Color is None
            Edge_Color = self._Output_Port_Color(From_Node, From_Side, From_Index) if Auto_Color else Color
            Edge = {'ID': Edge_Id, 'From_Node': int(From_Node), 'From_Side': str(From_Side), 'From_Index': int(From_Index), 'To_Node': int(To_Node), 'To_Side': str(To_Side), 'To_Index': int(To_Index), 'Color': Edge_Color, 'Auto_Color': Auto_Color, 'Thickness': float(Thickness if Thickness is not None else self._Edge_Thickness), 'Value': deepcopy(Value), 'Visible': True, 'Locked': False, 'Disabled': False}
            self._Edges[Edge_Id] = Edge
            self._Invalidate_Edge_Route_Cache(Edge_Id)
            self._Selected_Edge_Id = Edge_Id
            self._Selected_Node_Id = None
            self._Selected_Edge_Ids = set([Edge_Id])
            self._Selected_Node_Ids = set()
            self._Refresh_Widget()
            if Fire:
                self._Fire('Edge_Add', ID=Edge_Id, Edge_Id=Edge_Id, Edge=deepcopy(Edge), New_Edge=deepcopy(Edge))
                self._Fire('Change')
            return Edge_Id
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Add_Edge -> {E}')

    def Config_Node(self, ID=None, **Input):
        try:
            if ID is None:
                ID = self._Selected_Node_Id
            ID = int(ID)
            if ID not in self._Nodes:
                return False
            self._Push_Undo()
            Old_Node = self.Get_Node(ID)
            Move_Only = len(Input) > 0 and all([Key in ['X', 'Y'] for Key in Input.keys()])
            for Key, Value in Input.items():
                if Key == 'Ports':
                    self._Nodes[ID]['Ports'] = self._Normalize_Ports(Value)
                elif Key in ['Port_Counts', 'PortCounts']:
                    self._Nodes[ID]['Port_Counts'] = self._Normalize_Port_Counts(Value)
                elif Key in ['Port_Connections', 'PortConnections']:
                    self._Nodes[ID]['Port_Connections'] = self._Normalize_Port_Connections(Value)
                elif Key in ['Port_Roles', 'PortRoles']:
                    self._Nodes[ID]['Port_Roles'] = self._Normalize_Port_Roles(Value)
                elif Key in ['Port_Colors', 'PortColors']:
                    self._Nodes[ID]['Port_Colors'] = self._Normalize_Port_Colors(Value or {})
                elif Key in ['Port_Names', 'PortNames']:
                    self._Nodes[ID]['Port_Names'] = deepcopy(Value or {})
                elif Key in ['Locks', 'Node_Locks', 'NodeLocks']:
                    self._Nodes[ID]['Locks'] = self._Normalize_Node_Locks(Value, self._Nodes[ID].get('Locked', None))
                elif Key in ['Move_Locked', 'MoveLocked']:
                    Locks = self._Normalize_Node_Locks(self._Nodes[ID].get('Locks', None), self._Nodes[ID].get('Locked', None))
                    Locks['Move'] = self._Normalize_Node_Locks({'Move': Value}).get('Move', False)
                    self._Nodes[ID]['Locks'] = Locks
                elif Key in ['Copy_Locked', 'CopyLocked']:
                    Locks = self._Normalize_Node_Locks(self._Nodes[ID].get('Locks', None), self._Nodes[ID].get('Locked', None))
                    Locks['Copy'] = self._Normalize_Node_Locks({'Copy': Value}).get('Copy', False)
                    self._Nodes[ID]['Locks'] = Locks
                elif Key in ['Delete_Locked', 'DeleteLocked']:
                    Locks = self._Normalize_Node_Locks(self._Nodes[ID].get('Locks', None), self._Nodes[ID].get('Locked', None))
                    Locks['Delete'] = self._Normalize_Node_Locks({'Delete': Value}).get('Delete', False)
                    self._Nodes[ID]['Locks'] = Locks
                elif Key in ['Anchor', 'Node_Anchor']:
                    self._Nodes[ID]['Anchor'] = self._Normalize_Anchor(Value)
                elif Key in ['X', 'Y']:
                    self._Nodes[ID][Key] = self._Snap(float(Value))
                else:
                    self._Nodes[ID][Key] = deepcopy(Value)
            for Edge in self._Edges.values():
                if bool(Edge.get('Auto_Color', False)) and int(Edge.get('From_Node')) == ID:
                    Edge['Color'] = self._Output_Port_Color(Edge.get('From_Node'), Edge.get('From_Side'), Edge.get('From_Index'))
            if Move_Only:
                self._Invalidate_Node_Edge_Routes([ID])
            else:
                self._Clear_Edge_Route_Cache()
            self._Refresh_Widget()
            self._Fire('Node_Change', ID=ID, Node_Id=ID, Node=self.Get_Node(ID), Old_Node=Old_Node, New_Node=self.Get_Node(ID))
            self._Fire('Change')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Node -> {E}')

    def Config_Edge(self, ID=None, **Input):
        try:
            if ID is None:
                ID = self._Selected_Edge_Id
            ID = int(ID)
            if ID not in self._Edges:
                return False
            self._Push_Undo()
            self._Edges[ID].update(Input)
            if bool(self._Edges[ID].get('Auto_Color', False)):
                self._Edges[ID]['Color'] = self._Output_Port_Color(self._Edges[ID].get('From_Node'), self._Edges[ID].get('From_Side'), self._Edges[ID].get('From_Index'))
            self._Invalidate_Edge_Route_Cache(ID)
            if self._Widget is not None:
                self._Widget.Refresh()
            self._Fire('Edge_Change', ID=ID, Edge_Id=ID, Edge=deepcopy(self._Edges[ID]))
            self._Fire('Change')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Edge -> {E}')

    def Config_Port(self, Node_Id=None, Side='Right', Index=0, Color=None, Name=None, Connections=None, Connection_Limit=None):
        try:
            if Node_Id is None:
                Node_Id = self._Selected_Node_Id
            Node_Id = int(Node_Id)
            if Node_Id not in self._Nodes:
                return False
            Side = str(Side)
            Index = int(Index)
            self._Push_Undo()
            Node = self._Nodes[Node_Id]
            if 'Port_Colors' not in Node or not isinstance(Node.get('Port_Colors'), dict):
                Node['Port_Colors'] = {}
            if 'Port_Names' not in Node or not isinstance(Node.get('Port_Names'), dict):
                Node['Port_Names'] = {}
            if 'Port_Connections' not in Node or not isinstance(Node.get('Port_Connections'), dict):
                Node['Port_Connections'] = self._Normalize_Port_Connections(Node.get('Port_Connections', Node.get('PortConnections', None)))
            Key = f'{Side}:{Index}'
            if Color is not None:
                Node['Port_Colors'][Key] = Color
            if Name is not None:
                Node['Port_Names'][Key] = str(Name)
            if Connections is not None or Connection_Limit is not None:
                Value = Connections if Connections is not None else Connection_Limit
                Node['Port_Connections'][Key] = max(0, int(Value))
            for Edge in self._Edges.values():
                if bool(Edge.get('Auto_Color', False)) and int(Edge.get('From_Node')) == Node_Id and str(Edge.get('From_Side')) == Side and int(Edge.get('From_Index')) == Index:
                    Edge['Color'] = self._Output_Port_Color(Node_Id, Side, Index)
            self._Clear_Edge_Route_Cache()
            if self._Widget is not None:
                self._Widget.Refresh()
            self._Fire('Node_Change', Node_Id=Node_Id, Node=self.Get_Node(Node_Id))
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Config_Port -> {E}')

    def Get_Node(self, ID):
        try:
            Node = self._Nodes.get(int(ID), None)
            return None if Node is None else deepcopy(Node)
        except Exception:
            return None

    def Get_Edge(self, ID):
        try:
            Edge = self._Edges.get(int(ID), None)
            return None if Edge is None else deepcopy(Edge)
        except Exception:
            return None

    def Nodes(self):
        try:
            return {str(Key): self.Get_Node(Key) for Key in sorted(list(self._Nodes.keys()))}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Nodes -> {E}')
            return {}

    def Edges(self):
        try:
            return {str(Key): self.Get_Edge(Key) for Key in sorted(list(self._Edges.keys()))}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Edges -> {E}')
            return {}

    def Selected(self):
        try:
            return self._Selection_Fire_Data()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Selected -> {E}')
            return {'Kind': 'None', 'ID': None, 'Data': None}

    def Select_Node(self, ID=None, Fire=True, Add=False, Toggle=False):
        try:
            ID = int(ID if ID is not None else -1)
            if ID not in self._Nodes:
                return False
            Nodes = self._Selected_Node_Set()
            Edges = self._Selected_Edge_Set()
            if Toggle and ID in self._Selected_Node_Ids:
                Nodes.discard(ID)
            else:
                if Toggle or Add:
                    Nodes.add(ID)
                else:
                    Nodes = set([ID])
                    Edges = set()
            self._Selected_Node_Ids = Nodes
            self._Selected_Edge_Ids = Edges
            self._Selected_Node_Id = ID if ID in Nodes else (sorted(Nodes)[-1] if len(Nodes) > 0 else None)
            self._Selected_Edge_Id = sorted(Edges)[-1] if len(Edges) > 0 else None
            if self._Widget is not None:
                self._Widget.Refresh()
            if Fire:
                self._Fire('Select', Selection=self.Selected())
            return self.Get_Node(ID)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Select_Node -> {E}')
            return None

    def Select_Edge(self, ID=None, Fire=True, Add=False, Toggle=False):
        try:
            ID = int(ID if ID is not None else -1)
            if ID not in self._Edges:
                return False
            Nodes = self._Selected_Node_Set()
            Edges = self._Selected_Edge_Set()
            if Toggle and ID in self._Selected_Edge_Ids:
                Edges.discard(ID)
            else:
                if Toggle or Add:
                    Edges.add(ID)
                else:
                    Edges = set([ID])
                    Nodes = set()
            self._Selected_Node_Ids = Nodes
            self._Selected_Edge_Ids = Edges
            self._Selected_Node_Id = sorted(Nodes)[-1] if len(Nodes) > 0 else None
            self._Selected_Edge_Id = ID if ID in Edges else (sorted(Edges)[-1] if len(Edges) > 0 else None)
            if self._Widget is not None:
                self._Widget.Refresh()
            if Fire:
                self._Fire('Select', Selection=self.Selected())
            return self.Get_Edge(ID)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Select_Edge -> {E}')
            return None

    def Deselect(self):
        try:
            self._Selected_Node_Id = None
            self._Selected_Edge_Id = None
            self._Selected_Node_Ids = set()
            self._Selected_Edge_Ids = set()
            if self._Widget is not None:
                self._Widget.Refresh()
            self._Fire('Select', Selection=self.Selected())
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Deselect -> {E}')
            return False

    def Remove_Node(self, ID=None, Push=True, Fire=True):
        try:
            if ID == 'all':
                return self.Clear()
            ID = int(ID if ID is not None else (self._Selected_Node_Id if self._Selected_Node_Id is not None else -1))
            if ID not in self._Nodes:
                return False
            if self._Node_Lock_Value(self._Nodes[ID], 'Delete'):
                return False
            if Push:
                self._Push_Undo()
            Node = self.Get_Node(ID)
            Removed_Edges = []
            for Edge_Id in list(self._Edges):
                Edge = self._Edges[Edge_Id]
                if Edge.get('From_Node') == ID or Edge.get('To_Node') == ID:
                    Removed_Edges.append(Edge_Id)
                    self._Edges.pop(Edge_Id, None)
            self._Nodes.pop(ID, None)
            self._Selected_Node_Ids.discard(ID)
            if self._Selected_Node_Id == ID:
                self._Selected_Node_Id = None
            for Edge_Id in Removed_Edges:
                self._Selected_Edge_Ids.discard(Edge_Id)
            if self._Selected_Edge_Id in Removed_Edges:
                self._Selected_Edge_Id = None
            self._Clear_Edge_Route_Cache()
            if self._Widget is not None:
                self._Widget.Refresh()
            if Fire:
                self._Fire('Node_Delete', ID=ID, Node_Id=ID, Old_Node=deepcopy(Node), Node=deepcopy(Node))
                self._Fire('Change')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove_Node -> {E}')
            return False

    def Remove_Edge(self, ID=None, Push=True, Fire=True):
        try:
            if ID == 'all':
                if Push:
                    self._Push_Undo()
                self._Edges = {}
                self._Selected_Edge_Id = None
                self._Selected_Edge_Ids = set()
                self._Clear_Edge_Route_Cache()
                if self._Widget is not None:
                    self._Widget.Refresh()
                if Fire:
                    self._Fire('Change')
                return True
            ID = int(ID if ID is not None else (self._Selected_Edge_Id if self._Selected_Edge_Id is not None else -1))
            if ID not in self._Edges:
                return False
            if Push:
                self._Push_Undo()
            Edge = self.Get_Edge(ID)
            self._Edges.pop(ID, None)
            self._Selected_Edge_Ids.discard(ID)
            if self._Selected_Edge_Id == ID:
                self._Selected_Edge_Id = None
            self._Invalidate_Edge_Route_Cache(ID)
            if self._Widget is not None:
                self._Widget.Refresh()
            if Fire:
                self._Fire('Edge_Delete', ID=ID, Edge_Id=ID, Old_Edge=deepcopy(Edge), Edge=deepcopy(Edge))
                self._Fire('Change')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Remove_Edge -> {E}')
            return False

    def Delete_Selected(self):
        try:
            Nodes = sorted(list(self._Selected_Node_Ids))
            Edges = sorted(list(self._Selected_Edge_Ids))
            if len(Nodes) <= 0 and len(Edges) <= 0:
                return False
            for ID in Nodes:
                if ID in self._Nodes and self._Node_Lock_Value(self._Nodes[ID], 'Delete'):
                    return False
            self._Push_Undo()
            Edge_Set = set(Edges)
            for Edge_Id, Edge in list(self._Edges.items()):
                try:
                    if int(Edge.get('From_Node')) in Nodes or int(Edge.get('To_Node')) in Nodes:
                        Edge_Set.add(int(Edge_Id))
                except Exception:
                    pass
            Join_Records = self._Delete_Join_Records(Nodes, Edge_Set)
            Old_Edges = {Edge_Id: self.Get_Edge(Edge_Id) for Edge_Id in Edge_Set if Edge_Id in self._Edges}
            Old_Nodes = {Node_Id: self.Get_Node(Node_Id) for Node_Id in Nodes if Node_Id in self._Nodes}
            for Edge_Id in Edge_Set:
                self._Edges.pop(int(Edge_Id), None)
            for Node_Id in Nodes:
                self._Nodes.pop(int(Node_Id), None)
            self._Apply_Join_Records(Join_Records)
            self._Selected_Node_Id = None
            self._Selected_Edge_Id = None
            self._Selected_Node_Ids = set()
            self._Selected_Edge_Ids = set()
            self._Clear_Edge_Route_Cache()
            if self._Widget is not None:
                self._Widget.Refresh()
            for Edge_Id, Old_Edge in Old_Edges.items():
                self._Fire('Edge_Delete', Edge_Id=Edge_Id, Old_Edge=Old_Edge, Edge=Old_Edge)
            for Node_Id, Old_Node in Old_Nodes.items():
                self._Fire('Node_Delete', Node_Id=Node_Id, Old_Node=Old_Node, Node=Old_Node)
            self._Fire('Select', Selection=self.Selected())
            self._Fire('Change')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Delete_Selected -> {E}')
            return False

    def Copy(self):
        try:
            Selected = self.Selected()
            if Selected.get('Kind') == 'None':
                return None
            if Selected.get('Kind') == 'Node':
                Node = Selected.get('Data', {})
                if self._Node_Lock_Value(Node, 'Copy'):
                    return None
                Node_Id = int(Selected.get('Node_Id', Selected.get('ID')))
                Data = {'Kind': 'Node', 'ID': Node_Id, 'Node_Id': Node_Id, 'Data': self.Get_Node(Node_Id), 'Node': self.Get_Node(Node_Id), 'Nodes': {str(Node_Id): self.Get_Node(Node_Id)}, 'Edges': {}}
            elif Selected.get('Kind') == 'Edge':
                Edge_Id = int(Selected.get('Edge_Id', Selected.get('ID')))
                Data = {'Kind': 'Edge', 'ID': Edge_Id, 'Edge_Id': Edge_Id, 'Data': self.Get_Edge(Edge_Id), 'Edge': self.Get_Edge(Edge_Id), 'Nodes': {}, 'Edges': {str(Edge_Id): self.Get_Edge(Edge_Id)}}
            else:
                Node_Ids = set([int(Each) for Each in Selected.get('Node_Ids', Selected.get('Nodes', [])) if int(Each) in self._Nodes and not self._Node_Lock_Value(self._Nodes[int(Each)], 'Copy')])
                Edge_Ids = set([int(Each) for Each in Selected.get('Edge_Ids', Selected.get('Edges', [])) if int(Each) in self._Edges])
                for Edge_Id, Edge in self._Edges.items():
                    try:
                        if int(Edge.get('From_Node')) in Node_Ids and int(Edge.get('To_Node')) in Node_Ids:
                            Edge_Ids.add(int(Edge_Id))
                    except Exception:
                        pass
                Data = {'Kind': 'Multi', 'ID': None, 'Node_Ids': sorted(Node_Ids), 'Edge_Ids': sorted(Edge_Ids), 'Nodes': {str(Node_Id): self.Get_Node(Node_Id) for Node_Id in sorted(Node_Ids)}, 'Edges': {str(Edge_Id): self.Get_Edge(Edge_Id) for Edge_Id in sorted(Edge_Ids)}}
                Data['Data'] = {'Nodes': deepcopy(Data['Nodes']), 'Edges': deepcopy(Data['Edges'])}
            self._Copy_Buffer = deepcopy(Data)
            self._Fire('Copy', Data=deepcopy(Data))
            return deepcopy(Data)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Copy -> {E}')
            return None

    def Cut(self):
        try:
            Data = self.Copy()
            if Data is None:
                return None
            if not self.Delete_Selected():
                return None
            self._Fire('Cut', Data=deepcopy(Data))
            return Data
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Cut -> {E}')
            return None

    def Paste(self, Offset_X=30, Offset_Y=30):
        try:
            if not self._Copy_Buffer:
                return None
            Buffer = deepcopy(self._Copy_Buffer)
            Target_Node_Id = self._Paste_Target_Node_Id()
            Existing_Node_Set = set([int(Node_Id) for Node_Id in self._Nodes.keys()])
            Kind = Buffer.get('Kind', 'Multi' if 'Nodes' in Buffer else 'None')
            if Kind == 'Node':
                Node = deepcopy(Buffer.get('Data', Buffer.get('Node', {})))
                if not isinstance(Node, dict):
                    return None
                Node_Id = self.Add_Node(X=float(Node.get('X', 100)) + float(Offset_X), Y=float(Node.get('Y', 100)) + float(Offset_Y), Width=Node.get('Width', self._Node_Width), Height=Node.get('Height', self._Node_Height), Color=Node.get('Color', None), Fill=Node.get('Fill', None), Foreground=Node.get('Foreground', None), Title=Node.get('Title', ''), Description=Node.get('Description', ''), Type=Node.get('Type', ''), Path=Node.get('Path', None), Ports=Node.get('Ports', None), Port_Counts=Node.get('Port_Counts', Node.get('PortCounts', None)), Port_Connections=Node.get('Port_Connections', Node.get('PortConnections', None)), Port_Names=Node.get('Port_Names', Node.get('PortNames', None)), Port_Colors=Node.get('Port_Colors', Node.get('PortColors', None)), Port_Roles=Node.get('Port_Roles', Node.get('PortRoles', None)), Value=Node.get('Value', None), Locks=Node.get('Locks', None), Background=Node.get('Background', None), Border_Color=Node.get('Border_Color', None), Title_Color=Node.get('Title_Color', None), Description_Color=Node.get('Description_Color', None), Icon_Color=Node.get('Icon_Color', None), Border_Size=Node.get('Border_Size', None), Anchor=Node.get('Anchor', self._Node_Anchor))
                if Node_Id is None:
                    return None
                for Key, Value in Node.items():
                    if Node_Id in self._Nodes and Key not in ['ID', 'X', 'Y', 'Width', 'Height', 'Color', 'Fill', 'Foreground', 'Title', 'Description', 'Type', 'Ports', 'Port_Counts', 'Port_Connections', 'Port_Names', 'Port_Colors', 'Port_Roles', 'Value', 'Locks']:
                        self._Nodes[Node_Id][Key] = deepcopy(Value)
                if Target_Node_Id is None:
                    self._Paste_Free_Clearance([Node_Id], Existing_Node_Set)
                else:
                    self._Paste_Insert_Under_Target(Target_Node_Id, [Node_Id], [])
                self.Select_Node(Node_Id)
                Result = self.Selected()
                self._Fire('Paste', Data=Result)
                return Result
            if Kind == 'Edge':
                Edge = deepcopy(Buffer.get('Data', Buffer.get('Edge', {})))
                if not isinstance(Edge, dict):
                    return None
                Edge_Id = self.Add_Edge(From_Node=Edge.get('From_Node'), From_Side=Edge.get('From_Side', 'Right'), From_Index=Edge.get('From_Index', 0), To_Node=Edge.get('To_Node'), To_Side=Edge.get('To_Side', 'Left'), To_Index=Edge.get('To_Index', 0), Color=None if bool(Edge.get('Auto_Color', False)) else Edge.get('Color', self._Edge_Color), Thickness=Edge.get('Thickness', self._Edge_Thickness), Value=Edge.get('Value', None))
                if Edge_Id is None:
                    return None
                self.Select_Edge(Edge_Id)
                Result = self.Selected()
                self._Fire('Paste', Data=Result)
                return Result
            self._Push_Undo()
            Old_Refresh_Suspended = bool(getattr(self, '_Refresh_Suspended', False))
            Old_History_Suspended = bool(getattr(self, '_History_Suspended', False))
            self._Refresh_Suspended = True
            self._History_Suspended = True
            try:
                ID_Map = {}
                New_Nodes = []
                New_Edges = []
                self._Selected_Node_Id = None
                self._Selected_Edge_Id = None
                self._Selected_Node_Ids = set()
                self._Selected_Edge_Ids = set()
                for Old_Id, Node in Buffer.get('Nodes', {}).items():
                    Node = deepcopy(Node)
                    Node_Id = self.Add_Node(X=float(Node.get('X', 100)) + float(Offset_X), Y=float(Node.get('Y', 100)) + float(Offset_Y), Width=Node.get('Width', self._Node_Width), Height=Node.get('Height', self._Node_Height), Color=Node.get('Color', None), Fill=Node.get('Fill', None), Foreground=Node.get('Foreground', None), Title=Node.get('Title', ''), Description=Node.get('Description', ''), Type=Node.get('Type', ''), Path=Node.get('Path', None), Ports=Node.get('Ports', None), Port_Counts=Node.get('Port_Counts', Node.get('PortCounts', None)), Port_Connections=Node.get('Port_Connections', Node.get('PortConnections', None)), Port_Names=Node.get('Port_Names', Node.get('PortNames', None)), Port_Colors=Node.get('Port_Colors', Node.get('PortColors', None)), Port_Roles=Node.get('Port_Roles', Node.get('PortRoles', None)), Value=Node.get('Value', None), Locks=Node.get('Locks', None), Background=Node.get('Background', None), Border_Color=Node.get('Border_Color', None), Title_Color=Node.get('Title_Color', None), Description_Color=Node.get('Description_Color', None), Icon_Color=Node.get('Icon_Color', None), Border_Size=Node.get('Border_Size', None), Anchor=Node.get('Anchor', self._Node_Anchor), Push=False, Fire=False)
                    if Node_Id is not None:
                        ID_Map[int(Old_Id)] = int(Node_Id)
                        New_Nodes.append(int(Node_Id))
                        for Key, Value in Node.items():
                            if Key not in ['ID', 'X', 'Y', 'Width', 'Height', 'Color', 'Fill', 'Foreground', 'Title', 'Description', 'Type', 'Ports', 'Port_Counts', 'Port_Connections', 'Port_Names', 'Port_Colors', 'Port_Roles', 'Value', 'Locks'] and int(Node_Id) in self._Nodes:
                                self._Nodes[int(Node_Id)][Key] = deepcopy(Value)
                for Old_Id, Edge in Buffer.get('Edges', {}).items():
                    Edge = deepcopy(Edge)
                    From_Node = int(Edge.get('From_Node', -1))
                    To_Node = int(Edge.get('To_Node', -1))
                    if From_Node in ID_Map and To_Node in ID_Map:
                        Edge = deepcopy(Edge)
                        Edge_Id = self.Add_Edge(From_Node=ID_Map[From_Node], From_Side=Edge.get('From_Side', 'Right'), From_Index=Edge.get('From_Index', 0), To_Node=ID_Map[To_Node], To_Side=Edge.get('To_Side', 'Left'), To_Index=Edge.get('To_Index', 0), Color=None if bool(Edge.get('Auto_Color', False)) else Edge.get('Color', self._Edge_Color), Thickness=Edge.get('Thickness', self._Edge_Thickness), Value=Edge.get('Value', None), Push=False, Fire=False)
                        if Edge_Id is not None:
                            New_Edges.append(int(Edge_Id))
                if Target_Node_Id is None:
                    self._Paste_Free_Clearance(New_Nodes, Existing_Node_Set)
                else:
                    self._Paste_Insert_Under_Target(Target_Node_Id, New_Nodes, New_Edges)
                self._Selected_Node_Ids = set(New_Nodes)
                self._Selected_Edge_Ids = set(New_Edges)
                self._Selected_Node_Id = New_Nodes[-1] if len(New_Nodes) > 0 else None
                self._Selected_Edge_Id = New_Edges[-1] if len(New_Edges) > 0 else None
                Result = self.Selected()
                self._Fire('Paste', Data=Result)
                self._Fire('Change')
            finally:
                self._Refresh_Suspended = Old_Refresh_Suspended
                self._History_Suspended = Old_History_Suspended
            self._Clear_Edge_Route_Cache()
            self._Refresh_Widget()
            return Result
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Paste -> {E}')
            return None

    def History_Clear(self):
        self._Undo_Stack = []
        self._Redo_Stack = []
        return True

    def Clear_History(self):
        return self.History_Clear()

    def Undo_Redo_Clear(self):
        return self.History_Clear()

    def Undo(self):
        try:
            if not self._Undo_Stack:
                return False
            self._Redo_Stack.append(self.Export(False))
            Data = self._Undo_Stack.pop()
            self._Import_State(Data)
            self._Fire('Undo')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Undo -> {E}')
            return False

    def Redo(self):
        try:
            if not self._Redo_Stack:
                return False
            self._Undo_Stack.append(self.Export(False))
            Data = self._Redo_Stack.pop()
            self._Import_State(Data)
            self._Fire('Redo')
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Redo -> {E}')
            return False

    def Export(self, Fire=True):
        Data = {'Type': self._Type, 'Version': 1, 'Node_Id_Next': int(self._Node_Id_Next), 'Edge_Id_Next': int(self._Edge_Id_Next), 'Selected_Node_Id': self._Selected_Node_Id, 'Selected_Edge_Id': self._Selected_Edge_Id, 'Canvas_Width': self._Canvas_Width, 'Canvas_Height': self._Canvas_Height, 'Zoom': self._Zoom, 'Nodes': self.Nodes(), 'Edges': self.Edges()}
        if Fire:
            self._Fire('Export', Data=deepcopy(Data))
        return Data

    def _Import_State(self, Data):
        try:
            Nodes = {}
            for Key, Value in dict(Data.get('Nodes', {}) or {}).items():
                try:
                    Item = deepcopy(Value)
                    Node_Id = int(Item.get('ID', Key)) if isinstance(Item, dict) else int(Key)
                    if not isinstance(Item, dict):
                        continue
                    Item['ID'] = Node_Id
                    Item['Ports'] = self._Normalize_Ports(Item.get('Ports', None))
                    Item['Port_Counts'] = self._Normalize_Port_Counts(Item.get('Port_Counts', Item.get('PortCounts', None)))
                    Item['Port_Connections'] = self._Normalize_Port_Connections(Item.get('Port_Connections', Item.get('PortConnections', None)))
                    Item['Port_Names'] = deepcopy(Item.get('Port_Names', Item.get('PortNames', {})) or {})
                    Item['Port_Colors'] = self._Normalize_Port_Colors(Item.get('Port_Colors', Item.get('PortColors', {})))
                    Item['Port_Roles'] = self._Normalize_Port_Roles(Item.get('Port_Roles', Item.get('PortRoles', {})))
                    Item['Locks'] = self._Normalize_Node_Locks(Item.get('Locks', None), Item.get('Locked', None))
                    Item['Anchor'] = self._Normalize_Anchor(Item.get('Anchor', self._Node_Anchor))
                    Background_Value = Item.get('Background', Item.get('Fill', self._Node_Fill))
                    Border_Value = Item.get('Border_Color', Item.get('Color', self._Node_Border_Color))
                    Foreground_Value = self._First_Visible_Color(Item.get('Title_Color', None), Item.get('Description_Color', None), Item.get('Icon_Color', None), Item.get('Foreground', None), self._Node_Foreground)
                    Border_Size_Value = Item.get('Border_Size', Item.get('Thickness', self._Node_Border_Size))
                    Item['Background'] = Background_Value
                    Item['Fill'] = Background_Value
                    Item['Border_Color'] = Border_Value
                    Item['Color'] = Border_Value
                    Item['Title_Color'] = Item.get('Title_Color', Foreground_Value)
                    Item['Description_Color'] = Item.get('Description_Color', Foreground_Value)
                    Item['Icon_Color'] = Item.get('Icon_Color', Foreground_Value)
                    Item['Foreground'] = Item.get('Foreground', Foreground_Value)
                    Item['Border_Size'] = Border_Size_Value
                    Item['Thickness'] = Border_Size_Value
                    Nodes[Node_Id] = Item
                except Exception:
                    pass
            Edges = {}
            for Key, Value in dict(Data.get('Edges', {}) or {}).items():
                try:
                    Item = deepcopy(Value)
                    Edge_Id = int(Item.get('ID', Key)) if isinstance(Item, dict) else int(Key)
                    if not isinstance(Item, dict):
                        continue
                    Item['ID'] = Edge_Id
                    Item['From_Node'] = int(Item.get('From_Node', Item.get('FromID')))
                    Item['To_Node'] = int(Item.get('To_Node', Item.get('ToID')))
                    Item['From_Side'] = str(Item.get('From_Side', Item.get('FromSide', 'Right')))
                    Item['To_Side'] = str(Item.get('To_Side', Item.get('ToSide', 'Left')))
                    Item['From_Index'] = int(Item.get('From_Index', Item.get('FromIndex', 0)))
                    Item['To_Index'] = int(Item.get('To_Index', Item.get('ToIndex', 0)))
                    Edges[Edge_Id] = Item
                except Exception:
                    pass
            self._Nodes = Nodes
            self._Edges = Edges
            self._Node_Id_Next = int(Data.get('Node_Id_Next', max([0] + [int(ID) for ID in self._Nodes]) + 1))
            self._Edge_Id_Next = int(Data.get('Edge_Id_Next', max([0] + [int(ID) for ID in self._Edges]) + 1))
            self._Zoom = float(Data.get('Zoom', self._Zoom))
            self._Canvas_Width = Data.get('Canvas_Width', self._Canvas_Width)
            self._Canvas_Height = Data.get('Canvas_Height', self._Canvas_Height)
            self._Selected_Node_Id = Data.get('Selected_Node_Id', None)
            self._Selected_Edge_Id = Data.get('Selected_Edge_Id', None)
            try:
                self._Selected_Node_Id = int(self._Selected_Node_Id) if self._Selected_Node_Id is not None else None
            except Exception:
                self._Selected_Node_Id = None
            try:
                self._Selected_Edge_Id = int(self._Selected_Edge_Id) if self._Selected_Edge_Id is not None else None
            except Exception:
                self._Selected_Edge_Id = None
            self._Selected_Node_Ids = set([self._Selected_Node_Id]) if self._Selected_Node_Id in self._Nodes else set()
            self._Selected_Edge_Ids = set([self._Selected_Edge_Id]) if self._Selected_Edge_Id in self._Edges else set()
            self._Clear_Edge_Route_Cache()
            if self._Widget is not None:
                self._Widget.Refresh()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Import_State -> {E}')
            return False

    def Flow_Order(self, Include_Disabled=True, Allow_Cycles=True, Start_Id=1):
        try:
            Data = self.Export(Fire=False)
            Nodes_Raw = dict(Data.get('Nodes', {}) or {})
            Edges_Raw = dict(Data.get('Edges', {}) or {})
            Nodes = {}
            for Key, Value in list(Nodes_Raw.items()):
                try:
                    Node_Id = int(Key) if not isinstance(Key, int) else int(Key)
                    if isinstance(Value, dict):
                        Nodes[Node_Id] = Value
                except Exception:
                    pass
            Edges = {}
            for Key, Value in list(Edges_Raw.items()):
                try:
                    Edge_Id = int(Key) if not isinstance(Key, int) else int(Key)
                    if isinstance(Value, dict):
                        Edges[Edge_Id] = Value
                except Exception:
                    pass
            if len(Nodes) == 0:
                return {'Paths': [], 'Unreached': [], 'Cycles': []}
            def Node_Is_Disabled(Node_Id):
                try:
                    Node_Data = Nodes.get(int(Node_Id), {}) or {}
                    return bool(Node_Data.get('Disabled', False))
                except Exception:
                    return False
            def Edge_Is_Disabled(Edge_Id):
                try:
                    Edge_Data = Edges.get(int(Edge_Id), {}) or {}
                    return bool(Edge_Data.get('Disabled', False))
                except Exception:
                    return False
            def Node_Pos(Node_Id):
                try:
                    Node_Data = Nodes.get(int(Node_Id), {}) or {}
                    return (float(Node_Data.get('Y', 0.0)), float(Node_Data.get('X', 0.0)))
                except Exception:
                    return (0.0, 0.0)
            def Edge_Value(Edge_Data, New_Key, Old_Key, Default):
                try:
                    if New_Key in Edge_Data:
                        return Edge_Data.get(New_Key, Default)
                    return Edge_Data.get(Old_Key, Default)
                except Exception:
                    return Default
            Out = {}
            for Node_Id in list(Nodes.keys()):
                Out[int(Node_Id)] = []
            for Edge_Id, Edge_Data in list(Edges.items()):
                try:
                    if (not Include_Disabled) and Edge_Is_Disabled(Edge_Id):
                        continue
                    From_Id = int(Edge_Value(Edge_Data, 'From_Node', 'FromID', -1))
                    To_Id = int(Edge_Value(Edge_Data, 'To_Node', 'ToID', -1))
                    if From_Id not in Nodes or To_Id not in Nodes:
                        continue
                    if not Include_Disabled:
                        if Node_Is_Disabled(From_Id) or Node_Is_Disabled(To_Id):
                            continue
                    From_Side = str(Edge_Value(Edge_Data, 'From_Side', 'FromSide', ''))
                    To_Side = str(Edge_Value(Edge_Data, 'To_Side', 'ToSide', ''))
                    From_Index = int(Edge_Value(Edge_Data, 'From_Index', 'FromIndex', 0))
                    To_Index = int(Edge_Value(Edge_Data, 'To_Index', 'ToIndex', 0))
                    Rec = {'ID': int(Edge_Id), 'From': [From_Id, From_Side, From_Index], 'To': [To_Id, To_Side, To_Index]}
                    Out[From_Id].append(Rec)
                except Exception:
                    continue
            for Node_Id in list(Out.keys()):
                try:
                    Out[Node_Id].sort(key=lambda Rec: (Node_Pos(int(Rec['To'][0]))[0], Node_Pos(int(Rec['To'][0]))[1], int(Rec['To'][0]), int(Rec.get('ID', 0))))
                except Exception:
                    pass
            Runnable_Paths = []
            Non_Runnable_Paths = []
            Cycles = []
            def Dfs(Current, Path_Nodes, Path_Edges, Stack_Set, Visited, Path_Sink):
                try:
                    Current = int(Current)
                except Exception:
                    return
                if (not Include_Disabled) and Node_Is_Disabled(Current):
                    return
                Visited.add(Current)
                Stack_Set.add(Current)
                Path_Nodes.append(Current)
                Outs = list(Out.get(Current, []) or [])
                if len(Outs) == 0:
                    Path_Sink.append({'Nodes': list(Path_Nodes), 'Edges': list(Path_Edges), 'Cyclic': False})
                else:
                    for Rec in Outs:
                        try:
                            To_Id = int(Rec['To'][0])
                        except Exception:
                            continue
                        if (not Include_Disabled) and Node_Is_Disabled(To_Id):
                            continue
                        if To_Id in Stack_Set:
                            Cycle = {'ID': int(Rec.get('ID', -1)), 'From': list(Rec.get('From', [])), 'To': list(Rec.get('To', []))}
                            Cycles.append(Cycle)
                            if Allow_Cycles:
                                Path_Sink.append({'Nodes': list(Path_Nodes) + [To_Id], 'Edges': list(Path_Edges) + [Rec], 'Cyclic': True, 'Cycle': Cycle})
                            continue
                        Path_Edges.append(Rec)
                        Dfs(To_Id, Path_Nodes, Path_Edges, Stack_Set, Visited, Path_Sink)
                        Path_Edges.pop()
                Path_Nodes.pop()
                Stack_Set.remove(Current)
            Start_Id = int(Start_Id)
            Reached_From_Start = set()
            if Start_Id in Nodes:
                Dfs(Start_Id, [], [], set(), Reached_From_Start, Runnable_Paths)
            All_Node_Ids = set(int(Node_Id) for Node_Id in list(Nodes.keys()))
            Reached_All = set(Reached_From_Start)
            Remaining = set(All_Node_Ids - Reached_All)
            In_Deg = {int(Node_Id): 0 for Node_Id in list(Nodes.keys())}
            for From_Id, Outs in list(Out.items()):
                for Rec in list(Outs or []):
                    try:
                        To_Id = int(Rec['To'][0])
                        if To_Id in In_Deg:
                            In_Deg[To_Id] += 1
                    except Exception:
                        pass
            while len(Remaining) > 0:
                Extra_Starts = [Node_Id for Node_Id in list(Remaining) if int(In_Deg.get(int(Node_Id), 0)) == 0]
                if len(Extra_Starts) > 0:
                    Extra_Starts.sort(key=lambda Node_Id: (Node_Pos(Node_Id)[0], Node_Pos(Node_Id)[1], int(Node_Id)))
                    Next_Start = int(Extra_Starts[0])
                else:
                    Next_Start = int(min(list(Remaining), key=lambda Node_Id: (Node_Pos(Node_Id)[0], Node_Pos(Node_Id)[1], int(Node_Id))))
                Dfs(Next_Start, [], [], set(), Reached_All, Non_Runnable_Paths)
                Remaining = set(All_Node_Ids - Reached_All)
            return {'Paths': Runnable_Paths, 'Unreached': Non_Runnable_Paths, 'Cycles': Cycles}
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Flow_Order -> {E}')
            return None

    def Import(self, Data):
        try:
            if not isinstance(Data, dict):
                return self
            self._Push_Undo()
            self._Import_State(Data)
            self._Fire('Import', Data=deepcopy(Data))
            self._Fire('Change')
            return self
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Import -> {E}')

    def Zoom_Set(self, Value=1.0):
        try:
            self._Zoom = max(float(self._Zoom_Min), min(float(self._Zoom_Max), float(Value)))
            if self._Widget is not None:
                self._Widget.Refresh()
            return self._Zoom
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Zoom_Set -> {E}')

    def Zoom_In(self, Factor=None):
        if Factor is None:
            Factor = self._Zoom_Step
        return self.Zoom_Set(float(self._Zoom) * float(Factor))

    def Zoom_Out(self, Factor=None):
        if Factor is None:
            Factor = self._Zoom_Step
        return self.Zoom_Set(float(self._Zoom) / float(Factor))

    def Zoom_Reset(self):
        return self.Zoom_Set(1.0)

    def Bind(self, **Input):
        try:
            Names = ['On_Select', 'On_Node_Add', 'On_Node_Delete', 'On_Node_Move', 'On_Node_Change', 'On_Edge_Add', 'On_Edge_Delete', 'On_Edge_Change', 'On_Error', 'On_Change', 'On_Copy', 'On_Cut', 'On_Paste', 'On_Undo', 'On_Redo', 'On_Import', 'On_Export', 'On_Show', 'On_Hide', 'On_Animate', 'On_Click', 'On_Double_Click', 'On_Right_Click', 'On_Node_Click', 'On_Node_Double_Click', 'On_Node_Right_Click', 'On_Edge_Click', 'On_Edge_Double_Click', 'On_Edge_Right_Click', 'On_Port_Click', 'On_Port_Double_Click', 'On_Port_Right_Click', 'On_Background_Click', 'On_Background_Double_Click', 'On_Background_Right_Click']
            for Name in Names:
                if Name in Input:
                    setattr(self, '_' + Name, Input[Name])
                    del Input[Name]
            Base_Widget.Bind(self, **Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')
