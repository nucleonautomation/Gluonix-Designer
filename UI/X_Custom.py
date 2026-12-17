from .X_Platform import Toolkit as UI
from .X_Base import _Event, _Maybe_Call

Event_Map = {
    'On_Click': UI.EVT_LEFT_DOWN,
    'On_Press': UI.EVT_LEFT_DOWN,
    'On_Release': UI.EVT_LEFT_UP,
    'On_Double_Click': UI.EVT_LEFT_DCLICK,
    'On_Right_Click': UI.EVT_RIGHT_DOWN,
    'On_Right_Release': UI.EVT_RIGHT_UP,
    'On_Right_Double_Click': UI.EVT_RIGHT_DCLICK,
    'On_Middle_Click': UI.EVT_MIDDLE_DOWN,
    'On_Middle_Release': UI.EVT_MIDDLE_UP,
    'On_Middle_Double_Click': UI.EVT_MIDDLE_DCLICK,
    'On_Drag': UI.EVT_MOTION,
    'On_Right_Drag': UI.EVT_MOTION,
    'On_Middle_Drag': UI.EVT_MOTION,
    'On_Hover_In': UI.EVT_ENTER_WINDOW,
    'On_Hover_Out': UI.EVT_LEAVE_WINDOW,
    'On_Motion': UI.EVT_MOTION,
    'On_Focus_In': UI.EVT_SET_FOCUS,
    'On_Focus_Out': UI.EVT_KILL_FOCUS,
    'On_Key': UI.EVT_KEY_DOWN,
    'On_Key_Release': UI.EVT_KEY_UP,
    'On_Configure': UI.EVT_SIZE,
    'On_Map': UI.EVT_SHOW,
    'On_Unmap': UI.EVT_SHOW,
    'On_Destroy': UI.EVT_WINDOW_DESTROY,
    'On_Mouse_Wheel': UI.EVT_MOUSEWHEEL,
}

_Action_Map = {
    'Click': [UI.EVT_LEFT_DOWN, None],
    'Press': [UI.EVT_LEFT_DOWN, None],
    'Release': [UI.EVT_LEFT_UP, None],
    'Double_Click': [UI.EVT_LEFT_DCLICK, None],
    'Right_Click': [UI.EVT_RIGHT_DOWN, None],
    'Right_Release': [UI.EVT_RIGHT_UP, None],
    'Right_Double_Click': [UI.EVT_RIGHT_DCLICK, None],
    'Middle_Click': [UI.EVT_MIDDLE_DOWN, None],
    'Middle_Release': [UI.EVT_MIDDLE_UP, None],
    'Middle_Double_Click': [UI.EVT_MIDDLE_DCLICK, None],
    'Drag': [UI.EVT_MOTION, 'Left'],
    'Right_Drag': [UI.EVT_MOTION, 'Right'],
    'Middle_Drag': [UI.EVT_MOTION, 'Middle'],
    'Motion': [UI.EVT_MOTION, None],
    'Hover_In': [UI.EVT_ENTER_WINDOW, None],
    'Hover_Out': [UI.EVT_LEAVE_WINDOW, None],
    'Focus_In': [UI.EVT_SET_FOCUS, None],
    'Focus_Out': [UI.EVT_KILL_FOCUS, None],
    'Key': [UI.EVT_KEY_DOWN, None],
    'Key_Release': [UI.EVT_KEY_UP, None],
    'Mouse_Wheel': [UI.EVT_MOUSEWHEEL, None],
}

_Modifier_Map = {
    'Control': 'Control',
    'Ctrl': 'Control',
    'Shift': 'Shift',
    'Alt': 'Alt',
}

_Drag_Button_Map = {
    'On_Drag': 'Left',
    'On_Right_Drag': 'Right',
    'On_Middle_Drag': 'Middle',
}

_Cursor_Map = {
    'Cursor_Hand': UI.CURSOR_HAND,
    'Cursor_Loading': UI.CURSOR_WAIT,
    'Cursor_Resize_Vertical': UI.CURSOR_SIZENS,
    'Cursor_Resize_Horizontal': UI.CURSOR_SIZEWE,
    'Cursor_Arrow': UI.CURSOR_ARROW,
}

def _Call_Handler(Handler, Event):
    return _Maybe_Call(Handler, Event)

def _Button_Matches(Event, Button):
    try:
        if Button in [None, False, '']:
            return True
        if Event is None:
            return False
        if hasattr(Event, 'Dragging') and not bool(Event.Dragging()):
            return False
        if Button == 'Left':
            if hasattr(Event, 'LeftIsDown'):
                return bool(Event.LeftIsDown())
            return False
        if Button == 'Right':
            if hasattr(Event, 'RightIsDown'):
                return bool(Event.RightIsDown())
            return False
        if Button == 'Middle':
            if hasattr(Event, 'MiddleIsDown'):
                return bool(Event.MiddleIsDown())
            return False
        return False
    except Exception:
        return False

