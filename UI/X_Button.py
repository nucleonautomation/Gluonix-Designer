from .X_Platform import Toolkit as UI
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Text, _Event, _Maybe_Call
from .X_Custom import Event_Bind

class Button(Base_Widget):

    _Config_Default = {
        'Name': False,
        'Background': False,
        'Foreground': '#000000',
        'Border_Color': '#000000',
        'Border_Size': 0,
        'Border_Radius': 0,
        'Shadow_X': 0,
        'Shadow_Y': 0,
        'Shadow_Blur': 0,
        'Shadow_Spread': 0,
        'Shadow_Color': '#000000',
        'Display': True,
        'Left': None,
        'Top': None,
        'Right': None,
        'Bottom': None,
        'Width': None,
        'Height': None,
        'Animate_Left': 0,
        'Animate_Top': 0,
        'Animate_Width': 0,
        'Animate_Height': 0,
        'Animate_Time': 1.0,
        'Animate_Ease': 'cubic-bezier(0.22, 1, 0.36, 1)',
        'Font_Size': 12,
        'Font_Weight': 'normal',
        'Font_Family': 'Helvetica',
        'Align': 'center',
        'Value': '',
        'Icon': '',
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
        'Padding': 0,
        'Margin': 0,
        'Mode': 'Flow',
        'Classes': '',
        'Style': '',
        'Z_Index': None,
        'Disable': False,
    }

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
        Widget.Bind(UI.EVT_LEFT_DOWN, self._Click)
        return Widget

    def _Display_Text(self):
        try:
            return str(self._Value)
        except Exception:
            return ''

    def _Draw_Content(self, DC, Size):
        try:
            DC.SetTextForeground(_Color(self._Get_Foreground(), '#000000'))
            DC.SetFont(_Font(self._GUI.Font_Size_Value(self._Font_Size), self._GUI.Font_Weight_Value(self._Font_Weight), self._GUI.Font_Family_Value(self._Font_Family)))
            Text = self._Display_Text()
            Width, Height = DC.GetTextExtent(Text)
            Padding = int(self._Number(self._Padding))
            Align = str(self._Align or 'center').strip().lower()
            if Align in ['left', 'w', 'west']:
                X = Padding
            elif Align in ['right', 'e', 'east']:
                X = max(Padding, Size.width - Width - Padding)
            else:
                X = max(Padding, int((Size.width - Width) / 2))
            Y = max(Padding, int((Size.height - Height) / 2))
            DC.DrawText(Text, X, Y)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def _Click(self, Event=None):
        try:
            if self._Disable:
                return False
            if self._Modified_Click(Event):
                try:
                    Event.Skip()
                except Exception:
                    pass
                return True
            Handler = self._Bind_Input.get('On_Click', self._Bind_Input.get('On_Press', None))
            if Handler:
                _Maybe_Call(Handler, _Event(self, Event, self.Get()))
            try:
                Event.Skip()
            except Exception:
                pass
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Click -> {E}')
            return False

    def _Modified_Click(self, Event=None):
        try:
            Modified = getattr(self._Widget, '_Native_Modified_Actions', {})
            for Modifiers in Modified.get('Click', []):
                Match = True
                for Modifier in Modifiers:
                    if Modifier == 'Control' and not bool(Event.ControlDown()):
                        Match = False
                    elif Modifier == 'Shift' and not bool(Event.ShiftDown()):
                        Match = False
                    elif Modifier == 'Alt' and not bool(Event.AltDown()):
                        Match = False
                if Match:
                    return True
            return False
        except Exception:
            return False

    def Get(self):
        try:
            return [self._Value, self._Icon]
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value=None, Icon=None):
        try:
            Changed = False
            if Value is not None and Value != self._Value:
                self._Value = Value
                Changed = True
            if Icon is not None and Icon != self._Icon:
                self._Icon = Icon
                Changed = True
            self._Apply()
            if Changed and self._On_Change:
                self._On_Change()
            return self.Get()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Value(self, Value=None, Icon=None):
        try:
            if Value is None and Icon is None:
                return self.Get()
            return self.Set(Value, Icon)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Value -> {E}')

    def Icon(self, Icon=None):
        try:
            if Icon is None:
                return self._Icon
            Changed = Icon != self._Icon
            self._Icon = Icon
            self._Apply()
            if Changed and self._On_Change:
                self._On_Change()
            return self._Icon
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Icon -> {E}')

    def Bind(self, **Input):
        try:
            if 'On_Show' in Input:
                self._On_Show = Input['On_Show']
                del Input['On_Show']
            if 'On_Hide' in Input:
                self._On_Hide = Input['On_Hide']
                del Input['On_Hide']
            if 'On_Change' in Input:
                self._On_Change = Input['On_Change']
                del Input['On_Change']
            if 'On_Animate' in Input:
                self._On_Animate = Input['On_Animate']
                del Input['On_Animate']
            self._Bind_Input.update(Input)
            if self._Widget is not None and len(Input) > 0:
                Bind_Input = dict(Input)
                Bind_Input.pop('On_Click', None)
                Bind_Input.pop('On_Press', None)
                if len(Bind_Input) > 0:
                    Event_Bind(self._Widget, **Bind_Input)
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Bind -> {E}')
