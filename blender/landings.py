"""Continuous access from the hall floor to the three sky pavilions.

Call build(st) INSTEAD of highwalk.build(st). The adapter only changes the
mouths of the old stairs. It leaves stage, the hall and highwalk untouched.
"""
from math import ceil
from types import SimpleNamespace
from mathutils import Vector
import highwalk

# column x, y, direction into bridge, first step, total rise, pavilion shift
ENDS = ((33,155,1,57.4,2.84,2.38),(85,155,-1,57.4,2.84,2.38),
        (-71,95,1,62.1,3.10,-1.93),(-19,95,-1,62.1,3.10,-1.93))


def build(st):
    red, wood, gilt, jade = st.red2, st.teak, st.gold, st.jade
    # Round each threshold to a real riser so it meets the remaining flight.
    entry = {}
    for x,y,d,z,rise,shift in ENDS:
        run = 15.3 + d*shift
        cut = round(6.7*17/run)
        entry[x] = (4+run*cut/17, z+rise*cut/17)

    class BridgeMesh(st.Mesh):
        def box(self,c,sz,m,axis=None):
            if axis is None:
                # Remove waist rail across the screened lookout's centre bay.
                if abs(c[0]+82.69)<.02 and abs(c[1]-151.59)<.02 and abs(c[2]-56.08)<.02:
                    return
                if abs(sz[1]-5.12)<.01 or abs(sz[1]-5.16)<.01:
                    for x,y,d,*_ in ENDS:
                        if abs(c[1]-y)<.01 and 4<(c[0]-x)*d<entry[x][0]:
                            return
            super().box(c,sz,m,axis)

    def trim(g,a,b,s,dark):
        if abs(a[1]-151.62)<.01 and abs(a[0]+88.05)<.01 and abs(b[1]-a[1])<.01:
            st.rail(g,a,(-84.36,a[1],a[2]),s,dark)
            st.rail(g,(-81.02,a[1],a[2]),b,s,dark)
            return
        for x,y,d,*_ in ENDS:
            if abs(a[0]-x-4*d)<.01 and abs(abs(a[1]-y)-2.44)<.01:
                run,h = entry[x]
                a = (x+d*run,a[1],h)
                break
        st.rail(g,a,b,s,dark)

    proxy = SimpleNamespace(**vars(st))
    proxy.Mesh, proxy.rail = BridgeMesh, trim
    old = highwalk.build(proxy)
    g = st.Mesh()

    def slab(x,y,z,w,d):
        g.box((x,y,z-.28),(w,d,.46),wood)
        g.box((x,y,z-.054),(w+.021,d+.021,.108),red)

    def line(a,b,thick,mat=wood):
        g.beam(a,b,thick,thick,mat)

    def guard(a,b):
        a,b = Vector(a),Vector(b)
        length = (a-b).length
        up = Vector((0,0,1))
        for h,width,mat in ((.2,.131,wood),(.97,.145,red),(1.062,.048,gilt)):
            line(a+up*h,b+up*h,width,mat)
        count = max(1,ceil(length/.52))
        for j in range(count+1):
            p = a.lerp(b,j/count)
            post = j%5==0 or j==count
            g.box(p+up*.56,(.16,.16,1.22) if post else (.067,.067,.86),wood)

    def light(x,y,z):
        g.lathe((x,y,z),[(0,.19),(.22,.16),(.31,.24)],st.bronze,6)
        g.lathe((x,y,z),[(.30,.18),(.85,.18)],st.fire,6)
        g.lathe((x,y,z),[(.85,.29),(.91,.30),(1.13,.033)],st.tile,6)

    def arm(x,y,z,dx,dy):
        # Raking struts and successively projecting bracket heads.
        for k in range(3):
            t = k*.15
            u,v = x+dx*t,y+dy*t
            g.box((u,v,z-1.75+.37*k),(.87,.91,.37),jade if k==1 else red)
            line((u,v,z-1.82+.37*k),(u+dx*.23,v+dy*.23,z-1.34+.37*k),.28)
        line((x,y,z-4.56),(x+dx,y+dy,z-.52),.43,red)
        line((x,y,z-.61),(x+dx,y+dy,z-.61),.38)

    def approach(x,y,sign,z):
        # Fifteen metre open approach from stair tower to column corner.
        at = y+sign*10.25
        end = 125-sign*5.15
        slab(x,(at+end)/2,z,3.5,abs(end-at))
        g.box((x,end,z-4.82),(7.05,.88,.65),wood)
        for side in (-1,1):
            X = x+side*1.65
            guard((X,at,z),(X,end,z))
            line((X,at,z-.71),(X,end,z-.71),.43)
            line((X,end,z-4.8),(X,(at+end)/2,z-.84),.34,red)
            line((X,y+sign*5.9,z-5.1),(X,(at+end)/2,z-.84),.34,red)
            light(X,end-sign*2.10,z+1.03)
        for j in range(6):
            g.box((x,at+(end-at)*j/6,z-.93),(3.99,.26,.33),wood)

    for x,y,d,*_ in ENDS:
        run,z = entry[x]
        f = 1 if y==95 else -1
        through = x in (-71,85)
        if not through:
            f = -f
        def point(u,v,h=0):
            return x+d*u,y+f*v,z+h
        def walk(u1,v1,u2,v2):
            slab(*point((u1+u2)/2,(v1+v2)/2),u2-u1,v2-v1)
        def edge(u,v,s,t):
            guard(point(u,v),point(s,t))
        walk(5.95,-2.58,run,2.58)
        walk(7.01,2.58,run,10.25)
        walk(-1.75,7.02,7.01,10.25)
        edge(6.05,-2.44,run,-2.44)
        edge(run,2.44,run,10.21)
        edge(7.04,2.56,7.04,7.03)
        edge(7.04,7.03,-1.70,7.03)
        edge(-1.70,7.03,-1.70,10.20)
        edge(1.67 if through else -1.68,10.20,run,10.20)
        for u,v,du,dv in ((4.39,3.71,5.33,3.12),(3.63,4.73,3.23,4.91),
                          (.80,5.76,.41,4.27),(-1.23,5.61,-.16,4.28)):
            arm(*point(u,v),d*du,f*dv)
        light(*point(run,10.16,1.10))
        if through:
            approach(x,y,f,z)

    # Third spur returns around the outer pillar to the open pavilion bay.
    x,y,z = -71,155,55.2
    approach(x,y,-1,z)
    slab(-76.805,146.425,z,15.11,3.35)
    slab(-82.69,149.86,z,3.34,3.52)
    guard((-72.65,144.8,z),(-84.31,144.8,z))
    guard((-84.31,144.8,z),(-84.31,151.62,z))
    guard((-69.31,144.8,z),(-69.31,148.04,z))
    guard((-69.31,148.04,z),(-81.06,148.04,z))
    guard((-81.06,148.04,z),(-81.06,151.62,z))
    for u,v,dx,dy in ((-69.6,149.35,0,-4.5),(-73,149.42,-1.34,-4.43),
                       (-74.77,150.46,-4.9,-5.52),(-75.14,151,-8.98,-5.79),
                       (-76.26,152.21,-7.86,-3.81)):
        arm(u,v,z,dx,dy)
    light(-84.31,144.8,z+1.08)

    def canopy(cx,cz):
        # Small swept pavilion capping the open stair well.
        for face in range(4):
            a,b = (5.33,6.79) if face%2==0 else (6.79,5.33)
            prev = None
            for k in range(17):
                u = (k-8)/8
                row = []
                for t in (0,.17,.37,.60,.79,1):
                    i = u*(a*(1-t)+max(0,a-b)*t)
                    j = b*(1-t)
                    dx,dy = ((i,-j),(j,i),(-i,j),(-j,-i))[face]
                    row.append(Vector((cx+dx,125+dy,cz+3.76*(.34*t+.66*t*t)+
                                       1.52*abs(u)**4*(1-t)**3)))
                n = g.verts(row)
                if prev is not None:
                    for m in range(5):
                        q = n+m
                        p = prev+m
                        g.face((p,q,q+1) if m==4 and a<b else (p,q,q+1,p+1),st.tile,True)
                    line(g.v[prev],row[0],.23,red)
                prev = n
                if k==0:
                    g.tube(row,.16,st.bronze,6)
                    line(row[0],row[0]+(row[0]-row[1]).normalized()*.87+
                         Vector((0,0,.76)),.16,gilt)
                    g.lathe(row[0],[(-1.67,.19),(-1.42,.084),(0,.044)],gilt,6)
                elif k%2:
                    line(row[0],row[2],.131,wood)
        g.box((cx,125,cz+3.87),(.45,3.52,.44),st.bronze)

    def tower(x,front,rear=None):
        # Two 1.9 m wide flights in a clear central well. Landings alternate
        # between the near and far walls. The west tower serves two elevations.
        levels = [6+(front-6)*j/16 for j in range(17)]
        if rear is not None:
            levels.extend(front+(rear-front)*j/3 for j in (1,2,3))
        crown = levels[-1]+4.85
        for sx in (-1,1):
            X = x+sx*3.18
            for sy in (-1,0,1):
                Y = 125+sy*4.83
                g.lathe((X,Y,6),[(0,.52),(.48,.42),(.62,.31)],st.grey,8)
                g.lathe((X,Y,6.6),[(0,.304),(crown-7.63,.233)],red,10)
                for k in range(3):
                    g.box((X+.43*sx*k,Y+sy*.37*k,crown-1.24+k*.36),
                          (1.17,1.02,.37),jade if k==1 else wood)
                    line((X+sx*k*.44,Y+sy*k*.42,crown-1.24+k*.36),
                         (X+sx*(k+1)*.54,Y+sy*(k+1)*.47,crown-.94+k*.36),.29,red)
            for i in range(0,len(levels)-1,2):
                lo,hi = levels[i],levels[min(i+2,len(levels)-1)]
                g.box((X,125,lo+.31),(.48,10.29,.48),wood)
                for sy in (-1,1):
                    dy = sy*2.43
                    line((X,125+dy*1.94,lo+.31),(X,125,hi-.39),.23,wood)
                    if (i//2+sy+int(x>0))%3:
                        g.box((X,125+dy,lo+2.85),(.147,4.15,3.99),wood)
                        g.box((X+sx*.10,125+dy,lo+3.19),(.093,3.59,2.20),st.silk)
                        for j in range(-2,3):
                            g.box((X+sx*.19,125+dy+j*.65,lo+3.19),(.10,.082,2.31),wood)
                if i in (4,10,14):
                    g.box((X+sx*.45,125,lo-.03),(1.57,10.76,.27),red)
                    for sy in (-1,1):
                        line((X,125+sy*4.86,lo-.28),(X+sx*1.49,125+sy*5.73,lo+.44),.23,jade)
        for i,z in enumerate(levels):
            side = 1 if i%2==0 else -1
            slab(x,125+side*3.99,z,6.72,2.32)
            Y = 125+side*5.07
            g.box((x,Y,z-.50),(7.54,.45,.49),wood)
            if i not in (0,16,len(levels)-1):
                guard((x-3.19,Y,z),(x+3.19,Y,z))
            else:
                for s in (-1,1):
                    guard((x+1.77*s,Y,z),(x+3.19*s,Y,z))
                    light(x+2.65*s,Y,z+1.03)
            if i==len(levels)-1:
                break
            high = levels[i+1]
            X = x+side*1.07
            count = ceil((high-z)/.194)
            pitch = 5.66/count
            for j in range(count):
                zz = z+(high-z)*(j+1)/count
                g.box((X,125+side*(2.83-(j+.5)*pitch),zz-.093),(1.92,pitch+.029,.186),wood)
            for dx in (-.91,.91):
                line((X+dx,125+side*2.83,z-.21),(X+dx,125-side*2.83,high-.21),.20)
                guard((X+dx,125+side*2.83,z),(X+dx,125-side*2.83,high))
        g.box((x,125,crown-.56),(7.69,10.84,.61),wood)
        canopy(x,crown)

    tower(85,entry[85][1])
    tower(-71,55.2,entry[-71][1])
    return old,g.finish('登楼 • 双折梯与抱柱引廊')
