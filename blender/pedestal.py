"""Relief stonework in world units. Lapped courses, lotus bands and apron frames."""
from math import sin,cos,pi,tau
def build(st):
    g=st.Mesh()
    for x in (-123,-71,-19,33,85,137):
        for y in ([95,125,155] if x not in (-71,85) else [95,155]):
            o=(x,y,6)
            for h,r,w,m in [(.14,20.7,.28,st.grey),(.37,20.53,.19,st.stone),(.56,20.18,.19,st.grey),(.71,20,.08,st.bronze),(2.21,19.81,.11,st.grey),(2.41,20.28,.29,st.stone),(2.64,20.48,.12,st.grey),(2.75,20.41,.11,st.stone)]:
                g.box((x,y,6+h),(r,r,w),m)
            for k in range(4):
                nx,ny=cos(k*pi/2),sin(k*pi/2)
                def p(u,r,h):
                    return (x+r*nx-u*ny,y+r*ny+u*nx,6+h)
                for j in range(-3,4):
                    b=j*2.78
                    for h in (.85,2.06):
                        g.beam(p(b-1.31,9.864,h),p(b+1.31,9.864,h),.084,.129,st.stone)
                    for dx in (-1.27,1.27):
                        g.beam(p(b+dx,9.864,.86),p(b+dx,9.864,2.05),.07,.136,st.stone)
                    for s in (-1,1):
                        g.tube([p(b+1.16*sin(t*pi/16),9.876,1.454+s*(.27+.194*cos(pi*t/4))*cos(pi*t/16)) for t in range(-8,9)],.066,st.stone,6)
                    for a in range(6):
                        g.tube([p(b+(.12+.17*sin(t*pi/6))*cos((a+t/6)*pi/3),9.88,1.46+(.12+.17*sin(t*pi/6))*sin((a+t/6)*pi/3)) for t in range(7)],.05,st.stone,6)
            stn=st.stone
            g.lathe(o,[(4.65,8.38),(4.92,8.44),(5.15,8.35),(5.18,8.34),(5.58,8.55),(5.76,8.48)],stn,96)
            g.lathe(o,[(6.17,7.99),(6.24,7.98),(6.38,7.73)],st.bronze,96)
            for j in range(64):
                a=tau*j/64
                pts=[]
                for k in range(11):
                    f=k/10
                    theta=a+.042*cos(pi*f)
                    rad=8.35+.08*sin(pi*f)
                    pts.append((x+rad*cos(theta),y+rad*sin(theta),11.6-.9*sin(pi*f)))
                g.tube(pts,.074,stn,7)
            # Patinated, jointed bronze collars at the timber splices.
            for h in (38.9,66.6,87.5,94):
                r=6.396*(1.008 if h<=55 else 1.008-(h-55)*.108/45)
                g.lathe(o,[(h,r+.035),(h+.09,r+.159),(h+.42,r+.15),(h+.52,r+.022)],st.bronze,96)
                for dz in (.09,.42,.95):
                    g.lathe(o,[(h+dz,r+.167 if dz<.6 else r+.074),(h+dz+.061,r+.168 if dz<.6 else r+.067)],st.gold,96)
    g.finish('覆莲 • 柱础束腰与铜箍')