def _Modifier_Matches(Event, Modifiers):
    try:
        for Modifier in Modifiers or []:
            if Modifier == 'Control':
                if not bool(Event.ControlDown()):
                    return False
            elif Modifier == 'Shift':
                if not bool(Event.ShiftDown()):
                    return False
            elif Modifier == 'Alt':
                if not bool(Event.AltDown()):
                    return False
        return True
    except Exception:
        return True

def _Base_Modifier_Blocked(Widget, Event, Action, Modifiers):
    try:
        if Modifiers or Action in [None, False, '']:
            return False
        Modified = getattr(Widget, '_Native_Modified_Actions', {})
        for Each in Modified.get(Action, []):
            if _Modifier_Matches(Event, Each):
                return True
        return False
    except Exception:
        return False

def _Create_Wrapped_Handler(Widget, Handler, Modifiers=None, Button=None, Action=None):
    def Wrapped(Event=None):
        if _Base_Modifier_Blocked(Widget, Event, Action, Modifiers) or not _Modifier_Matches(Event, Modifiers) or not _Button_Matches(Event, Button):
            try:
                Event.Skip()
            except Exception:
                pass
            return None
        Return = _Call_Handler(Handler, _Event(Widget, Event))
        try:
            Event.Skip()
        except Exception:
            pass
        return Return
    return Wrapped

def _Apply_Cursor(Widget, Input):
    try:
        if 'Cursor' in Input and Input['Cursor']:
            Widget.SetCursor(UI.Cursor(Input['Cursor']))
            return
    except Exception:
        pass
    for Key, Value in _Cursor_Map.items():
        try:
            if Input.get(Key):
                Widget.SetCursor(UI.Cursor(Value))
                return
        except Exception:
            pass

def _Dynamic_Event(Key):
    try:
        if not isinstance(Key, str) or not Key.startswith('On_'):
            return None
        Text = Key[3:]
        if Text in ['Ctrl_Z', 'Control_Z', 'Undo']:
            return UI.EVT_KEY_DOWN
        if Text in ['Ctrl_Y', 'Control_Y', 'Redo']:
            return UI.EVT_KEY_DOWN
        return None
    except Exception:
        return None

def _Resolve_Event(Key):
    try:
        if Key in Event_Map:
            return [Event_Map[Key], [], _Drag_Button_Map.get(Key, None), Key[3:]]
        if not isinstance(Key, str) or not Key.startswith('On_'):
            return None
        Parts = Key[3:].split('_')
        Modifiers = []
        Index = 0
        while Index < len(Parts) and Parts[Index] in _Modifier_Map:
            Modifiers.append(_Modifier_Map[Parts[Index]])
            Index += 1
        Action = '_'.join(Parts[Index:])
        if Action not in _Action_Map:
            Dynamic = _Dynamic_Event(Key)
            if Dynamic is None:
                return None
            return [Dynamic, Modifiers, None, Action]
        Event_Type, Button = _Action_Map[Action]
        return [Event_Type, Modifiers, Button, Action]
    except Exception:
        return None

def Event_Bind(Widget, **Input):
    _Apply_Cursor(Widget, Input)
    Specs = []
    for Key, Value in Input.items():
        if not callable(Value):
            continue
        Spec = _Resolve_Event(Key)
        if Spec is None:
            continue
        Specs.append([Key, Value] + Spec)
    try:
        Modified = getattr(Widget, '_Native_Modified_Actions', {})
        for Key, Value, Event_Type, Modifiers, Button, Action in Specs:
            if Modifiers and Action not in [None, False, '']:
                Modified.setdefault(Action, [])
                if Modifiers not in Modified[Action]:
                    Modified[Action].append(Modifiers)
        Widget._Native_Modified_Actions = Modified
    except Exception:
        pass
    Bindings = getattr(Widget, '_Native_Event_Bindings', None)
    if not isinstance(Bindings, dict):
        Bindings = {}
        Widget._Native_Event_Bindings = Bindings
    for Key, Value, Event_Type, Modifiers, Button, Action in Specs:
        try:
            # Replace only this named event; aliases sharing a UI event retain their own handlers.
            Previous = Bindings.get(Key)
            Wrapped = _Create_Wrapped_Handler(Widget, Value, Modifiers, Button, Action)
            Widget.Bind(Event_Type, Wrapped)
            if Previous is not None:
                Widget.Unbind(Previous[0], handler=Previous[1])
            Bindings[Key] = (Event_Type, Wrapped)
        except Exception:
            pass
    return Widget

def Event_Bind_Canvas(Widget, Item, **Input):
    return Event_Bind(Widget, **Input)
