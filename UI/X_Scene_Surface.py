"""Select the graphics context without loading the other renderer."""
from .X_Platform import Base
from .X_Scene_Math import Camera, Transform, Projection

if Base == 'WB':
    from .X_WB_Surface import GL_Surface, GL
else:
    from .X_TK_Surface import GL_Surface, GL
