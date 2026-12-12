"""Audit static mesh clearance at the optical centre along every flight segment."""
import bpy, json, csv, math
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(bpy.data.filepath).parent
with (root/'notes'/'flight.csv').open(encoding='utf-8',newline='') as stream:
    pts=[Vector(tuple(float(row[k]) for k in ('x','y','z'))) for row in csv.DictReader(stream)]
scene=bpy.context.scene;scene.frame_set(1)
best=[(999,'') for p in pts];hits=[];count=0
for ob in scene.objects:
    if ob.type!='MESH' or ob.hide_render:continue
    if any(t in ob.name for t in ('湿空气','流云','云峰','起伏的云顶','飞絮','丹顶','鹤')):continue
    w=ob.matrix_world.copy()
    bb=[w@Vector(p) for p in ob.bound_box]
    low=[min(v[k] for v in bb)-6 for k in range(3)];high=[max(v[k] for v in bb)+6 for k in range(3)]
    ii=[i for i,p in enumerate(pts) if all(low[k]<p[k]<high[k] for k in range(3))]
    if not ii:continue
    count+=1
    tree=BVHTree.FromPolygons([w@v.co for v in ob.data.vertices],[tuple(p.vertices) for p in ob.data.polygons])
    for i in ii:
        result=tree.find_nearest(pts[i],6)
        if result[-1]!=None and result[-1]<best[i][0]:best[i]=(result[-1],ob.name)
        if i>0:
            d=pts[i]-pts[i-1]
            if tree.ray_cast(pts[i-1],d.normalized(),d.length)[0]!=None:hits.append([i+1,ob.name])
    del tree
report=dict(meshes=count,frames=len(pts),crossings=hits,closest=sorted([dict(frame=i+1,clearance_m=d,object=n) for i,(d,n) in enumerate(best)],key=lambda x:x['clearance_m'])[:10])
(root/'notes/clearance.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(report)
