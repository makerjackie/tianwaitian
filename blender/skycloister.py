"""Two rows of inhabited timber shrine galleries beneath the great hall."""
from random import Random
from mathutils import Vector


def build(st):
    rng = Random(2824)
    oak, red, jade, gold = st.teak, st.red2, st.jade, st.gold
    dim = st.surface('经阁 • 灯影', (.19,.058,.018),0,.67,1,0,light=.25)
    lit = st.surface('经阁 • 云母窗', (.67,.279,.076),0,.74,1,0,light=1.22)
    shade = st.surface('经阁 • 竹帘', (.12,.048,.012),0,.8,.76,.022,(.37,.23,10))
    meshes = []

    def pavilion(x, y, width, length, levels, height, drift):
        g = st.Mesh()
        g.box((x,y,6.35),(width+.7,length+.68,.7),st.grey)
        g.box((x,y,6.72),(width+1,length+1,.16),st.stone)
        for sy in (-1,1):
            for j in range(4):
                h = .2*(4-j)
                g.box((x,y+sy*(length/2+.59+j*.39),6+h*.5),(3.64,.41,h),st.grey)
        z = 6.80
        for level in range(levels):
            final = level == levels-1
            # Retire the upper chambers on one side, with a deep skirt below.
            cy = y + level*drift
            w = width - level*.77
            d = length - level*1.70
            H = height*(1.10 if not level else .95 if final else 1.)
            g.box((x,cy,z-.13),(w+.73,d+.73,.29),oak)
            g.box((x,cy,z-.35),(w+.82,d+.82,.12),red)
            g.box((x,cy,z+H*.46),(w-3.66,d-3.66,H*.92),oak)
            # Each side runs counterclockwise. Corners belong to the next side.
            for ax,sy in ((0,-1),(1,1),(0,1),(1,-1)):
                span, radius = (d,w*.5) if ax else (w,d*.5)
                bays = max(3,round(span/4.1))
                step = span/bays

                def p(u,v,h):
                    if ax:
                        return Vector((x+sy*(radius+v),cy+sy*u,z+h))
                    return Vector((x-sy*u,cy+sy*(radius+v),z+h))

                def box(u,v,h,l,b,t,m):
                    g.box(p(u,v,h),(b,l,t) if ax else (l,b,t),m)

                def line(u,v,h,u1,v1,h1,b,t,m):
                    g.beam(p(u,v,h),p(u1,v1,h1),b,t,m)

                for dz,th,mat in ((H-1.41,.46,oak),(H-1.1,.18,red),
                                  (H-.89,.18,jade),(.25,.16,oak),
                                  (1.09,.14,red),(1.18,.034,gold)):
                    box(0,.11,dz,span+.24,.28,th,mat)
                for j in range(bays):
                    a = j*step-span/2
                    b = a+step*.5
                    g.lathe(p(a,0,0),[(0,.335),(.29,.35),(.42,.24)],st.grey,8)
                    g.lathe(p(a,0,0),[(.41,.217),(H-1.18,.187)],red,10)
                    box(a,0,H-1.64,.54,.54,.21,oak)
                    box(a,.15,.73,.21,.21,1.45,oak)
                    box(a,.15,1.47,.24,.24,.08,st.bronze)
                    for k in range(1,8):
                        u = a+step*k/8
                        box(u,.16,.674,.069,.077,.83,oak)
                        if k%2:
                            line(u-.16,.152,.85,u+.16,.152,.48,.07,.07,red)
                    # Split corbel arms carry the purlin and cantilever.
                    for k in range(3):
                        ht = H-1.28+k*.325
                        f = k*.42
                        box(a,f,ht,.83+.49*k,.29,.19,jade if k==1 else oak)
                        box(a,f,ht+.16,.42,.42,.19,red)
                        line(a,f-.26,ht-.06,a,f+.78,ht+.28,.225,.21,red)
                        box(a,f+.78,ht+.28,.201,.154,.12,gold if k==2 else st.bronze)
                    # Recessed lantern chambers, occasional closed shutters.
                    u = b*(span-3.8)/span
                    sw = (span-3.8)/bays
                    wh = H*.46
                    mid = H*.422
                    paper = rng.choice([dim,dim,st.silk,st.silk,lit,oak])
                    if not ax and j==bays//2:
                        paper = lit
                    box(u,-1.81,mid,sw*.89,.092,wh,paper)
                    for k in (-1,0,1):
                        box(u+sw*k*.217,-1.74,mid,.058,.085,wh+.04,oak)
                    for k in (-1,0,1):
                        box(u,-1.73,mid+k*wh*.33,sw*.93,.091,.075,oak)
                    if rng.random()<.39:
                        drop = wh*rng.uniform(.16,.76)
                        box(u,-1.65,mid+(wh-drop)*.5,sw*.93,.10,drop,shade)
                        box(u,-1.62,mid+wh*.5-drop,sw,.16,.097,oak)
                    if j==bays//2 or (j==0 and level==0):
                        h0 = H-1.47
                        box(b,.12,h0-.36,.055,.065,.86,st.bronze)
                        g.lathe(p(b,.12,h0),[(-1.63,.20),(-1.47,.31),(-.94,.30),
                                (-.78,.19)],st.fire,8)
                        for ht in (-1.65,-.77):
                            box(b,.12,h0+ht,.47,.47,.091,oak)
                        box(b,.12,h0-1.93,.048,.048,.49,red)

                # Outward-curving tiled hip skirts; top tier closes on a ridge.
                out = 1.92 if not final else 2.19
                rise = min(w,d)*.29 if final else 1.84
                ridge = max(0., (span-radius*2)*.5) if final else span*.5-1.28

                def roof_point(u,t):
                    side = (span*.5+out)*(1-t)+ridge*t
                    v = out*(1-t) - (radius if final else 1.28)*t
                    return p(u*side,v,H-.29+rise*(.34*t+.66*t*t)+
                             (1.09 if final else .83)*abs(u)**4*(1-t)**3)

                strips = max(12,round(span/.58))
                prev = None
                for k in range(strips+1):
                    u = k*2/strips-1
                    row = [roof_point(u,j/5) for j in range(6)]
                    idx = g.verts(row)
                    if prev is not None:
                        for j in range(5):
                            q = idx+j; t = last+j
                            if j==4 and not ridge:
                                g.face((t,q,q+1),st.tile,True)
                            else:
                                g.face((t,q,q+1,t+1),st.tile,True)
                        offset = Vector((0,0,.117))
                        g.beam(prev-offset,row[0]-offset,.21,.26,oak)
                        if k%2:
                            g.beam(row[0]-offset,row[2]-offset,.146,.165,red)
                    prev = row[0]; last = idx
                    if k==0:
                        g.tube(row,.115,st.bronze,6)
                        g.lathe(row[0],[(-1.11,.11),(-.96,.21),(-.83,.112),
                                         (-.75,.035),(.02,.035)],gold,6)
                        tip = (row[0]-row[1]).normalized()
                        g.beam(row[0],row[0]+tip*.59+Vector((0,0,.65)),.134,.144,gold)
                    elif not k%2:
                        for j in range(3 if final else 2):
                            g.beam(row[j],row[j+1],.081,.085,st.tile)
            if final:
                length_ridge = max(.55,d-w+.34)
                g.box((x,cy,z+H-.24+rise),(.47,length_ridge,.48),st.bronze)
                g.box((x,cy,z+H+.01+rise),(.48,length_ridge+.07,.048),gold)
            # Closed collar between the eaves and the next walkable storey.
            else:
                g.box((x,cy,z+H+.07),(w-2.29,d-2.29,2.61),oak)
            z += H+1.41
        meshes.append(g.finish('藏经 • 层龛与悬廊'))

    for side in (-1,1):
        # The 10 m plinth of the outer pillar row reaches local x=88.
        # Keep the nearest edge of the outer eave beyond that line.
        pavilion(7+side*49,106.8+side*.6,12.2,18.3,3 if side>0 else 4,6.53,.46)
        pavilion(7+side*50.4,142.2-side*.6,13.,20.6,4 if side>0 else 3,6.29,-.56)
        pavilion(7+side*97.5,124-side*4,12.2,29.6,3,6.83,side*.57)
    return meshes
