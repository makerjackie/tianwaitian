"""Two skewed high timber crossings and one cantilevered lookout."""
from math import sin, cos, tau
from mathutils import Vector


def build(st):
    g = st.Mesh()
    oak, red, brass, verd = st.teak, st.red2, st.gold, st.jade
    paper = st.surface('悬阁 • 风灯', (.91,.305,.044),0,.56,1,0,light=2.65)

    def pendant(x,y,z,drop):
        g.lathe((x,y,z),[(-drop,.046),(0,.043)],st.bronze,6)
        g.lathe((x,y,z-drop),[(-1.18,.22),(-.96,.35),(-.23,.35),(0,.22)],paper,10)
        for offset in (-1.19,0):
            g.box((x,y,z-drop+offset),(.53,.53,.12),oak)
        g.lathe((x,y,z-drop),[(-1.93,.062),(-1.18,.052)],red,7)

    def pavilion(cx,cy,z,w,d,h,windows):
        # Turned-up hip roof. Side coordinates run counterclockwise.
        g.box((cx,cy,z-.26),(w+1.0,d+.92,.52),red)
        g.box((cx,cy,z-.54),(w+1.18,d+1.09,.10),brass)
        g.box((cx,cy,z+h-.48),(w+1.42,d+1.42,.32),oak)
        for face in range(4):
            A,B = (w*.5,d*.5) if face%2==0 else (d*.5,w*.5)
            def p(u,v,ht):
                x,y = ((u,-v),(v,u),(-u,v),(-v,-u))[face]
                return Vector((cx+x,cy+y,z+ht))
            def box(u,v,ht,a,b,c,m):
                g.box(p(u,v,ht),(b,a,c) if face%2 else (a,b,c),m)
            n = 3 if not face%2 else 2
            for j in range(n):
                u = A*(2*j/n-1)
                if not face%2 or j==0:
                    g.lathe(p(u,B,0),[(0,.33),(.36,.28),(.39,.215)],st.bronze,8)
                    g.lathe(p(u,B,0),[(.39,.212),(h-1.30,.188)],red,10)
                    for tier in range(3):
                        v,ht = B+.39*tier,h-1.42+.34*tier
                        box(u,v,ht,.88+.58*tier,.32,.26,verd if tier%2 else oak)
                        box(u,v,ht+.19,.40,.41,.23,red)
                        g.beam(p(u,v-.41,ht-.05),p(u,v+.82,ht+.28),.26,.23,red)
                        box(u,v+.83,ht+.28,.25,.19,.14,brass)
                if not face%2:
                    # Open centre bay between two screened alcoves.
                    v = u+A/n
                    if windows and j!=1:
                        box(v,B-.28,h*.42,2*A/n-.37,.147,h*.59,oak)
                        box(v,B-.14,h*.48,2*A/n-.61,.085,h*.37,st.silk)
                        for k in range(-2,3):
                            box(v+k*A/(n*3.33),B-.08,h*.48,.052,.067,h*.39,oak)
                        for k in (-1,1):
                            box(v,B-.08,h*(.48+k*.067),2*A/n-.41,.085,.073,oak)
                    else:
                        pendant(*p(v,B+.38,h-1.42),.80 if j else 1.19)
                    box(v,B,.88,2*A/n,.19,.14,oak)
            for off,t,m in ((-1.38,.33,oak),(-1.09,.21,verd),(-.85,.08,brass)):
                box(0,B,h+off,A*2+.64,.44,t,m)
            # Tiled crown with canted ridge horns and small bronze wind bells.
            ridge = max(0,A-B)
            rise = d*.46
            for j in range(21):
                u = j*.1-1
                strip = []
                for k in range(8):
                    t = k/7
                    a = ((A+2.06)*(1-t)+ridge*t)*u
                    v = (B+2.06)*(1-t)
                    ht = h+rise*(.23*t+.77*t*t)+1.35*abs(u)**4*(1-t)**3
                    strip.append(p(a,v,ht))
                idx = g.verts(strip)
                if j:
                    for k in range(7):
                        q = idx+k; prev=previous+k
                        f = (prev,q,q+1) if not ridge and k==6 else (prev,q,q+1,prev+1)
                        g.face(f,st.tile,True)
                    g.beam(g.v[previous]-Vector((0,0,.113)),strip[0]-Vector((0,0,.113)),.26,.26,oak)
                previous=idx
                if not j:
                    g.tube(strip,.159,st.bronze,7)
                    g.beam(strip[0],strip[0]+(strip[0]-strip[1]).normalized()*.80+Vector((0,0,.77)),
                           .155,.141,brass)
                    g.lathe(strip[0],[(-1.88,.19),(-1.71,.14),(-1.54,.051),(0,.044)],brass,7)
                elif j%2:
                    for k in range(5):
                        g.beam(strip[k],strip[k+1],.087,.095,st.tile)
        g.box((cx,cy,z+h+d*.46+.10),(max(.52,w-d+.65),.52,.49),st.bronze)

    def foot(cx,y,z,direction,projection):
        # Cantilever fan socketed into the massive column below the landing.
        for side in (-1,1):
            for k in range(3):
                base = z-6.7+1.82*k
                length = projection-2.3*k
                g.beam((cx+direction*4.89,y+side*1.92,base),
                       (cx+direction*length,y+side*2.37,z-.55),.51,.57,red if k==1 else oak)
                g.box((cx+direction*(6.32+.79*k),y+side*1.97,base+.13),
                      (2.76+.66*k,.76,.48),verd if k==1 else red)
            g.box((cx+direction*6.39,y+side*2.32,z-.88),(4.17,.81,.61),oak)
        for k in range(3):
            g.box((cx+direction*(5.97+k*.56),y,z-1.94+k*.46),(.75,6.42+k*.32,.42),
                  oak if k!=1 else verd)

    def crossing(x0,y,z,rise,shift,windows):
        x1 = x0+52
        cx = x0+26+shift
        left, right = cx-6.7,cx+6.7
        foot(x0,y,z,1,11.8)
        foot(x1,y,z,-1,12.7)
        # Open timber arch beneath the stairs, supported on layered corbels.
        def arch(x):
            return z+rise-1.24-(rise+5.53)*((x-x0-26)/21.6)**2
        for sy in (-1,1):
            for j in range(18):
                a,b = x0+4.4+2.4*j,x0+4.4+2.4*(j+1)
                for dz,dv,r,m in ((0,2.18,.58,oak),(-.41,2.18,.21,red),
                                   (-.59,2.18,.085,brass)):
                    g.beam((a,y+sy*dv,arch(a)+dz),(b,y+sy*dv,arch(b)+dz),r,r,m)
            for j in range(1,10):
                a = x0+4.4+4.32*j
                t = min(1,(a-x0-4)/(left-x0-4),(x1-a-4)/(x1-right-4))
                top = z+rise*t-.23
                g.beam((a,y+sy*2.17,arch(a)),(a,y+sy*2.17,top),.33,.32,oak)
                if sy>0:
                    g.box((a,y,top-.12),(.35,5.94,.29),red)
        for start,end in ((x0+4,left),(x1-4,right)):
            n = 17
            for j in range(n):
                x = start+(end-start)*(j+.5)/n
                h = z+rise*(j+1)/n
                g.box((x,y,h-.20),(abs(end-start)/n+.022,5.12,.40),oak)
                g.box((x,y,h-.027),(abs(end-start)/n+.03,5.16,.055),red)
            for sy in (-1,1):
                yy = y+sy*2.44
                for dh,w,m in ((-.49,.39,oak),(-.22,.102,brass)):
                    g.beam((start,yy,z+dh),(end,yy,z+rise+dh),w,w,m)
                st.rail(g,(start,yy,z),(end,yy,z+rise),1.23,True)
                st.rail(g,(end,yy,z+rise),(cx,yy,z+rise),1.23,True)
        pavilion(cx,y,z+rise,12.85,6.58,6.17,windows)

    # One crossing near the camera and one behind the far colonnade; the
    # central vista above the moon door is deliberately left entirely open.
    crossing(33,155,57.4,2.84,2.38,True)
    crossing(-71,95,62.1,3.1,-1.93,False)
    foot(-71,155,55.2,-1,15.3)
    pavilion(-82.69,155,55.2,10.64,6.82,5.61,True)
    for side in (-1,1):
        st.rail(g,(-88.05,155+side*3.38,55.2),(-76.77,155+side*3.38,55.2),1.14,True)
    st.rail(g,(-88.05,151.62,55.2),(-88.05,158.38,55.2),1.14,True)
    return g.finish('天柱 • 飞廊与悬亭')
