from copy import deepcopy
import math
from .X_Platform import Toolkit as UI
from .X_Base import _Color

class Editor_Overlay_Mixin:
    def Overlay_Set(self, Items=None):
        # Transient annotations share image coordinates without entering editable shape history.
        if Items is None:
            Items = []
        if not isinstance(Items, list):
            raise ValueError('Overlay items must be a list')
        Prepared = deepcopy(Items)
        for Item in Prepared:
            if not isinstance(Item, dict) or Item.get('Type') not in ['Polyline', 'Polygon', 'Text']:
                raise ValueError('Overlay type must be Polyline, Polygon or Text')
            Points = Item.get('Points', [])
            if Item.get('Anchor', 'Start') not in ['Start', 'Center', 'End'] or Item.get('Line_Style', 'Solid') not in ['Solid', 'Dash']:
                raise ValueError('Invalid overlay Anchor or Line_Style')
            Minimum = 1 if Item['Type'] == 'Text' else (3 if Item['Type'] == 'Polygon' else 2)
            if not isinstance(Points, (list, tuple)) or len(Points) < Minimum:
                raise ValueError('Overlay has too few points')
            for Point in Points:
                if len(Point) != 2 or not all(math.isfinite(float(Value)) for Value in Point):
                    raise ValueError('Overlay points must contain finite image X/Y coordinates')
            for Key, Default in [('Arrow_Size', 8), ('Thickness', 1), ('Font_Size', 10), ('Angle', 0), ('Offset_X', 0), ('Offset_Y', 0)]:
                Value = float(Item.get(Key, Default))
                if not math.isfinite(Value) or Key in ['Arrow_Size', 'Thickness', 'Font_Size'] and Value <= 0:
                    raise ValueError('Invalid overlay ' + Key)
        self._Overlays = Prepared
        self.Refresh()
        return True

    def _Draw_Overlays(self, DC):
        # GCDC smooths rotated and curved strokes while retaining screen-sized pens.
        if not getattr(self, '_Overlays', []):
            return
        DC = UI.GCDC(DC)
        for Item in getattr(self, '_Overlays', []):
            Points = [UI.Point(int(round(X)), int(round(Y))) for X, Y in [self._Image_To_View(*Point) for Point in Item['Points']]]
            Color = _Color(Item.get('Color', '#ffffff'), '#ffffff')
            Style = UI.PENSTYLE_SHORT_DASH if Item.get('Line_Style') == 'Dash' else UI.PENSTYLE_SOLID
            DC.SetPen(UI.Pen(Color, max(1, int(Item.get('Thickness', 1))), Style))
            if Item['Type'] == 'Text':
                Weight = UI.FONTWEIGHT_BOLD if str(Item.get('Font_Weight', 'Normal')).lower() == 'bold' else UI.FONTWEIGHT_NORMAL
                DC.SetFont(UI.Font(max(6, int(Item.get('Font_Size', 10))), UI.FONTFAMILY_DEFAULT, UI.FONTSTYLE_NORMAL, Weight))
                DC.SetTextForeground(Color)
                DC.SetBackgroundMode(UI.SOLID)
                DC.SetTextBackground(_Color(Item.get('Background', '#202020'), '#202020'))
                Text = str(Item.get('Text', ''))
                Width, Height = DC.GetTextExtent(Text)
                Fraction = {'Start':0, 'Center':0.5, 'End':1}[Item.get('Anchor', 'Start')]
                Angle = float(Item.get('Angle', 0))
                A = math.radians(Angle)
                X = Points[0].x + float(Item.get('Offset_X', 0)) - Width * Fraction * math.cos(A)
                Y = Points[0].y + float(Item.get('Offset_Y', 0)) + Width * Fraction * math.sin(A)
                DC.DrawRotatedText(Text, int(round(X)), int(round(Y)), Angle)
                DC.SetBackgroundMode(UI.TRANSPARENT)
            elif Item['Type'] == 'Polygon':
                DC.SetBrush(UI.Brush(_Color(Item.get('Background', '#202020'), '#202020')))
                DC.DrawPolygon(Points)
            else:
                DC.DrawLines(Points)
                if Item.get('Arrow_Start', False):
                    self._Draw_Overlay_Arrow(DC, Points, float(Item.get('Arrow_Size', 8)))
                if Item.get('Arrow_End', False):
                    self._Draw_Overlay_Arrow(DC, list(reversed(Points)), float(Item.get('Arrow_Size', 8)))

    def _Draw_Overlay_Arrow(self, DC, Points, Size):
        End = Points[0]
        Neighbor = next((Point for Point in Points[1:] if Point.x != End.x or Point.y != End.y), None)
        if Neighbor is None:
            return
        Dx, Dy = Neighbor.x - End.x, Neighbor.y - End.y
        Length = math.hypot(Dx, Dy)
        Ux, Uy = Dx / Length, Dy / Length
        A = UI.Point(int(round(End.x + Size * Ux - Size * 0.45 * Uy)), int(round(End.y + Size * Uy + Size * 0.45 * Ux)))
        B = UI.Point(int(round(End.x + Size * Ux + Size * 0.45 * Uy)), int(round(End.y + Size * Uy - Size * 0.45 * Ux)))
        DC.DrawLines([A, End, B])
