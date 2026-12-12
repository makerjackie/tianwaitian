"""Red-crowned cranes. Local forward -X, articulated span along Y."""
from math import cos, sin, tau, atan2
from mathutils import Vector


def build(st):
    white=st.surface('鹤 • 霜羽',(.91,.88,.79),0,.75,8,.0004,light=.078)
    black=st.surface('鹤 • 玄羽',(.016,.019,.023),0,.62,9,.0003)
    red=st.surface('鹤 • 丹顶',(.55,.019,.009),0,.49,5,0)
    horn=st.surface('鹤 • 长喙',(.27,.208,.11),0,.56,8,0)

    def shape(label,parent,g,at=(0,0,0)):
        ob=g.finish(label)
        ob.parent=parent
        ob.location=at
        return ob

    def blade(g,s,rows,mat):
        # Closed cambered cross-sections swept along the wing.
        for i,(y,x,width,lift,thick) in enumerate(rows):
            p=g.verts([(x+width*cos(tau*j/12),s*y,lift+thick*sin(tau*j/12)-
                        width*.13*cos(tau*j/12)**2) for j in range(12)])
            if i:
                for j in range(12):
                    a=p+j;b=p+(j+1)%12
                    q=(a-12,b-12,b,a)
                    g.face(q if s<0 else q[::-1],mat,True)
            if i==0 or i==len(rows)-1:
                cap=tuple(range(p,p+12))
                g.face(cap if (i==0)==(s>0) else cap[::-1],mat)

    # All curves stay beyond the far wall; the flock banks away before
    # reaching the camera. No animated visibility or screen-space geometry.
    route=[(0,112,212,40),(7,54,195,33),(11,25,191,29),
           (14,4,193,24),(16,-12,201,26),(19,-34,220,32),
           (24,-74,235,46),(30,-126,253,65)]
    for i,(dx,dy,dz,k) in enumerate([(0,0,0,1),(4.2,4.2,1.74,.91),
                                      (6.2,-3.4,-1.15,.95),(9.6,8.1,1.12,.86)]):
        root=st.place('白鹤 • %d'%(i+1),None)
        root.scale=(k,)*3
        for j,(t,x,y,z) in enumerate(route):
            a=Vector(route[max(j-1,0)][1:])
            b=Vector(route[min(j+1,len(route)-1)][1:])
            v=b-a
            root.location=(x+dx,y+dy,z+dz)
            root.rotation_euler=(.12*sin(t*.43+i),atan2(v.z,-v.x),atan2(-v.y,-v.x))
            for channel in ('location','rotation_euler'):
                root.keyframe_insert(channel,frame=min(720,1+t*24))
        g=st.Mesh()
        g.tube([(-.37,0,.02),(-.26,0,.015),(-.11,0,0),(.13,0,0),(.38,0,.035),(.56,0,.025)],
               [.05,.123,.155,.122,.069,.008],white,16)
        g.tube([(-.28,0,.044),(-.435,0,.033),(-.66,0,.086),(-.88,0,.126),(-.96,0,.128)],
               [.082,.046,.034,.034,.041],black,12)
        g.tube([(-.91,0,.146),(-.98,0,.155),(-1.04,0,.153),(-1.08,0,.152)],
               [.033,.063,.051,.019],white,12)
        g.tube([(-.95,0,.193),(-.985,0,.207),(-1.034,0,.199)],[.012,.022,.009],red,10)
        g.tube([(-1.042,0,.151),(-1.124,0,.142),(-1.309,0,.124)],[.028,.019,.001],horn,10)
        for s in (-1,1):
            g.tube([(-.966,s*.054,.156),(-1.017,s*.056,.161),(-1.069,s*.025,.153)],
                   [.009,.013,.007],black)
            g.tube([(.17,s*.058,-.054),(.46,s*.046,-.106),(.74,s*.035,-.13),
                    (1.06,s*.04,-.114),(1.226,s*.049,-.13)],[.032,.016,.015,.01,.003],black)
        body=shape('鹤身与颈',root,g)
        for s in (-1,1):
            arm=st.Mesh()
            blade(arm,s,[(0,0,.205,0,.062),(.28,.018,.269,.055,.052),
                         (.52,-.038,.256,.062,.034),(.758,-.09,.208,.02,.03)],white)
            for j in range(7):
                y=.111+j*.086
                blade(arm,s,[(y,.067,.071,.027,.019),(y+.104,.178,.107,.008,.015),
                             (y+.176,.306-.011*j,.016,-.017,.005)],black)
            shoulder=shape('肩翼',body,arm,(-.027,s*.062,.032))
            tip=st.Mesh()
            blade(tip,s,[(-.049,0,.206,0,.035),(.186,-.009,.207,.024,.029),
                         (.43,.037,.133,.026,.019),(.6,.091,.021,.006,.004)],white)
            for j in range(9):
                f=j/8
                end=.749-.405*f*f
                tail=-.012+.487*f
                blade(tip,s,[(.064,-.131+.308*f,.047,.003,.014),
                       (.63*end,tail*.76-.034,.078,.009-.031*f,.014),
                       (end-.058,tail-.036,.05,-.014-.034*f,.009),
                       (end,tail,.004,-.007-.036*f,.003)],black)
            wrist=shape('腕翼与初级飞羽',shoulder,tip,(-.091,s*.724,.019))
            for frame in range(1,725,3):
                t=(frame-1)/24
                phase=tau*(1.28+i*.047)*t+1.73*i
                gain=.13+.87*(.5+.5*cos(1.54*t+.89*i))**.74
                shoulder.rotation_euler.x=s*(.091+.64*gain*sin(phase))
                wrist.rotation_euler.x=s*(.058+gain*(.43*sin(phase-1.14)-.166))
                wrist.rotation_euler.z=-s*gain*(.15+.13*cos(phase))
                for ob in (shoulder,wrist):
                    ob.keyframe_insert('rotation_euler',frame=frame)
                if s==1:
                    body.location.z=-.046*gain*sin(phase-.49)
                    body.keyframe_insert('location',index=2,frame=frame)
