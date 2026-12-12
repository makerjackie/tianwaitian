"""Six cun bronze mouldings, open work and a forty metre lunar opening."""
from math import sin, cos, tau, sqrt

def build(st):
    g=st.Mesh()
    n=256
    x,y,z=7,145,26
    def point(t,r,v):
        return (x+r*cos(t),y+v,z+r*sin(t))
    def circle(r,v,m,weight):
        g.tube([point(i*tau/n,r,v) for i in range(n+1)],weight,m,12)
    # Spandrels are solid, not cutouts. Door starts just below floor level.
    for j in range(n):
        a=j*tau/n;b=(j+1)*tau/n
        def lim(t):
            return min(26/(abs(cos(t))+1e-7), (23 if sin(t)>0 else 20.1)/(abs(sin(t))+1e-7))
        k=g.verts([point(t,r,v) for v in (-1.17,1.17) for t in [a,b] for r in (19.8,lim(t))])
        for f in [(0,1,3,2),(4,6,7,5),(0,2,6,4),(1,5,7,3)]:
            g.face(tuple(k+i for i in f),st.jade if f[0]!=1 else st.teak)
    for side in (-1,1):
        for r,d,m,w in [(19.9,1.2,st.teak,.46),(19.74,1.61,st.gold,.093),(20.3,1.44,st.bronze,.22),(20.53,1.54,st.gold,.086),(21.55,1.34,st.teak,.33),(21.69,1.62,st.gold,.07),(22,1.3,st.bronze,.14)]:
            circle(r,side*d,m,w)
        for j in range(128):
            a=tau*j/128
            for f in [-1,1]:
                g.tube([point(a+f*(.020*i/8),20.95+.319*sin(i*tau/8),side*1.31) for i in range(9)],.064,st.gold,6)
            g.tube([point(a,20.68,side*1.3),point(a,21.23,side*1.3)],.078,st.gold,6)
        for h,r,m in [(48.5,1.5,st.red),(49.4,.25,st.gold),(50,1,st.teak),(53.1,1,st.red),(53.67,.16,st.gold),(54,1,st.jade)]:
            g.box((x,y+side*1.1,h),(53,2.06,r),m)
    for i in range(-40,41):
        g.box((x+i*.604,y,51.5),(.22,2.3,3.4),st.bronze)
    for i in (-1,1):
        for j in range(1,6,2):
            X=x+i*(11.5+j*1.72);Y=y-2.8;H=47-j*j*.27
            g.beam((X,Y,H),(X,Y,49.4),.08,.08,st.gold)
            st.lamp(g,X,Y,H-1.77,1.63)
    g.finish('天开 • 鎏金月洞门')
