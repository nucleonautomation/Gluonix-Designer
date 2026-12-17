from .X_Platform import Base
from .X_Scene_Common import Window, Interactor

if Base == 'WB':
    from .X_WB_Canvas import Canvas
else:
    from .X_TK_Canvas import Canvas
