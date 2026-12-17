"""Local video adapter for imported 7.x projects. OpenCV decodes video without audio."""

from pathlib import Path as _Legacy_Path

import UI as Gluonix

class _Legacy_Player:
    def __init__(self, Root, Canvas):
        self._Root, self._Canvas = Root, Canvas
        self._Capture, self._Path = None, None
        self._Playing, self._Muted = False, False
        self._Volume, self._Time, self._Length = 100, 0, 0
        self._Generation = 0
        self._Notice = Gluonix.Label(Canvas.Parent.Control, **Canvas.Config_Get("Left", "Top", "Width", "Height"),
                                     Background="#30343B", Foreground="#FFFFFF", Display=False).Create()

    def Set(self, Path):
        import cv2
        File = _Legacy_Path(Path)
        if not File.is_absolute():
            File = _Legacy_Path(__file__).parent / File
        if File == self._Path and self._Capture is not None:
            return True
        self.Stop()
        if File.is_file():
            Capture = cv2.VideoCapture(str(File), cv2.CAP_FFMPEG)
            Rate, Count = Capture.get(cv2.CAP_PROP_FPS), Capture.get(cv2.CAP_PROP_FRAME_COUNT)
            if Capture.isOpened() and Rate > 0 and Count > 0:
                self._Capture, self._Path = Capture, File
                self._Interval = 1000 / Rate
                self._Length = round(Count * self._Interval)
                self._Notice.Hide()
                return True
            Capture.release()
        Message = f"Cannot open {File.name}. Include the video beside the original script and import again."
        self._Notice.Set(Message)
        self._Notice.Show()
        print(Message, flush=True)
        return False

    def Play(self):
        if self._Capture is None or self._Playing:
            return False
        self._Playing = True
        self._Generation += 1
        self._Step(self._Generation)
        return self._Playing

    def _Step(self, Generation):
        if Generation != self._Generation or not self._Playing:
            return
        Ready, Frame = self._Capture.read()
        if not Ready:
            self._Playing = False
            self._Time = self._Length
            return
        self._Canvas.Set_Frame(Frame, Color="BGR", Stream=True)
        self._Time = min(self._Length, self._Time + self._Interval)
        self._Root.After(max(1, round(self._Interval)), lambda: self._Step(Generation))

    def Playing(self):
        return self._Playing

    def Pause(self):
        self._Playing = False

    def Stop(self):
        self.Pause()
        if self._Capture is not None:
            self._Capture.release()
        self._Capture = None
        self._Time = self._Length = 0

    def Time_Get(self):
        return round(self._Time)

    def Time_Set(self, Value):
        import cv2
        if self._Capture is not None:
            self._Time = max(0, min(Value, self._Length))
            self._Capture.set(cv2.CAP_PROP_POS_MSEC, self._Time)

    def Length(self):
        return self._Length

    def Mute(self, Value=None):
        if Value is not None:
            self._Muted = bool(Value)
        return self._Muted

    def Volume_Set(self, Value):
        self._Volume = max(0, min(200, Value))
