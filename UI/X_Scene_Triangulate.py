"""Triangulate simple planar polygons for direct OpenGL drawing."""
import numpy as np

def Polygon_Triangles(Vertices,Indices):
    Indices=list(Indices)
    if len(Indices)<3:
        return []
    if len(Indices)==3:
        return [Indices]
    Points=np.asarray(Vertices,dtype=float)[Indices]
    Normal=np.sum(np.cross(Points,np.roll(Points,-1,axis=0)),axis=0)
    Coordinates=np.delete(Points,int(np.argmax(np.abs(Normal))),axis=1)
    Area=np.sum(Coordinates[:,0]*np.roll(Coordinates[:,1],-1)-Coordinates[:,1]*np.roll(Coordinates[:,0],-1))
    Direction=1 if Area>=0 else -1
    Scale=max(float(np.ptp(Coordinates,axis=0).max()),1)
    Epsilon=Scale*Scale*1e-12
    def Cross(A,B,C):
        U=B-A
        V=C-A
        return (U[0]*V[1]-U[1]*V[0])*Direction
    Turns=[Cross(Coordinates[I-1],Coordinates[I],Coordinates[(I+1)%len(Indices)]) for I in range(len(Indices))]
    if min(Turns)>=-Epsilon:
        return [[Indices[0],Indices[I],Indices[I+1]] for I in range(1,len(Indices)-1)]
    Remaining=list(range(len(Indices)))
    Result=[]
    while len(Remaining)>3:
        Found=False
        for Offset,B in enumerate(Remaining):
            A=Remaining[Offset-1]
            C=Remaining[(Offset+1)%len(Remaining)]
            if Cross(Coordinates[A],Coordinates[B],Coordinates[C])<=Epsilon:
                continue
            Inside=False
            for P in Remaining:
                if P in (A,B,C):
                    continue
                if min(Cross(Coordinates[A],Coordinates[B],Coordinates[P]),Cross(Coordinates[B],Coordinates[C],Coordinates[P]),Cross(Coordinates[C],Coordinates[A],Coordinates[P]))>=-Epsilon:
                    Inside=True
                    break
            if Inside:
                continue
            Result.append([Indices[A],Indices[B],Indices[C]])
            Remaining.pop(Offset)
            Found=True
            break
        if not Found:
            raise ValueError('Cannot triangulate degenerate or intersecting polygon')
    Result.append([Indices[I] for I in Remaining])
    return Result
