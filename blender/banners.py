"""Wind moving through the open bays of the outer colonnade."""
from math import cos,sin,pi
import bpy
def build(st):
    # Weighted hanging temple streamers, folded in the wind. Keys stored with the mesh.
    red=st.surface('风幡 • 旧绛罗',(.252,.038,.015),0,.79,1.82,.013,(2.1,.7,.16))
    silk=st.surface('风幡 • 素缯',(.43,.25,.113),0,.76,1.68,.015,(2.1,.7,.21))
    trim=st.surface('风幡 • 暗金线',(.7,.378,.087),.386,.53,4.3,.014)
    g=st.Mesh()
    for k,(x,y,height,wid,drop,s,a) in enumerate([
      (-119,101,102,3.4,51,0,.26),(-84,152,104,2.3,44,0,-.41),
      (-43,152,102,2.2,54,0,.23),(44.5,95,101,2.6,51,1,.32),
      (98,154,104,2.9,61,0,.22),(104.7,154,104,1.51,43,0,.34),
      (132,122,103,3.66,60,1,1.12),(-66,90,103,1.77,36,1,-.39)]):
        def pt(u,v,t):
            phase=2.85*k-7.69*v+1.26*t
            swell=sin(phase+u*.84)
            side=u*wid*.5*(1-.13*v)+.71*v*cos(.51*t+v*11+k)
            normal=wid*(.093*sin(u*8.84+v*5+1.61*t)+.14*swell)*(.11+.89*v)+2*v*sin(phase*.4+k)
            return (x+side*cos(a)+normal*sin(a)-v*v*(6.2+.96*swell),y-side*sin(a)+normal*cos(a)+v*v*1.97,height-v*drop+v*v*(1.32+.72*sin(phase)+.43*cos(u*3.14)))
        for u in (-1,1):
            p=pt(u,0,0);g.beam(p,(p[0],p[1],113),.11,.11,st.bronze)
        g.beam(pt(-1.25,0,0),pt(1.25,0,0),.217,.233,st.gold)
        fr=st.Mesh()
        uvs=[(j/9-1,i/66) for i in range(67) for j in range(19)]
        fr.verts([pt(u,v,0) for u,v in uvs])
        for i in range(66):
            for j in range(18):
                h=i*19+j
                m=trim if (j in [1,16] or i in [1,4,61,63]) else (silk if s else red)
                fr.face((h,h+1,h+20,h+19),m,True)
        flag=fr.finish('天风 • 长幡')
        flag.shape_key_add(name='初曳')
        for i in range(1,11):
            key=flag.shape_key_add(name='风起 %02d'%i)
            for vert,(u,v) in zip(key.data,uvs):vert.co=pt(u,v,i*.87)
            for j in (-1,0,1):
                key.value=float(j==0);key.keyframe_insert(data_path='value',frame=1+72*(i+j))
    # Exposed cross beams and narrow details against the shaded ceiling.
    for y in (87,162.5):
        for z,th,d,m in [(105.6,1.43,3.1,st.teak),(104.73,.46,3.27,st.jade),(104.43,.16,3.18,st.gold),(106.5,.27,3.53,st.bronze)]:
            g.box((7,y,z),(271,d,th),m)
        for i in range(134):
            x=7+2*(i-66.5)
            g.box((x,y,107.3),(.424,5.6,2.11),st.red2)
            if not i%2:
                g.box((x,y,109.7),(1.4,7.37,3.69),st.teak)
            if not i%4:
                g.lathe((x,y,104.44),[(-1.22,.094),(-1.01,.203),(-.74,.151),(0,.071)],st.gold,8)
    g.finish('风幡 • 悬杆与檐檩')
