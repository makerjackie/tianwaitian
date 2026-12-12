import {makeRide} from './ride.js'
// Blender Z-up, metres, unlit sRGB. Geometry, shadow and cloud passes run at
// independent cadences so resting on a composition does not redraw the palace.
const TAU = Math.PI * 2
const clamp = (x, lo, hi) => Math.max(lo, Math.min(hi, x))
const dot = (a,b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
const normalize = a => a.map(x => x / Math.hypot(...a))
const cross = (a,b) => [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]

const VIEWS = [
  // focus, radius, azimuth, elevation, half vertical FOV tangent, sweep
  [[7,123,120], 477,.584,.226,.437,Infinity],
  [[7,145,24], 67,-.086,-.218,.511,.272],
  [[61,155,55.5], 73,2.85,-.164,.421,.83]
]
// Physical light, upper sky, horizon, skylight, cloud shadow, cloud highlight.
const LIGHTS = [
  [[-.844,-.392,.296],[2.92,1.82,.875],[.011,.046,.136],[.235,.357,.518],[.425,.547,.739],[.069,.133,.235],[1.27,1.11,.796]],
  [[.934,.346,.155],[3.32,1.45,.52],[.047,.044,.132],[.686,.251,.161],[.367,.304,.46],[.143,.097,.177],[1.52,.651,.324]],
  [[-.54,.84,.39],[.33,.454,.83],[.004,.009,.033],[.083,.138,.257],[.104,.151,.266],[.023,.042,.102],[.198,.319,.539]]
]

async function readMesh() {
  let bytes
  try {
    const res = await fetch(new URL('./art/palace.dat',import.meta.url))
    if (!res.ok) throw new Error(String(res.status))
    bytes = await res.arrayBuffer()
  } catch {
    throw new Error('未能读取天空宫殿模型，请检查网络后重试。')
  }
  let view = new DataView(bytes)
  if (view.byteLength>=2 && view.getUint16(0)===0x1f8b) {
    if (!globalThis.DecompressionStream) throw new Error('浏览器无法解压模型，请更新浏览器后再试。')
    try {
      const unpacked = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
      bytes = await new Response(unpacked).arrayBuffer()
      view = new DataView(bytes)
    } catch {
      throw new Error('三维模型解压失败，请重新载入。')
    }
  }
  const count = bytes.byteLength>=4 ? view.getUint32(0,true) : 0
  if (!count || count%3 || count*12+4!==bytes.byteLength) throw new Error('三维模型数据不完整，请刷新后重试。')
  return {count,buffer:new Uint8Array(bytes,4)}
}

const HEADER = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
precision highp sampler3D;
precision highp sampler2DShadow;
`
const TRIANGLE = HEADER+`
out vec2 uv;
void main(){
  vec2 p=vec2(float((gl_VertexID<<1)&2),float(gl_VertexID&2));
  uv=p; gl_Position=vec4(p*2.-1.,0.,1.);
}`

const SHADOW_V = HEADER+`
layout(location=0) in vec3 xyz;
uniform mat4 lightMatrix;
void main(){gl_Position=lightMatrix*vec4(xyz/64.,1.);}
`

const MESH_V = HEADER+`
layout(location=0) in vec3 xyz;
layout(location=1) in vec3 n;
layout(location=2) in vec3 color;
uniform mat3 basis;
uniform vec3 eye;
uniform vec2 lens;
out vec3 pos,normal,pigment;
void main(){
  pos=xyz/64.; normal=n; pigment=color;
  vec3 v=transpose(basis)*(pos-eye);
  // Forward is +Z in this local basis. Near .45 m, far 2400 m.
  gl_Position=vec4(v.xy/lens,1.00037507*v.z-.90016878,v.z);
}`

const COMMON = `
uniform vec3 eye,sun,key,zenith,horizon,fill,baseCloud,topCloud;
uniform float night;
uniform sampler3D noiseVolume;
uniform vec2 lens;
uniform mat3 basis;
float sat(float x){return clamp(x,0.,1.);}
vec3 ray(vec2 uv){return normalize(basis*vec3((2.*uv-1.)*lens,1.));}
float distanceAt(float d, vec3 rd){
  return .90016878/max(.000001,(1.00037507-(2.*d-1.))*dot(rd,basis[2]));
}
float noiseAt(vec3 p){return textureLod(noiseVolume,p,0.).x;}
vec3 encodeHDR(vec3 c){return sqrt(max(c,vec3(0.))/(1.+max(c,vec3(0.))));}
vec3 decodeHDR(vec3 e){return (e*e)/max(vec3(.014),1.-e*e);}
`

const MESH_F = HEADER+COMMON+`
in vec3 pos,normal,pigment;
uniform sampler2DShadow shadow;
uniform mat4 lightMatrix;
uniform float texel;
out vec4 frag;

float visibility(vec3 n,float ndl){
  vec3 q=(lightMatrix*vec4(pos+n*(.11+.19*(1.-ndl)),1.)).xyz*.5+.5;
  if(any(lessThan(q,vec3(0.)))||any(greaterThan(q,vec3(1.)))) return 1.;
  q.z-=.000085;
  vec2 d=vec2(1.04,.56)*texel;
  float shade=texture(shadow,q)*2.;
  shade+=texture(shadow,q+vec3(d,0.))+texture(shadow,q-vec3(d,0.));
  d=vec2(d.y,-d.x);
  shade+=texture(shadow,q+vec3(d,0.))+texture(shadow,q-vec3(d,0.));
  return shade/6.;
}
float nearTone(vec3 c,vec3 target,float w){
  return 1.-smoothstep(.018,w,length(c-target/255.));
}
void main(){
  vec3 v=eye-pos;
  float dist=length(v); v/=dist;
  vec3 n=normalize(normal);
  if(dot(v,n)<0.) n=-n;
  float facing=sat(dot(n,v));
  float ndl=sat(dot(n,sun));
  float shade=visibility(n,ndl);
  vec3 a=pigment;
  float gild=nearTone(a,vec3(230,169,78),.104)
             +nearTone(a,vec3(185,128,73),.089)
             +nearTone(a,vec3(244,222,158),.078);
  gild=sat(gild);
  float paper=nearTone(a,vec3(205,127,60),.081)+nearTone(a,vec3(158,88,47),.054)*.34;
  float lantern=nearTone(a,vec3(255,203,125),.076)+nearTone(a,vec3(249,182,91),.071);
  float lacquer=smoothstep(.25,.52,a.r)*smoothstep(1.7,2.35,a.r/(a.g+.001));
  float stone=1.-smoothstep(.031,.124,abs(a.r-a.b));
  // Radial strokes of tinted lacquer over a darker, irregular timber grain.
  vec3 grainCoord=pos*mix(vec3(.038),vec3(.038,.038,.003),lacquer);
  float curl=noiseAt(grainCoord*.31);
  vec3 q=grainCoord+vec3(.006,-.004,.0015)*curl;
  float rough=noiseAt(q)*.47+noiseAt(q*2.71)*.23+noiseAt(q*6.2)*.13+curl*.17-.5;
  float grain=.5+.5*sin((pos.x+pos.y)*12.+rough*17.+.21*pos.z);
  vec3 albedo=pow(a,vec3(2.2))*mix(vec3(1.),vec3(.63,.49,.34),lacquer);
  albedo*=1.+rough*mix(.48,1.18,lacquer)+lacquer*.068*(grain-.5);
  float sky=sat(n.z*.47+.55);
  float eave=(1.-smoothstep(92.,115.,pos.z))*(1.-smoothstep(38.,62.,abs(pos.y-125.)))
            *(1.-smoothstep(126.,159.,abs(pos.x-7.)));
  float room=1.-.41*eave;
  vec3 diff=albedo*(fill*(.29+sky*.69)*room+key*(shade*ndl*.80+.011));
  diff+=albedo*(key*vec3(1.,.61,.37)*(.022+.053*eave)+fill*.07*max(n.y,0.));
  vec3 r=reflect(-v,n);
  float sunAngle=sat(dot(r,sun));
  float fresnel=pow(1.-facing,4.);
  float gloss=.012+.035*lacquer;
  vec3 env=mix(horizon,zenith,smoothstep(.04,.80,r.z))*(.13+.72*sky);
  vec3 c=diff+key*shade*pow(sunAngle,53.+72.*lacquer)*gloss*5.;
  c+=env*(gloss+.16*fresnel)*room;
  float rim=pow(1.-facing,3.1)*smoothstep(-.36,.49,dot(n,sun));
  c+=vec3(1.,.674,.27)*key*rim*(.052+.138*shade);
  // Satin gold reflects a cold sky and a narrow broken band of warm cloud.
  // Separating this response from diffuse paint avoids flat yellow dragons.
  vec3 alloy=mix(vec3(.78,.344,.071),vec3(1.,.684,.27),sat(a.g-.21+rough*.71));
  float worldBand=exp(-abs(r.z+.17*rough-.057)*13.);
  float spec=pow(sunAngle,86.)*2.35+.27*pow(sunAngle,12.);
  float hammer=.60+.48*noiseAt(pos*.158)+.20*noiseAt(pos*.73);
  worldBand*=.48+.47*smoothstep(-.08,.235,rough);
  spec*=.74;
  vec3 metal=alloy*hammer*(vec3(.045,.032,.022)+fill*(.115+.25*sky)
          +key*(.155*ndl+spec+.33*rim)*shade
          +horizon*(.13+.55*fresnel)+worldBand*(.34+.88*sky)*mix(vec3(1.),fill,night));
  c=mix(c,metal,gild);
  // Repeated wood muntins on the unlit paper panels, filtered in screen space.
  vec2 st=vec2(abs(n.y)>abs(n.x)?pos.x:pos.y,pos.z)*vec2(1.81,.93);
  vec2 fw=clamp(fwidth(st),vec2(.001),vec2(.49));
  vec2 bars=smoothstep(vec2(.07)-fw*.62,vec2(.07)+fw*.62,abs(fract(st)-.5));
  float grid=mix(bars.x*bars.y,.71,smoothstep(.25,.48,max(fw.x,fw.y)));
  float screen=noiseAt(vec3(pos.xy*.0029,pos.z*.00091));
  c=mix(c,vec3(1.,.394,.118)*(.10+.55*screen)*(.24+.76*grid)*(1.+.56*night),sat(paper));
  c+=vec3(1.,.424,.107)*(2.22+1.16*night)*lantern;
  // Restrained reflected warmth low on the slate and the timber screens.
  float nearFloor=exp(-.11*abs(pos.z-6.));
  float pools=pow(.5+.5*cos(pos.y*.88+pos.x*.035),3.)*exp(-.053*abs(abs(pos.x-7.)-23.));
  c+=vec3(.144,.056,.011)*nearFloor*pools*(.32+sky)*(.5+night)*stone;
  // World-space ambient occlusion centred under the seven robes.
  if (n.z>.75 && pos.z<8.66 && pos.z>-.15) {
    float d=999.;
    if (abs(pos.z-6.)<.09) {
      d=min(distance(pos.xy,vec2(-4.8,104.82)),distance(pos.xy,vec2(-6.27,103.10)));
      d=min(d,distance(pos.xy,vec2(24.,167.)));
    } else if(pos.z>8.48) {
      d=min(distance(pos.xy,vec2(130.57,249.22)),distance(pos.xy,vec2(133.15,251.27)));
    } else if(pos.z<.08) {
      d=min(distance(pos.xy,vec2(-1.359,-.161)),distance(pos.xy,vec2(-3.51,2.271)));
    }
    c*=1.-.67*exp(-9.*d*d)-.25*exp(-1.58*d*d);
  }
  float forward=pow(sat(dot(-v,sun)),7.);
  vec3 air=mix(zenith,horizon,.23)+key*.043*forward;
  float haze=1.-exp(-dist*(.000145+.00011*forward));
  c=mix(c,air,haze);
  frag=vec4(encodeHDR(c),1.);
}`

// True skyline geometry, in metres beyond the compact palace data's range.
// Every ridge is drawn against the same camera depth as the principal set.
function crags(){
  const points=[], indices=[]
  let seed=17237463
  function rand(){
    seed=(Math.imul(1664525,seed)+1013904223)>>>0
    return seed/4294967296
  }
  function rock(x,y,h,w,angle,satellite){
    const n=satellite?11:21, m=satellite?9:16
    const phase=TAU*rand(),dx=(rand()-.5)*.76,dy=(rand()-.5)*.54
    const cos=Math.cos(angle), sin=Math.sin(angle)
    const start=points.length/3,grade=.49+rand()*.39
    const rim=Array.from({length:n},()=>.85+.29*rand())
    for(let j=0;j<=m;j++){
      const t=1-Math.pow(1-j/m,1.37)
      const taper=(1.28-.61*t)*Math.pow(Math.max(.00001,1-t**4),.29)
      for(let k=0;k<n;k++){
        const a=TAU*k/n+.065*t+.025*Math.sin(phase+t*9)
        const r=w*taper*(rim[k]+.069*Math.sin(3*a+phase)+.038*Math.cos(5*a+9*t)+.056*rand())
        const X=r*Math.cos(a)+dx*w*t, Y=r*Math.sin(a)*grade+dy*w*t
        const z=-51+(h+51)*t+r*(.14*Math.sin(a+phase)+.067*Math.sin(5*a+9*t))
        points.push(x+cos*X-sin*Y,y+sin*X+cos*Y,z)
        if(j){
          const q=start+j*n+k,b=start+j*n+(k+1)%n
          indices.push(q-n,b-n,b,q-n,b,q)
        }
      }
    }
  }
  function ridge(a,r,h,w){
    const x=7+r*Math.sin(a),y=125+r*Math.cos(a)
    const angle=-a+.36*(rand()-.5)
    rock(x,y,h,w,angle,false)
    for(let j=0;j<4;j++){
      const b=j*1.82+rand()*.66
      rock(x+w*.92*Math.cos(b),y+w*.91*Math.sin(b),
          h*(.32+.59*rand()),w*(.26+.36*rand()),angle+.29*rand(),true)
    }
  }
  for(const [a,h,w] of [[-.055,127,46],[.226,91,54],[.535,197,76],[.85,243,64],
         [1.54,166,92],[1.85,219,77],[2.2,114,50],[2.85,156,81],[3.19,128,62],
         [-2.6,257,100],[-2.29,96,47],[-1.87,146,71],[-1.48,242,73],
         [-1.21,186,67],[-.84,104,42],[-.36,207,76]])ridge(a,728+66*rand(),h,w)
  for(let layer=0;layer<2;layer++){
    const count=layer?24:17
    for(let k=0;k<count;k++){
      const a=TAU*(k+.25+rand()*.55)/count
      const distance=1040+layer*433+rand()*115
      const h=107+rand()*166+layer*61
      ridge(a,distance,h,65+rand()*93)
    }
  }
  // Average adjacent face normals to remove angular flat facets in the haze.
  const xyz=new Float32Array(points),faces=new Uint32Array(indices)
  const normals=new Float32Array(xyz.length)
  for(let i=0;i<faces.length;i+=3){
    const p=faces[i]*3,b=faces[i+1]*3,c=faces[i+2]*3
    for(let j=0;j<3;j++){
      const u=(j+1)%3,v=(j+2)%3
      const a=(xyz[b+u]-xyz[p+u])*(xyz[c+v]-xyz[p+v])-(xyz[b+v]-xyz[p+v])*(xyz[c+u]-xyz[p+u])
      normals[p+j]+=a;normals[b+j]+=a;normals[c+j]+=a
    }
  }
  return {xyz,faces,normals}
}

const ROCK_V = HEADER+`
layout(location=0) in vec3 position;
layout(location=1) in vec3 terrainNormal;
out vec3 faceNormal;
uniform mat3 basis;
uniform vec3 eye;
uniform vec2 lens;
out vec3 pos;
void main(){
  pos=position;
  faceNormal=normalize(terrainNormal);
  vec3 v=transpose(basis)*(pos-eye);
  gl_Position=vec4(v.xy/lens,1.00037507*v.z-.90016878,v.z);
}`
const ROCK_F = HEADER+COMMON+`
in vec3 faceNormal;
in vec3 pos;
out vec4 frag;
void main(){
  vec3 v=eye-pos;
  float t=length(v);
  vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
  if(dot(n,v)<0.) n=-n;
  vec3 smoothN=normalize(faceNormal);
  n=normalize(n*.21+.79*(dot(smoothN,v)<0.?-smoothN:smoothN));
  vec3 q=pos*vec3(.00176,.00176,.00036);
  float crack=.53*noiseAt(q)+.31*noiseAt(q*3.4)+.16*noiseAt(q*8.7);
  float distant=smoothstep(535.,1840.,t);
  float forward=pow(sat(dot(-v/t,sun)),6.);
  float mist=1.-smoothstep(23.,169.,pos.z+48.*(noiseAt(q*.25)-.5));
  float ndl=sat(dot(n,sun));
  vec3 stone=(fill*vec3(.039,.064,.084)+key*vec3(.068,.069,.061)*ndl)
             *(.52+.91*crack);
  vec3 air=mix(zenith,horizon,.64)+key*.053*forward;
  float haze=min(.96,.17+.57*distant+.53*mist);
  vec3 c=mix(stone,air,haze);
  c+=mix(horizon,topCloud,.15)*.16*mist;
  frag=vec4(encodeHDR(c),1.);
}`

const CLOUD_F = HEADER+COMMON+`
in vec2 uv;
out vec4 frag;
uniform float clock;
uniform sampler2D sceneDepth;
uniform int steps;
float mass(vec3 p){
  vec3 a=p*vec3(.00049,.00049,.000703);
  vec3 b=vec3(a.xy*mat2(1.83,1.1,-1.1,1.83),a.z*2.13);
  return .522*noiseAt(a)+.277*noiseAt(b)+.137*noiseAt(b.yzx*2.12)+.064*noiseAt(b.zxy*4.44);
}
float density(vec3 p){
  float clear=(1.-smoothstep(34.,58.,abs(p.y-125.)))*(1.-smoothstep(131.,168.,abs(p.x-7.)));
  vec3 q=p-vec3(clock*.72,-clock*.37,clock*.054);
  float shape=mass(q);
  float shore=smoothstep(82.,155.,length(p.xy-vec2(7.,125.)));
  float pool=1.-smoothstep(31.,83.,length(p.xy-vec2(131.,267.)));
  float roll=noiseAt(q*vec3(.000133,.000152,.00026));
  float crest=(shape-.5)*77.+(roll-.5)*28.-4.5-7.*clear+24.*shore-22.*pool;
  float launch=1.-smoothstep(18.,45.,length(p.xy-vec2(-8.,-10.)));
  crest=mix(crest,min(crest,.85),clear);
  crest=mix(crest,min(crest,-4.),launch);
  crest=mix(crest,min(crest,5.),pool);
  return smoothstep(-4.,7.,crest-p.z)*(.27+.69*shape);
}
void main(){
  vec3 d=ray(uv);
  float t=0.,stop=1910.;
  if(d.z<-.0001){
    t=max(0.,(eye.z-52.)/-d.z);
    stop=min(stop,(eye.z+42.)/-d.z);
  } else if(eye.z>52.){
    frag=vec4(0.);return;
  } else if(d.z>.0001) stop=min(stop,(52.-eye.z)/d.z);
  float z=texture(sceneDepth,uv).x;
  if(z<.999999) stop=min(stop,distanceAt(z,d));
  stop=min(stop,t+560.);
  if(stop<=t+.001){frag=vec4(0.);return;}
  float stride=(stop-t)/float(steps);
  float trans=1.;
  vec3 sum=vec3(0.);
  float forward=pow(sat(dot(d,sun)),5.);
  for(int i=0;i<26;++i){
    if(i>=steps||trans<.024)break;
    vec3 p=eye+d*(t+stride*.5);
    float rho=density(p);
    if(rho>.006){
      float occ=density(p+sun*8.)*.74+density(p+sun*21.)*.50;
      float illum=exp(-3.42*occ)*smoothstep(-32.,8.,p.z+11.);
      float edge=pow(1.-rho,2.)*forward;
      vec3 c=mix(baseCloud,topCloud,clamp(.025+.975*illum,0.,1.))
             +key*(.24*edge+.09*forward);
      c=mix(c,horizon,1.-exp(-t*.00066));
      float weight=1.-exp(-rho*stride*.167);
      sum+=trans*weight*c;
      trans*=1.-weight;
    }
    t+=stride;
  }
  frag=vec4(encodeHDR(sum),1.-trans);
}`

const FINAL_F = HEADER+COMMON+`
in vec2 uv;
out vec4 frag;
uniform sampler2D sceneColor,sceneDepth,vapour;
uniform vec2 pixel;
uniform float clock;
float hash(vec2 p){
  vec3 v=fract(p.xyx*vec3(.1031,.103,.0973));
  v+=dot(v,v.yzx+33.33);
  return fract((v.x+v.y)*v.z);
}
vec3 sky(vec3 d){
  float h=pow(sat(d.z+.014),.58);
  float r=length(d-sun);
  vec3 s=mix(horizon,zenith,smoothstep(.02,.85,h));
  vec3 p=d*vec3(.058,.063,.35)+vec3(clock*-.000051,0.,0.);
  float silk=.64*noiseAt(p)+.25*noiseAt(2.54*p)+.11*noiseAt(5.23*p);
  s=mix(s,horizon,smoothstep(.54,.83,silk)*.34*(1.-night));
  s+=key*(.018/(.038+r*r*1.82)+.009/(.009+r*r*5.4));
  s+=mix(key*2.9,vec3(1.89,2.16,2.52),night)*(1.-smoothstep(.016,.018,r));
  if(night>.5 && d.z>.05){
    vec2 st=vec2(atan(d.y,d.x),asin(clamp(d.z,-1.,1.)))*237.;
    float star=hash(floor(st));
    s+=vec3(.55,.67,.93)*smoothstep(.996,1.,star)*
       (1.-smoothstep(.015,.27,length(fract(st)-.5)))*smoothstep(.04,.34,d.z);
  }
  return s;
}
vec3 film(vec3 c){
  c=max(vec3(0.),c*mix(.68,.85,night));
  vec3 tone=clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);
  float gray=dot(tone,vec3(.2126,.7152,.0722));
  tone=mix(vec3(gray),tone,.924);
  tone+=vec3(.0014,.0027,.0053)*(1.-gray);
  return pow(max(vec3(0.),tone),vec3(1./2.2));
}
void main(){
  vec3 d=ray(uv);
  float z=texture(sceneDepth,uv).r;
  float depth=distanceAt(z,d);
  vec3 c;
  if(z>=.999999){
    c=sky(d);
  } else {
    vec3 src=texture(sceneColor,uv).rgb;
    // Smooth subpixel roof ridges and glowing window grids at distance.
    vec4 sides=vec4(pixel*.65,vec2(0.0));
    vec3 a=texture(sceneColor,uv+sides.xw).rgb;
    vec3 b=texture(sceneColor,uv-sides.xw).rgb;
    vec3 e=texture(sceneColor,uv+sides.wy).rgb;
    vec3 f=texture(sceneColor,uv-sides.wy).rgb;
    vec3 surrounding=.25*(a+b+e+f);
    float change=length(src-surrounding);
    float distant=smoothstep(64.,350.,depth);
    src=mix(src,surrounding,(.18+.36*distant)*smoothstep(.023,.16,change));
    c=decodeHDR(src);
    float occlusion=0.;
    vec3 glare=vec3(0.);
    float radius=clamp(850./depth,2.2,9.);
    // Local contact darkening with distance rejection on silhouette edges.
    for(int i=0;i<8;i++){
      float a=float(i)*2.39996;
      vec2 dir=vec2(cos(a),sin(a));
      vec2 q=uv+dir*pixel*radius*(.35+.12*float(i));
      float dd=depth-distanceAt(texture(sceneDepth,q).r,ray(q));
      occlusion+=smoothstep(.09,1.0,dd)*(1.-smoothstep(1.2,5.7,dd));
      vec3 halo=texture(sceneColor,uv+dir*pixel*(1.8+.93*float(i))).rgb;
      glare+=max(decodeHDR(halo)-1.16,vec3(0.));
    }
    c=c*(1.-.026*occlusion)+glare*.019;
  }
  vec4 nc=texture(vapour,uv);
  float height=eye.z+d.z*depth;
  float weight=z>=.999999 ? 1. : 1.-smoothstep(27.,52.,height);
  c=c*(1.-nc.a*weight)+decodeHDR(nc.rgb)*weight;
  float vig=dot(uv-.5,uv-.5);
  c*=1.-.56*vig;
  frag=vec4(film(c)+(hash(gl_FragCoord.xy)-.5)*.0037,1.);
}`

function shadowMatrix(sun) {
  const center=[8,129,73], right=normalize(cross([0,0,1],sun)), up=cross(sun,right)
  const m=new Float32Array(16)
  for(const [i,v,width] of [[0,right,251],[1,up,233],[2,sun,-392]]) {
    for(let j=0;j<3;j++) m[4*j+i]=v[j]/width
    m[12+i]=-dot(v,center)/width
  }
  m[15]=1
  return m
}

function makeRenderer(gl,mesh,small) {
  const g=gl
  const tracked=[]
  function allocate(type,...args) {
    const handle=g['create'+type](...args)
    if (!handle) throw new Error('显存不足，无法建立三维场景。')
    tracked.push([type,handle])
    return handle
  }
  const shader=(kind,source)=>{
    const sh=allocate('Shader',kind)
    g.shaderSource(sh,source)
    g.compileShader(sh)
    if(!g.getShaderParameter(sh,g.COMPILE_STATUS)){
      console.error(g.getShaderInfoLog(sh))
      throw new Error('显卡未能编译光影效果，请更新浏览器或启用硬件加速。')
    }
    return sh
  }
  const program=(vs,fs)=>{
    const p=allocate('Program')
    g.attachShader(p,shader(g.VERTEX_SHADER,vs))
    g.attachShader(p,shader(g.FRAGMENT_SHADER,fs))
    g.linkProgram(p)
    if(!g.getProgramParameter(p,g.LINK_STATUS)){
      console.error(g.getProgramInfoLog(p))
      throw new Error('无法载入三维场景的着色程序。')
    }
    const uniforms={}
    for(let i=0;i<g.getProgramParameter(p,g.ACTIVE_UNIFORMS);i++){
      const {name,type}=g.getActiveUniform(p,i)
      uniforms[name]=[g.getUniformLocation(p,name),type]
    }
    return (values)=>{
      g.useProgram(p)
      for(const [name,[loc,t]] of Object.entries(uniforms)){
        const v=values[name]
        switch(t){
          case g.FLOAT_MAT3:g.uniformMatrix3fv(loc,false,v);break
          case g.FLOAT_MAT4:g.uniformMatrix4fv(loc,false,v);break
          case g.FLOAT_VEC2:g.uniform2fv(loc,v);break
          case g.FLOAT_VEC3:g.uniform3fv(loc,v);break
          case g.FLOAT:g.uniform1f(loc,v);break
          default:g.uniform1i(loc,v)
        }
      }
    }
  }
  const shadowShader=program(SHADOW_V,HEADER+'void main(){}')
  const surface=program(MESH_V,MESH_F)
  const mountains=program(ROCK_V,ROCK_F)
  const clouds=program(TRIANGLE,CLOUD_F)
  const final=program(TRIANGLE,FINAL_F)
  const vao=allocate('VertexArray')
  g.bindVertexArray(vao)
  g.bindBuffer(g.ARRAY_BUFFER,allocate('Buffer'))
  g.bufferData(g.ARRAY_BUFFER,mesh.buffer,g.STATIC_DRAW)
  for(const [i,type,norm,offset] of [[0,g.SHORT,false,0],[1,g.BYTE,true,6],[2,g.UNSIGNED_BYTE,true,9]]){
    g.enableVertexAttribArray(i)
    g.vertexAttribPointer(i,3,type,norm,12,offset)
  }
  const ranges=allocate('VertexArray')
  g.bindVertexArray(ranges)
  const ridges=crags()
  g.bindBuffer(g.ARRAY_BUFFER,allocate('Buffer'))
  g.bufferData(g.ARRAY_BUFFER,ridges.xyz,g.STATIC_DRAW)
  g.enableVertexAttribArray(0)
  g.vertexAttribPointer(0,3,g.FLOAT,false,12,0)
  g.bindBuffer(g.ARRAY_BUFFER,allocate('Buffer'))
  g.bufferData(g.ARRAY_BUFFER,ridges.normals,g.STATIC_DRAW)
  g.enableVertexAttribArray(1)
  g.vertexAttribPointer(1,3,g.FLOAT,false,12,0)
  g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,allocate('Buffer'))
  g.bufferData(g.ELEMENT_ARRAY_BUFFER,ridges.faces,g.STATIC_DRAW)
  g.bindVertexArray(null)
  const T=g.TEXTURE_2D, F=g.FRAMEBUFFER
  function texture(unit,depth=false,compare=false){
    const tex=allocate('Texture')
    g.activeTexture(g.TEXTURE0+unit)
    g.bindTexture(T,tex)
    const filter=depth&&!compare?g.NEAREST:g.LINEAR
    g.texParameteri(T,g.TEXTURE_MIN_FILTER,filter)
    g.texParameteri(T,g.TEXTURE_MAG_FILTER,filter)
    for(const k of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(T,k,g.CLAMP_TO_EDGE)
    if(compare)g.texParameteri(T,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE)
    return (w,h)=>{
      g.activeTexture(g.TEXTURE0+unit)
      g.bindTexture(T,tex)
      g.texImage2D(T,0,depth?g.DEPTH_COMPONENT24:g.RGBA8,w,h,0,
        depth?g.DEPTH_COMPONENT:g.RGBA,depth?g.UNSIGNED_INT:g.UNSIGNED_BYTE,null)
      g.framebufferTexture2D(F,depth?g.DEPTH_ATTACHMENT:g.COLOR_ATTACHMENT0,T,tex,0)
    }
  }
  const check=()=>{
    if(g.checkFramebufferStatus(F)!==g.FRAMEBUFFER_COMPLETE)
      throw new Error('设备无法建立光影缓冲区。')
  }
  const size=Math.min(small?1536:3072,g.getParameter(g.MAX_TEXTURE_SIZE))
  const light=allocate('Framebuffer'), scene=allocate('Framebuffer'), fog=allocate('Framebuffer')
  g.bindFramebuffer(F,light)
  texture(0,true,true)(size,size)
  g.drawBuffers([g.NONE])
  g.readBuffer(g.NONE)
  check()
  const color=texture(1),depth=texture(2,true),cloud=texture(3)
  g.activeTexture(g.TEXTURE4)
  const noise=allocate('Texture')
  g.bindTexture(g.TEXTURE_3D,noise)
  let seed=451921
  const random=new Uint8Array(64**3)
  for(let i=0;i<random.length;i++){
    seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5
    random[i]=seed>>>24
  }
  g.texImage3D(g.TEXTURE_3D,0,g.R8,64,64,64,0,g.RED,g.UNSIGNED_BYTE,random)
  g.texParameteri(g.TEXTURE_3D,g.TEXTURE_MIN_FILTER,g.LINEAR)
  g.texParameteri(g.TEXTURE_3D,g.TEXTURE_MAG_FILTER,g.LINEAR)
  let W=0,H=0,cw=0,ch=0,lit=-1
  const values={shadow:0,sceneColor:1,sceneDepth:2,vapour:3,noiseVolume:4,
                steps:small?15:22,texel:1/size}
  const render=(camera,index,time,changed)=>{
    const w=g.drawingBufferWidth,h=g.drawingBufferHeight
    if(!w||!h)return
    if(W!==w||H!==h){
      W=w;H=h
      const ratio=Math.min(.54,Math.sqrt((small?112000:270000)/(w*h)))
      cw=Math.max(1,Math.round(w*ratio));ch=Math.max(1,Math.round(h*ratio))
      g.bindFramebuffer(F,scene);color(W,H);depth(W,H);check()
      g.bindFramebuffer(F,fog);cloud(cw,ch);check()
      values.pixel=[1/W,1/H]
      changed=true
    }
    Object.assign(values,camera,{clock:time})
    if(index!==lit){
      const [dir,key,zenith,horizon,fill,baseCloud,topCloud]=LIGHTS[index]
      const sun=normalize(dir)
      Object.assign(values,{sun,key,zenith,horizon,fill,baseCloud,topCloud,
                  night:index===2?1:0,lightMatrix:shadowMatrix(sun)})
      g.bindFramebuffer(F,light)
      g.viewport(0,0,size,size)
      g.enable(g.DEPTH_TEST)
      g.enable(g.POLYGON_OFFSET_FILL);g.polygonOffset(1.45,2)
      g.clear(g.DEPTH_BUFFER_BIT)
      shadowShader(values)
      g.bindVertexArray(vao)
      g.drawArrays(g.TRIANGLES,0,mesh.count)
      g.disable(g.POLYGON_OFFSET_FILL)
      lit=index
      changed=true
    }
    if(changed){
      g.bindFramebuffer(F,scene)
      g.viewport(0,0,W,H)
      g.enable(g.DEPTH_TEST)
      g.clearColor(0,0,0,0)
      g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT)
      surface(values)
      g.bindVertexArray(vao)
      g.drawArrays(g.TRIANGLES,0,mesh.count)
      mountains(values)
      g.bindVertexArray(ranges)
      g.drawElements(g.TRIANGLES,ridges.faces.length,g.UNSIGNED_INT,0)
      g.bindVertexArray(null)
    }
    g.disable(g.DEPTH_TEST)
    g.bindFramebuffer(F,fog);g.viewport(0,0,cw,ch)
    clouds(values)
    g.drawArrays(g.TRIANGLES,0,3)
    g.bindFramebuffer(F,null);g.viewport(0,0,W,H)
    final(values)
    g.drawArrays(g.TRIANGLES,0,3)
  }
  return {render,release(){
    for(const [type,obj] of tracked.reverse()) g['delete'+type](obj)
  }}
}

export async function createWorld(canvas) {
  const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false,
                                      preserveDrawingBuffer:false,powerPreference:'high-performance'})
  if(!gl) throw new Error('当前浏览器未开启 WebGL 2，无法进入三维漫游。')
  const [mesh,route]=await Promise.all([readMesh(),fetch(new URL('./route.json',import.meta.url)).then(r=>r.json())])
  const small=window.matchMedia('(pointer: coarse)').matches || (navigator.deviceMemory||8)<=4
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)')
  let draw=makeRenderer(gl,mesh,small)
  let running=false, lost=false, raf=0, dirty=true, last=0, elapsed=0, rendered=-1
  const ride=makeRide(route,()=>{dirty=true})
  let view=0, lighting=0, yaw=0, pitch=0, scale=1, targetScale=1
  let vx=0,vy=0, lastMove=0, lastTap=null, tap=null
  const points=new Map()
  const held=new Set()
  canvas.style.touchAction='none'
  if(canvas.tabIndex<0) canvas.tabIndex=0

  function fit(){
    const w=canvas.clientWidth,h=canvas.clientHeight
    if(w<1||h<1)return false
    const dpr=Math.min(Math.max(1.28,devicePixelRatio||1),small?1.55:1.9,
                   Math.sqrt((small?1020000:2320000)/(w*h)),4096/Math.max(w,h))
    const W=Math.max(1,Math.round(w*dpr)),H=Math.max(1,Math.round(h*dpr))
    if(canvas.width!==W||canvas.height!==H){
      canvas.width=W;canvas.height=H;dirty=true
    }
    return true
  }
  function reset(){
    yaw=ride.active?0:VIEWS[view][2];pitch=ride.active?0:VIEWS[view][3]
    scale=targetScale=1
    vx=vy=0
    dirty=true
  }
  function orbit(dx,dy){
    if(ride.active){
      yaw+=dx;pitch=clamp(pitch+dy,-1.3,1.3)
      dirty=true
      return
    }
    const [,,a,,,sweep]=VIEWS[view]
    yaw=clamp(yaw+dx,a-sweep,a+sweep)
    pitch=clamp(pitch+dy,[-.113,-.27,-.48][view],[1.425,.8,.52][view])
    dirty=true
  }
  function zoom(factor){
    if(Number.isFinite(factor)&&factor>0)targetScale=clamp(targetScale*factor,.255,1.83)
  }
  function camera(){
    if(ride.active)return ride.camera(canvas.width/canvas.height,scale,yaw,pitch)
    const [center,r,,,field]=VIEWS[view]
    const aspect=canvas.width/canvas.height
    const crop=Math.max(1,(view===0 ? .97 : .915)/aspect)
    const distance=view===0 ? r*clamp(Math.sqrt(scale),.82,1.17) : r
    const margin=clamp(620/canvas.clientHeight,1,1.29)
    const tangent=field*scale*crop*margin*r/distance
    const forward=[-Math.sin(yaw)*Math.cos(pitch),Math.cos(yaw)*Math.cos(pitch),-Math.sin(pitch)]
    const right=[Math.cos(yaw),Math.sin(yaw),0]
    const up=cross(right,forward)
    return {eye:center.map((x,i)=>x-forward[i]*distance),basis:[...right,...up,...forward],
            lens:[tangent*aspect,tangent]}
  }
  const release=()=>{points.clear();held.clear();vx=vy=0;tap=null}
  function down(e){
    if(!running || e.button!==0)return
    canvas.focus({preventScroll:true})
    canvas.setPointerCapture(e.pointerId)
    points.set(e.pointerId,[e.clientX,e.clientY])
    vx=vy=0;lastMove=performance.now()
    tap=points.size===1&&e.pointerType==='touch'?[e.clientX,e.clientY,lastMove]:null
  }
  function move(e){
    const prev=points.get(e.pointerId)
    if(!prev)return
    const p=[e.clientX,e.clientY]
    points.set(e.pointerId,p)
    const now=performance.now()
    if(points.size===2){
      const [other]=[...points.entries()].filter(([id])=>id!==e.pointerId).map(([,xy])=>xy)
      const dist=q=>Math.hypot(q[0]-other[0],q[1]-other[1])
      if(dist(p)>5&&dist(prev)>5)zoom(dist(prev)/dist(p))
      tap=null
    }else if(points.size===1){
      const gain=(view===0?3.25:1.52)*Math.sqrt(scale)/Math.max(260,canvas.clientHeight)
      const dx=(prev[0]-p[0])*gain, dy=(p[1]-prev[1])*gain
      if(tap&&Math.hypot(tap[0]-p[0],tap[1]-p[1])>9) tap=null
      const dt=clamp((now-lastMove)*.001,.008,.06)
      vx=.48*vx+.52*clamp(dx/dt,-4,4)
      vy=.48*vy+.52*clamp(dy/dt,-2.1,2.1)
      orbit(dx,dy)
    }
    lastMove=now
  }
  function up(e){
    if(!points.delete(e.pointerId))return
    const t=performance.now()
    if(t-lastMove>90||points.size||reduced.matches||e.type!=='pointerup')vx=vy=0
    if(tap&&e.type==='pointerup'&&t-tap[2]<320) {
      if(lastTap&&t-lastTap[2]<340&&Math.hypot(tap[0]-lastTap[0],tap[1]-lastTap[1])<32){
        reset();lastTap=null
      }else lastTap=tap
    }
    tap=null
  }
  function wheel(e){
    if(!running)return
    e.preventDefault()
    const delta=e.deltaY*(e.deltaMode===1?14:e.deltaMode===2?420:1)
    zoom(Math.exp(clamp(delta*.00135,-.38,.38)))
  }
  function keydown(e){
    if(!running || e.ctrlKey || e.altKey || e.metaKey)return
    if(ride.active&&e.code==='Space'){ride.toggle();e.preventDefault();return}
    if(['ArrowLeft','ArrowRight','ArrowUp','ArrowDown'].includes(e.key)) held.add(e.key)
    else if(e.key==='+'||e.key==='=')zoom(.83)
    else if(e.key==='-')zoom(1.2)
    else if(e.key==='Home'||e.key==='0')reset()
    else return
    e.preventDefault()
  }
  function frame(now){
    if(!running||lost)return
    raf=requestAnimationFrame(frame)
    const dt=last?clamp((now-last)/1000,.001,.062):0
    last=now
    if(document.hidden||!fit())return
    if(!reduced.matches)elapsed+=dt
    if(held.size){
      const k=s=>Number(held.has('Arrow'+s))
      orbit((k('Right')-k('Left'))*dt*1.2,(k('Up')-k('Down'))*dt*.74)
    }
    if(!points.size && Math.abs(vx)+Math.abs(vy)>.003){
      orbit(vx*dt,vy*dt)
      vx*=Math.exp(-6.4*dt);vy*=Math.exp(-6.4*dt)
    }
    if(scale!==targetScale){
      scale+=(targetScale-scale)*(1-Math.exp(-17*dt))
      if(Math.abs(scale-targetScale)<.00065||reduced.matches)scale=targetScale
      dirty=true
    }
    if(ride.advance(dt))dirty=true
    if(!dirty&&(reduced.matches||now-rendered<(small?76:54)))return
    draw.render(camera(),lighting,elapsed,dirty)
    dirty=false;rendered=now
  }
  function start(){
    if(running)return
    running=true;last=0;dirty=true
    if(!lost)raf=requestAnimationFrame(frame)
  }
  function stop(){
    running=false
    cancelAnimationFrame(raf);release()
  }
  canvas.addEventListener('webglcontextlost',e=>{
    e.preventDefault();lost=true;cancelAnimationFrame(raf)
  })
  canvas.addEventListener('webglcontextrestored',()=>{
    draw=makeRenderer(gl,mesh,small)
    lost=false;dirty=true;last=0
    if(running)raf=requestAnimationFrame(frame)
  })
  canvas.addEventListener('pointerdown',down)
  canvas.addEventListener('pointermove',move)
  for(const name of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(name,up)
  canvas.addEventListener('wheel',wheel,{passive:false})
  canvas.addEventListener('dblclick',reset)
  canvas.addEventListener('keydown',keydown)
  canvas.addEventListener('keyup',e=>held.delete(e.key))
  canvas.addEventListener('blur',release)
  reset()
  return {start,stop,preset(index){
    if(Number.isInteger(index)&&(VIEWS[index]||index===3)){
      ride.launch(index===3)
      view=ride.active?1:index
      release()
      reset()
    }
  },light(index){
    if(Number.isInteger(index)&&LIGHTS[index]){lighting=index;dirty=true}
  },zoom,reset}
}
