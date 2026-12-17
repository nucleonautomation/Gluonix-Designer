from .X_Platform import Toolkit as UI
import math
from .X_Base import Base_Widget, Draw_Panel, _Color, _Font, _Text
from .X_Tooltip import _Tooltip_Default, _Tooltip_Widget

class Label(_Tooltip_Widget, Base_Widget):

    _Config_Default = {
        **_Tooltip_Default,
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
        'Hover_Background': False,
        'Hover_Foreground': False,
        'Hover_Border_Color': False,
        'Padding': 0,
        'Margin': 0,
        'Mode': 'Flow',
        'Classes': '',
        'Style': '',
        'Z_Index': None,
    }

    def _Create_Widget(self, Parent):
        Widget = Draw_Panel(Parent, self)
        Widget.Bind(UI.EVT_ENTER_WINDOW, self.On_Hover_In)
        Widget.Bind(UI.EVT_LEAVE_WINDOW, self.On_Hover_Out)
        return Widget

    def _Align_Values(self):
        try:
            Value = str(self._Align).strip().lower()
            Map = {
                'left': ['w', 'left'],
                'w': ['w', 'left'],
                'west': ['w', 'left'],
                'right': ['e', 'right'],
                'e': ['e', 'right'],
                'east': ['e', 'right'],
                'top': ['n', 'center'],
                'n': ['n', 'center'],
                'north': ['n', 'center'],
                'bottom': ['s', 'center'],
                's': ['s', 'center'],
                'south': ['s', 'center'],
                'nw': ['nw', 'left'],
                'wn': ['nw', 'left'],
                'northwest': ['nw', 'left'],
                'top-left': ['nw', 'left'],
                'left-top': ['nw', 'left'],
                'ne': ['ne', 'right'],
                'en': ['ne', 'right'],
                'northeast': ['ne', 'right'],
                'top-right': ['ne', 'right'],
                'right-top': ['ne', 'right'],
                'sw': ['sw', 'left'],
                'ws': ['sw', 'left'],
                'southwest': ['sw', 'left'],
                'bottom-left': ['sw', 'left'],
                'left-bottom': ['sw', 'left'],
                'se': ['se', 'right'],
                'es': ['se', 'right'],
                'southeast': ['se', 'right'],
                'bottom-right': ['se', 'right'],
                'right-bottom': ['se', 'right'],
                'center': ['center', 'center'],
                'middle': ['center', 'center'],
                'c': ['center', 'center'],
            }
            return Map.get(Value, Map['center'])
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Align_Values -> {E}')
            return ['center', 'center']

    def _Inner_Inset(self, Size, Line_Height):
        try:
            Border = int(self._Number(self._Border_Size))
            Pad = int(self._Number(self._Padding))
            Radius = max(0, int(self._Number(self._Border_Radius)))
            Corner = int(math.ceil(Radius * (1 - (2 ** -0.5)))) if Radius > 0 else 0
            Inset = max(0, Border + Pad + Corner)
            if Size.width > 1:
                Inset = min(Inset, max(0, int((Size.width - 2) / 2)))
            if Size.height > 1:
                Inset = min(Inset, max(0, int((Size.height - max(8, int(Line_Height))) / 2)))
            return max(0, int(Inset))
        except Exception:
            return max(0, int(self._Number(self._Padding)))

    def _Draw_Content(self, DC, Size):
        try:
            DC.SetTextForeground(_Color(self._Get_Foreground(), '#000000'))
            DC.SetFont(_Font(self._Font_Size, self._Font_Weight, self._Font_Family))
            Text = _Text(self._Value)
            Lines = Text.split('\n')
            if len(Lines) == 0:
                Lines = ['']
            Extents = [DC.GetTextExtent(Line) for Line in Lines]
            Width = max([Item[0] for Item in Extents] + [0])
            Line_Height = max([DC.GetTextExtent('Ag')[1]] + [Item[1] for Item in Extents] + [1])
            Height = Line_Height * len(Lines)
            Inset = self._Inner_Inset(Size, Line_Height)
            Anchor, Justify = self._Align_Values()
            Content_Left = Inset
            Content_Top = Inset
            Content_Width = max(1, Size.width - Inset * 2)
            Content_Height = max(1, Size.height - Inset * 2)
            if Anchor in ['w', 'nw', 'sw']:
                X = Content_Left
            elif Anchor in ['e', 'ne', 'se']:
                X = Content_Left + max(0, Content_Width - Width)
            else:
                X = Content_Left + max(0, int((Content_Width - Width) / 2))
            if Anchor in ['n', 'nw', 'ne']:
                Y = Content_Top
            elif Anchor in ['s', 'sw', 'se']:
                Y = Content_Top + max(0, Content_Height - Height)
            else:
                Y = Content_Top + max(0, int((Content_Height - Height) / 2))
            for Index, Line in enumerate(Lines):
                Line_Width = Extents[Index][0]
                if Justify == 'right':
                    Line_X = X + max(0, Width - Line_Width)
                elif Justify == 'center':
                    Line_X = X + max(0, int((Width - Line_Width) / 2))
                else:
                    Line_X = X
                DC.DrawText(Line, Line_X, Y + Index * Line_Height)
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> _Draw_Content -> {E}')
            return False

    def Config(self, **Input):
        # Help-only changes do not redraw the label or emit value changes.
        Input = self._Tooltip_Config(Input)
        return super().Config(**Input) if Input else self

    def Get(self):
        try:
            return self._Value
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Get -> {E}')

    def Set(self, Value=''):
        try:
            Changed = Value != self._Value
            self._Value = Value
            self._Apply()
            if Changed and self._On_Change:
                self._On_Change()
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Set -> {E}')

    def Align(self, Value=None):
        try:
            if Value is not None:
                self._Align = Value
                self._Apply()
            return self._Align
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Align -> {E}')

    def Update_Color(self):
        try:
            self._Apply()
            return True
        except Exception as E:
            self._GUI.Error(f'{self._Type} -> Update_Color -> {E}')
