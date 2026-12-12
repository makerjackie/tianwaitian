"""Build a WebGL display mesh from the open Tianwaitian.blend without rendering.

blender -b build/Tianwaitian.blend --python-exit-code 1 -P webmesh.py
The only output is web/art/palace.dat beside the blend file. No scene
edits or calls to operators. Positions stay in the Blender Z-up world frame.
"""
from collections import Counter
from pathlib import Path
import gzip
import hashlib
import json
import struct

import bpy
import numpy as np


OUT = Path(bpy.data.filepath).parent / 'web' / 'art' / 'palace.dat'
VERT = np.dtype([('xyz','<i2',(3,)), ('normal','i1',(3,)), ('rgb','u1',(3,))])
assert VERT.itemsize == 12
BUDGET = 875000
EXCLUDE = ('流云','湿空气','云峰','起伏的云顶','西海','山巅','斜阳','台基 • 崖柏')
# Nominal unlit sRGB. Material.diffuse_color is Blender-linear and is used
# for the remaining, unique materials. These values preserve the hierarchy
# of the procedural finishes without baking camera-relative lighting.
PALETTE = {
    '01 辰砂':(139,48,30),'辰砂漆 • 日晒':(120,39,27),'辰砂漆 • 桐油':(146,46,31),
    '02 乌木':(76,46,30),'03 锤揲':(230,169,78),'04 铜绿':(77,99,89),
    '05 黛青':(49,73,84),'06 汉白':(190,177,156),'07 旧青':(136,132,122),
    '08 雨后':(75,81,83),'09 纱灯':(255,203,125),'10 窗纱':(205,127,60),
    '11 峰岩':(102,113,113),'12 石绿':(47,105,95),'13 山色':(49,79,60),
    'QY.Pine.Bark':(82,57,39),'QY.Pine.Needles':(35,71,57),
    '经阁 • 云母窗':(249,182,91),'经阁 • 灯影':(158,88,47),'悬阁':(255,202,118),
    '风幡 • 旧绛':(150,44,29),'风幡 • 素缯':(188,149,98)
}
# Original ring width and target sampling for the figures. This retains each
# robe, sleeve, torso, head, belt and hair silhouette using actual mesh points.
CLOTH = {
    'pleated train':(144,10,19),'flowing sleeve':(64,8,11),
    'blouse':(92,7,14),'wrapped belt':(96,2,14),'neck':(32,4,7),
    'profile':(64,7,10),'swept hair':(100,6,11),'topknot':(56,5,8),
    'chignon':(48,4,7),'shoe':(32,4,7),'inner cuff':(32,4,6),
    'unbound hair':(8,5,4)
}


def colour(material):
    if not material:
        return (120,99,81)
    for key,rgb in PALETTE.items():
        if material.name.startswith(key):
            return rgb
    c = np.clip(np.asarray(material.diffuse_color[:3]),0,1)
    return np.rint(255*np.where(c<=.0031308,12.92*c,1.055*c**(1/2.4)-.055))


def attr(seq,key,width=1,dtype=np.int32):
    a = np.empty(len(seq)*width,dtype=dtype)
    seq.foreach_get(key,a)
    return a.reshape(-1,width) if width>1 else a


def unit(v):
    return v / np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))


def parts(count,tri):
    """Union-find by parallel pointer jumping. Never discard a few arbitrary
    triangles from a connected surface when reducing the transfer budget."""
    roots = np.arange(count,dtype=np.int32)
    for _ in range(64):
        a,b,c = roots[tri].T
        m = np.minimum(np.minimum(a,b),c)
        if np.all(a==m) and np.all(b==m) and np.all(c==m):
            break
        for q in (a,b,c):
            np.minimum.at(roots,q,m)
        roots = roots[roots[roots]]
    else:
        raise RuntimeError('component convergence failed')
    _,part,n = np.unique(roots,return_inverse=True,return_counts=True)
    return part.ravel(),n


