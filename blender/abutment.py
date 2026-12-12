"""Masonry and granite under the bridge and the south stair. All new work below the approach."""
from random import Random
def build(st):
    import peaks
    rng=Random(5717)
    g=st.Mesh()
    rock=peaks._Batch()
    def spur(x,y,h,rx,ry):
        peaks._outcrop(rock,rng,x,y,h,rx,ry,rng.uniform(-.37,.32),True)
    # Bridge springing begins at z=-6. Carry arch thrust into a stepped foundation.
    for s in (-1,1):
        x=7+s*45
        g.box((x,49,-29.4),(38.1,8.24,44.0),st.grey)
        for j in range(4):
            g.box((x,49,-7.6-j*2.18),(38.45+.83*j,8.6+.71*j,.61),st.grey)
        for i in range(6):
            xx=7+s*(27.2+i*6.3)
            g.box((xx,49,-30.9),(5.87,10.21,31.35),st.grey)
            g.box((xx,49,-13.63),(6.01,10.55,3.81),st.grey)
            spur(xx,44+rng.uniform(-1.5,2),rng.uniform(-6.4,-.89),rng.uniform(3.6,6.74),rng.uniform(3.52,6.66))
            spur(xx,53.66,rng.uniform(-8,-3),4.46,5.11)
    # The plinth backs the front flight of 38 steps. It has a complete footing.
    g.box((7,66,-32.58),(29.76,8.9,34),st.grey)
    for x in [-6.4,-1.9,2.6,7.1,11.6,16.1,20.6]:
        g.box((x,61.5,-27.35),(3.45,2.71,28.93),st.grey)
        for h,w in [(-12.84,3.9),(-13.31,3.77),(-14.28,3.51),(-15.79,3.94)]:
            g.box((x,61.5,h),(w,3.05,.29),st.stone if h==-13.31 else st.grey)
        for s in (-1,1):
            g.beam((x,61.03,-12.82),(x+s*1.91,61.03,-12.06),.694,1.04,st.grey)
        spur(x,61.41,rng.uniform(-13.78,-9.2),rng.uniform(2.3,3.79),rng.uniform(2.21,3.96))
    for x in [-7.98,22.16]:
        spur(x,65,-6.7,5.2,5.7)
        spur(x,60,-8.7,3.65,3.56)
    g.finish('玉带桥 • 砌石拱脚',.036)
    rock.finish('玉带桥 • 入云岩脚',st.G,st.rock)
