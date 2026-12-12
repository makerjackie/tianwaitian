"""Model a sculpted cloud bank under the advecting true volume. Blender only."""
from math import sin,cos
import bpy
from mathutils import Vector,noise

def build(st):
    # A continuous, displaced surface under the scattering layer allows long
    # diagonal shadows at dawn even beyond Eevee's volume integration range.
    mat=bpy.data.materials.new('积云 • scattering base')
    st.tree(mat); n=st.node; inp=st.inp
    c=n('NewGeometry',-1050,0)
    field=st.fbm(c.outputs['Position'],.45,5,-740,0)
    r=st.ramp(field,[(.22,(.38,.49,.71)),(.49,(.72,.79,.97)),(.76,(1,.96,.91))],-500,30)
    p=n('BsdfPrincipled',110,10)
    inp(p,'Base Color',r); inp(p,'Roughness',1);inp(p,'Specular IOR Level',.06)
    inp(p,'Emission Color',(.37,.437,.51,1));inp(p,'Emission Strength',.76)
    b=n('Bump',-230,-150);inp(b,'Strength',.39);inp(b,'Distance',.4);inp(b,'Height',field);inp(p,'Normal',b.outputs[0])
    o=n('OutputMaterial',430,0);inp(o,0,p.outputs[0])
    n=660
    def dist(i):
        x=(i-n//2)/(n//2)
        return x*(218+587*x**4)
    grid=[dist(i) for i in range(n+1)]
    V=[];F=[]; N=n+1
    for j,v in enumerate(grid):
        y=112+v
        for i,x in enumerate(grid):
            a=noise.noise(Vector((x*.0118,y*.0118,7.6)))
            b=noise.fractal(Vector((x*.041,y*.041,.48)),1.04,2.19,5)
            d=noise.noise(Vector((x*.077,y*.077,11.7)))
            h=-17.4+4.4*a+3.2*b+.95*d
            V.append((x,y,h))
            if i and j:
                t=j*N+i;F.append((t-N-1,t-N,t,t-1))
    data=bpy.data.meshes.new('Cloud field • 1.61 km')
    data.from_pydata(V,[],F);data.materials.append(mat)
    data.polygons.foreach_set('use_smooth',[True]*len(F));data.update()
    ob=st.place('曙色 • 起伏的云顶',data)
    for f,x in [(1,0),(720,-17)]:
        ob.location.x=x;ob.keyframe_insert('location',frame=f)