def sample_axis(old,new,loop=False):
    # Map neighbours to identical vertices rather than deleting faces: after
    # removal of collapsed triangles, both sides of each edge still meet.
    if loop:
        return np.rint((np.rint(np.arange(old)*new/old)%new)*old/new).astype(int)%old
    return np.rint(np.rint(np.arange(old)*(new-1)/(old-1))*(old-1)/(new-1)).astype(int)


def canopy(co):
    """Replace 90,000 needle triangles with lobed hulls fitted to each
    authored branch tier. Four XY cells retain the actual tier's breakup."""
    verts,tri = [],[]
    tier_size = 10*6*5*20*3
    if len(co)%tier_size:
        raise ValueError('Unexpected pine needle layout')
    for row in co.reshape(-1,tier_size,3):
        tips = row[1::6]
        means = np.quantile(tips[:,0],[.12,.38,.62,.88])
        centers = np.column_stack((means,np.full(4,np.mean(tips[:,1]))))
        for _ in range(4):
            idx = ((tips[:,None,:2]-centers[None])**2).sum(2).argmin(1)
            for j in range(4):
                if np.any(idx==j):
                    centers[j] = np.mean(tips[idx==j,:2],0)
        for j in range(4):
            p = tips[idx==j]
            if len(p)<7:
                continue
            mid = np.mean(p,0)
            lo,hi = np.percentile(p[:,2],[4,97])
            k = len(verts)
            verts.extend([(*mid[:2],lo),(*mid[:2],hi)])
            for a in np.arange(8)*(np.pi/4):
                v = np.array((np.cos(a),np.sin(a)))
                r = np.percentile((p[:,:2]-mid[:2])@v,97)*1.13
                verts.append((*(mid[:2]+v*r),mid[2]+.039*np.sin(3*a+j)))
            for a in range(8):
                left,right = k+2+a,k+2+(a+1)%8
                tri.extend(((k+1,left,right),(k,right,left)))
    return np.array(verts),np.asarray(tri,dtype=np.int32)


def simplify(mesh,kind,clothing=None):
    co = attr(mesh.vertices,'co',3,np.float32)
    if kind=='needles':
        co,t = canopy(co)
        return co,t,np.zeros(len(t),int),np.ones(len(t),bool),np.full(len(t),1e6)
    mesh.calc_loop_triangles()
    t = attr(mesh.loop_triangles,'vertices',3)
    pi = attr(mesh.loop_triangles,'polygon_index')
    if not len(t):
        return None
    slot = attr(mesh.polygons,'material_index')[pi]
    smooth = attr(mesh.polygons,'use_smooth',dtype=np.bool_)[pi]
    part,count = parts(len(co),t)
    group = part[t[:,0]]
    n = len(count)
    ntri = np.bincount(group,minlength=n)
    degree = np.zeros(n,dtype=np.int32)
    np.maximum.at(degree,group,2+np.bincount(pi)[pi])
    order = np.argsort(part,kind='stable')
    offsets = count.cumsum()-count
    remap = np.arange(len(co),dtype=np.int32)
    keep = np.ones(n,dtype=bool)
    lock = np.zeros(n,dtype=bool)

    def grid(ids,width,rows_out,cols_out,wrap=True,tip=False):
        if len(ids)==0:
            return
        size = count[ids[0]]-int(tip)
        if size%width or size//width<2:
            return
        rows = size//width
        old = order[offsets[ids,None]+np.arange(size)]
        jj = sample_axis(width,min(cols_out,width),wrap)
        ii = sample_axis(rows,min(rows_out,rows))
        new = (ii[:,None]*width+jj[None]).ravel()
        remap[old] = old[:,new]

    if kind=='person':
        grid(np.array([0]),*clothing)
        lock[:] = True
    elif kind in ('dragon','carving'):
        # Distinguish the central procession from the far, outer shafts.
        # Scales are nine-pointed fans with a raised centre. Preserve the
        # highlight on each face while remapping the contour to four points.
        fine = kind=='carving'
        scales=(count==10)&(ntri==9)
        keep=(count>=(25 if fine else 56)) & (ntri>23)
        g=np.flatnonzero(keep[part])
        cells=np.floor(co[g]/(.051 if fine else .1)).astype(np.int32)
        _,first,inv=np.unique(np.column_stack((part[g],cells)),axis=0,
                              return_index=True,return_inverse=True)
        remap[g]=g[first[inv.ravel()]]
        keep &= np.bincount(part[g[first]],minlength=n)>=(7 if fine else 8)
        if fine:
            keep |= scales
            rings=order[offsets[scales,None]+np.arange(1,10)]
            remap[rings]=rings[:,sample_axis(9,5,True)]
        lock=keep
    elif kind=='island':
        for k in np.unique(count):
            ids = np.flatnonzero(count==k)
            if k==104*35:
                grid(ids,104,14,42)
            elif k==44*29+1:
                grid(ids,44,8,14,tip=True)
            elif k==22*16+1:
                grid(ids,22,7,12,tip=True)
        lock[:] = True
    elif kind=='wood':
        keep = count>60
        for k in np.unique(count[keep]):
            ids = np.flatnonzero(count==k)
            if k%48==0 and k>1500:
                grid(ids,48,35,9)
            else:
                grid(ids,12,6,5)
        lock[:] = True
    elif kind=='roof':
        # Main roof is a contiguous (eave samples x 14) ruled grid. Preserve
        # all four hips and their end points. Tile rolls are separate tubes.
        for k in np.unique(count[count>=32*14]):
            ids = np.flatnonzero(count==k)
            if k%14==0:
                grid(ids,14,min(47,k//14),10,False)
                lock[ids] = True
        # Reintroduce the cylindrical tiles on large roofs as tapered ridges.
        ridges=np.flatnonzero(count==84)
        grid(ridges,6,7,3)
        if len(ridges)>500:
            lock[ridges[::2]]=True
        keep &= (count!=16)
        lock |= count==126
    elif kind=='banner':
        grid(np.array([0]),19,14,6,False)
        lock[:] = True
    else:
        # Lathed pillars, mouldings and tubes are capped with an n-gon in
        # stage.Mesh. The cap degree recovers the angular stride exactly.
        rings = (degree>5)&(count%np.maximum(degree,1)==0)&(count>=degree*2)
        for k,w in np.unique(np.column_stack((count[rings],degree[rings])),axis=0):
            ids = np.flatnonzero((count==k)&(degree==w))
            if w>=24:
                grid(ids,w,k//w,48 if w>=64 else 18)
            elif k//w>14:
                grid(ids,w,60 if k//w>100 else 12,6)
        if kind=='gate':
            lock |= (count==8) | (count>1000)
        if kind=='bridge':
            lock |= count==4
        if kind in ('walk','windows','rail','stairs','bridge'):
            lock[:]=True
        if kind in ('cloister','walk'):
            lock |= (count>=28) & (degree<=4)
        if kind=='deck':
            # Paving slab boxes sit on top of an unbroken stone base. The top
            # faces carry their projected footprint; keep the actual base.
            slabs = (count==8)&(ntri==12)
            lo = np.full(n,np.inf)
            hi = np.full(n,-np.inf)
            np.minimum.at(lo,part,co[:,2])
            np.maximum.at(hi,part,co[:,2])
            tiles = slabs & (np.abs(hi-lo-.256)<.003)
            ok = (~tiles[group]) | (co[t,2].min(1)>hi[group]-.002)
            t,group,slot,smooth = (a[ok] for a in (t,group,slot,smooth))
            lock[:] = True

    t = remap[t]
    ok = keep[group] & (t[:,0]!=t[:,1]) & (t[:,1]!=t[:,2]) & (t[:,2]!=t[:,0])
    t,group,slot,smooth = (a[ok] for a in (t,group,slot,smooth))
    if not len(t):
        return None
    if kind=='island':
        # These bases end below the cloud volume in the film. Enclose the
        # bottom with a fan through the original lowest perimeter, so orbital
        # views from below never see through the mountain.
        centers,extra,which = [],[],[]
        for j,size in enumerate(count):
            if size==104*35:
                first,stride = offsets[j]+104*34,104
            elif size==44*29+1:
                first,stride = offsets[j],44
            elif size==22*16+1:
                first,stride = offsets[j],22
            else:
                continue
            ids = remap[order[first:first+stride]]
            ids = ids[ids!=np.roll(ids,1)]
            center = len(co)+len(centers)
            centers.append(co[ids].mean(0))
            extra.extend((center,b,a) for a,b in zip(ids,np.roll(ids,-1)))
            which.extend([j]*len(ids))
        if extra:
            co = np.vstack((co,centers))
            t = np.vstack((t,extra))
            group = np.concatenate((group,which))
            slot = np.concatenate((slot,np.full(len(extra),slot[-1],int)))
            smooth = np.concatenate((smooth,np.zeros(len(extra),bool)))
    points = co[t]
    areas = np.linalg.norm(np.cross(points[:,1]-points[:,0],points[:,2]-points[:,0]),axis=1)*.5
    area = np.bincount(group,areas,minlength=n)
    # Whole connected components compete for the remaining triangle budget.
    # Ties share the same threshold, preserving repeated architectural motifs.
    cost = np.bincount(group,minlength=n)
    score = area / np.maximum(cost,1)**.78
    factor = {'walk':2.4,'cloister':1.4,'roof':.79,'dragon':260.,
              'gate':4.,'bridge':2.,'stairs':1.35,'main':1.45}.get(kind,1.)
    score *= factor
    score[lock | (area>95)] = 1e6
    return co,t,slot,smooth,score[group]


def classify(ob):
    name = ob.name
    if any(s in name for s in EXCLUDE):
        return None,None
    if ob.parent and 'costume' in ob.parent:
        for key,spec in CLOTH.items():
            if '.'+key in name:
                if key=='unbound hair' and name.endswith(('1','2','4','5','7','8')):
                    return None,None
                return 'person',spec
        return None,None
    for stem,group in (
            ('.Boughs','wood'),('.Sprays','needles'),('蟠螭','dragon'),
            ('云根','island'),('风化岩角','island'),('入云岩脚','island'),
            ('飞檐 • 筒瓦','roof'),('重檐大殿','main'),('天开','gate'),
            ('朱廊 •','rail'),('对岸 •','rail'),('天柱 •','walk'),('登楼','walk'),('藏经','cloister'),('金窗','windows'),
            ('凌波','bridge'),('玉带桥','bridge'),('天风','banner'),('望柱','stairs'),
            ('地面','deck'),('侧台','deck'),('归望台','deck'),('庑 •','deck')):
        if stem in name:
            return group,None
    return 'ornament',None


def pack(ob,source,kind):
    co,t,slot,sm,score = source
    mat = np.asarray(ob.matrix_world,dtype=np.float64)
    world = co@mat[:3,:3].T+mat[:3,3]
    if not np.isfinite(world).all() or np.max(np.abs(world))>=511.99:
        raise ValueError('Coordinates outside protocol: '+ob.name)
    p = np.rint(world*64).astype(np.int16)
    q = p[t].astype(np.float64)
    raw = np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    ok = np.any(raw!=0,axis=1)
    t,raw,slot,sm,score = (a[ok] for a in (t,raw,slot,sm,score))
    if not len(t):
        return None
    normal = unit(raw)
    vn = np.zeros_like(world)
    for j in range(3):
        np.add.at(vn,t[sm,j],normal[sm])
    vn = unit(vn)
    cn = np.broadcast_to(normal[:,None,:],(len(t),3,3)).copy()
    if np.any(sm):
        temp = vn[t[sm]]
        cn[sm] = np.where((np.linalg.norm(temp,axis=2)>.5)[:,:,None],temp,cn[sm])
    palette = np.array([colour(m) for m in ob.data.materials] or [(128,128,128)],float)
    # Colour variation is in world space and view-independent. No diffuse
    # lighting, atmospheric perspective or shadow terms are included.
    x,y,z = world.T
    grain = np.sin(x*.43+y*.31+z*.119)*np.cos(y*.56-z*.18+x*.03)
    amp = .126 if kind in ('island','needles','wood') else .048
    tint = np.rint(grain*amp*32)/32+1
    rgb = palette[slot,None,:]*tint[t][...,None]
    buff = np.empty((len(t),3),dtype=VERT)
    buff['xyz'] = p[t]
    buff['normal'] = np.rint(cn*127).astype(np.int8)
    buff['rgb'] = np.clip(np.rint(rgb),0,255).astype(np.uint8)
    return buff,score


def export():
    bpy.context.view_layer.update()
    chunks,rank,labels = [],[],[]
    objects = Counter()
    cache = {}
    for ob in bpy.context.scene.objects:
        if ob.type!='MESH' or ob.hide_render or not ob.data.polygons:
            continue
        kind,clothing = classify(ob)
        if not kind:
            continue
        if kind=='dragon' and abs(ob.matrix_world.translation.x-7)<28 and ob.matrix_world.translation.y>90:
            kind='carving'
        key = (ob.data.as_pointer(),kind)
        if key in cache:
            source = cache[key]
        else:
            source = simplify(ob.data,kind,clothing)
            if ob.data.users>1:
                cache[key] = source
        if source is None:
            continue
        data = pack(ob,source,kind)
        if data is None:
            continue
        buff,score = data
        chunks.append(buff)
        rank.append(score)
        labels.append(kind)
        objects[kind]+=1
    scores = np.concatenate(rank)
    limit = min(BUDGET,len(scores))
    while True:
        threshold = np.partition(scores,len(scores)-limit)[len(scores)-limit]
        counts = Counter()
        packet = []
        for buff,priority,kind in zip(chunks,rank,labels):
            selected = buff[priority>=threshold]
            if len(selected):
                counts[kind]+=len(selected)
                packet.append(selected)
        triangles = np.concatenate(packet)
        body = struct.pack('<I',triangles.size)+triangles.tobytes()
        archive = gzip.compress(body,compresslevel=6,mtime=0)
        if len(archive)<=8_200_000 or limit<235000 or threshold>=1e6:
            break
        limit = int(limit*.88)
    assert len(archive)<15_000_000, 'Web mesh exceeds hard limit'
    assert len(body)==4+triangles.size*12 and triangles.size%3==0
    assert gzip.decompress(archive)==body
    normal_len = np.linalg.norm(triangles['normal'].astype(float),axis=2)/127
    assert normal_len.min()>.98 and normal_len.max()<1.02
    essential = ('main','roof','bridge','gate','cloister','walk','person',
                 'wood','needles','dragon','island','deck','stairs','windows')
    absent = [k for k in essential if counts[k]==0]
    assert not absent, 'Missing sections '+str(absent)
    OUT.parent.mkdir(parents=True,exist_ok=True)
    tmp = OUT.with_suffix('.dat.part')
    tmp.write_bytes(archive)
    assert tmp.read_bytes()==archive
    tmp.replace(OUT)
    xyz = triangles['xyz'].reshape(-1,3)
    metrics = dict(file=OUT.name,triangles=len(triangles),vertices=triangles.size,
        vertex_stride=VERT.itemsize,raw=len(body),gzip=len(archive),
        sha256=hashlib.sha256(archive).hexdigest(),pieces=objects,faces=counts,
        bounds_m=[(xyz.min(0)/64).tolist(),(xyz.max(0)/64).tolist()],
        normal_length=[float(normal_len.min()),float(normal_len.max())])
    print('WEBMESH '+json.dumps(metrics,ensure_ascii=False),flush=True)


if __name__=='__main__':
    export()
