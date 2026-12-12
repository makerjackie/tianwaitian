"""Optical finishing and sound sync. No changes to the perspective or speed."""
from pathlib import Path
import argparse, math, subprocess, os
import cv2
import numpy as np
root=Path(os.environ.get('TWT_BUILD_DIR', Path(__file__).resolve().parent/'build')).expanduser().resolve()
cv2.setNumThreads(2)
take=None  # Camera table is loaded by main(), after parsing --help.
W,H=1920,1080
h,w=H//4,W//4
yy,xx=np.mgrid[-.5:.5:complex(h),-.5:.5:complex(w)].astype(np.float32)
radius2=(xx*1.62)**2+(yy*1.25)**2
lens=1.015-.145*radius2**1.41
expand=lambda a: cv2.resize(a,(W,H),interpolation=cv2.INTER_LINEAR)
def sun_xy(i):
    # Coordinate convention matches camera() and sky() in stage.py
    yaw,tilt,bank=np.radians(take[i-1,4:7])
    f=take[i-1,7]/36
    east=np.array((math.cos(yaw),-math.sin(yaw),0.))
    down=np.array((math.sin(yaw)*math.sin(tilt),math.cos(yaw)*math.sin(tilt),-math.cos(tilt)))
    forward=np.cross(down,east)*-1
    axis=np.array([.934,.346,.155])
    z=np.dot(forward,axis)
    if z<.4:return (100,100,0)
    c=math.cos(bank);s=math.sin(bank)
    return f*(east*c-down*s).dot(axis)/z, f*(down*c+east*s).dot(axis)/z*W/H,f/z
def smooth(a,b,v):
    t=np.clip((v-a)/(b-a),0.,1.)
    return t*t*(3-2*t)
def finish(src,i):
    # Highlight diffusion is driven by the rendered source and falls off into the blacks.
    t=(i-1)/24
    down=cv2.resize(src,(w,h),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    Y=cv2.cvtColor(down,cv2.COLOR_BGR2GRAY)
    b,g,r=cv2.split(down)
    mask=smooth(.56,.97,Y)*np.maximum(Y-.52,0)
    halation=cv2.GaussianBlur(mask,(0,0),3.1)*.127+cv2.GaussianBlur(mask,(0,0),13.6)*.13
    # Local contrast at cloud scale, without texture sharpening the foreground silhouettes.
    haze=cv2.GaussianBlur(Y,(0,0),4.15)
    detail=(Y-haze)*smooth(.30,.62,Y)*.31
    veil=cv2.GaussianBlur(mask,(0,0),sigmaX=20,sigmaY=1.36)*.107
    halation=halation*1.39+veil
    warmth=np.zeros_like(Y)
    X,Ys,f=sun_xy(i)
    if abs(X)<.54 and abs(Ys)<.54:
        q=((xx-X)**2+((yy-Ys)*H/W)**2)/(f*f)
        core=np.exp(-q/.00021)
        vis=smooth(.425,.766,float((Y*core).sum()/(core.sum()+1.e-6)))
        vis*=smooth(.537,.49,abs(X))*smooth(.537,.49,abs(Ys))
        warmth=vis*(.21*np.exp(-q/.0016)+.169*np.exp(-q/.021)+.098*np.exp(-q/.26))
        # Short forward-scattering rays with visibility taken from the moving scene.
        halo=np.zeros_like(Y)
        for factor in np.linspace(.29,.96,11):
            m=np.float32([[factor,0,(.5+X)*w*(1-factor)],[0,factor,(.5+Ys)*h*(1-factor)]])
            halo+=cv2.warpAffine(mask,m,(w,h),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)
        warmth+=.036*vis*halo*np.exp(-q/.28)
        streak=np.exp(-((yy-Ys)/.008)**2-((xx-X)/.265)**2)
        warmth+=.059*vis*streak
    # Scatter the sharp angular shadow above the sun across a broader cone.
    # The high-frequency residual keeps the disc, roof silhouette and grain.
    dawn=smooth(15.62,16.48,t)*smooth(18.80,17.75,t)
    solar=0.
    if dawn>0 and f>0:
        rad=((xx-X)**2+((yy-Ys)*H/W)**2)/(f*f)
        light=smooth(.33,.48,Y)*smooth(.84,.71,Y)*smooth(-.06,.003,(Ys-yy)*H/W)
        region=dawn*light*smooth(.297,.097,rad)
        soft=cv2.GaussianBlur(down,(0,0),2.25)
        def glow(a):
            return cv2.GaussianBlur(a,(0,0),max(3.,f*w*.097))
        field=glow(down*light[:,:,None])/np.maximum(.01,glow(light))[:,:,None]
        solar=(field-soft)*(.994*region)[:,:,None]
        solar+=np.float32([-.013,.011,.035])*region[:,:,None]
    # Blue-grey shadows, warm daylight, lower red chroma on lacquer; no hard clipping.
    mids=smooth(.085,.65,Y)
    shoulder=smooth(.65,.99,Y)
    black=smooth(.215,.015,Y)
    floor=smooth(.06,.405,yy)*smooth(.56,.95,Y)*(1-smooth(4.5,6.3,t))
    sat=1.067-.135*smooth(.02,.46,r-b)
    vign=lens-.013*shoulder-.053*floor
    small=cv2.merge((.36*halation-.13*warmth+.006*black-.018*mids+detail+.009*black,
                    .72*halation+.37*warmth+.004*black+.002*mids+detail,
                    1.03*halation+.967*warmth-.014*black+.016*mids+detail))
    color=src.astype(np.float32)/255
    lum=cv2.cvtColor(color,cv2.COLOR_BGR2GRAY)
    color=lum[:,:,None]+(color-lum[:,:,None])*expand(sat)[:,:,None]
    # A gentle print curve, atmospheric highlight shoulder and fine monochrome grain.
    color=color+(color-.433)*.343*color*(1-color)
    color*=expand(vign)[:,:,None]
    color+=expand(small)
    if isinstance(solar,np.ndarray):color+=expand(solar)
    color-=.65*np.maximum(color-.864,0)**2
    grain=np.random.default_rng(8300+i).standard_normal((H,W),dtype=np.float32)
    color+=((.002+.0022*(1-np.abs(2*lum-1)))*grain)[:,:,None]
    return np.uint8(np.clip(color*255+.5,0.,255.))


def read_frame(path, width, height):
    if not path.is_file():
        raise FileNotFoundError(f"Missing frame {path.name}. Run the corresponding render step first.")
    image = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None or image.shape != (height, width, 3):
        raise ValueError(f"Expected a complete {width}x{height} RGB frame at {path}")
    return image


def stills():
    """Apply the same grade to full-resolution, shutter-free PNGs."""
    global W, H
    W, H = 3840, 2160
    output = root / "stills"
    output.mkdir(parents=True, exist_ok=True)
    for i in [1, 118, 250, 344, 405, 535, 681, 720]:
        source = read_frame(root/"posters"/f"{i:04d}.png", W, H)
        ok, data = cv2.imencode(".jpg", finish(source, i), [cv2.IMWRITE_JPEG_QUALITY, 98])
        if not ok:
            raise RuntimeError(f"Failed to encode still {i}")
        data.tofile(output/f"{i:04d}.jpg")


def encode(start, end, audio):
    """Stream graded frames directly to FFmpeg, publishing only complete files."""
    stem = "Tianwaitian" if (start, end) == (1, 720) else f"Tianwaitian-{start:04d}-{end:04d}"
    if audio:
        stem += "-audio"
    out = root / (stem + ".mp4")
    tmp = out.with_suffix(".part.mp4")
    cmd = [
        "ffmpeg", "-v", "warning", "-hide_banner", "-nostdin", "-y",
        "-f", "rawvideo", "-pixel_format", "bgr24", "-video_size", "1920x1080",
        "-framerate", "24", "-i", "pipe:0",
    ]
    if audio:
        cmd += [
            "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0",
            "-af", f"apad,atrim=duration={(end-start+1)/24:.9f}",
            "-ar", "48000", "-ac", "2", "-c:a", "aac", "-b:a", "320k"
        ]
    else:
        cmd += ["-map", "0:v:0", "-an"]
    cmd += [
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-color_range", "tv", "-c:v", "libx264", "-threads", "4", "-preset", "slow",
        "-crf", "14", "-profile:v", "high", "-g", "48", "-movflags", "+faststart",
        "-map_metadata", "-1", "-metadata", "title=天外天 · 云阙", str(tmp)
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for i in range(start, end+1):
                src = read_frame(root/"frames"/f"{i:04d}.png", W, H)
                proc.stdin.write(finish(src, i).tobytes())
                if i % 24 == 0 or i == end:
                    print(f"Graded {i}/{end}", flush=True)
        finally:
            proc.stdin.close()
    if proc.returncode:
        raise RuntimeError(f"FFmpeg returned {proc.returncode}")
    tmp.replace(out)
    print("Saved", out)


def main():
    global take
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, help="Optional local recording. Starts at t=0.")
    parser.add_argument("--start", type=int, default=1)
    parser.add_argument("--end", type=int, default=720)
    parser.add_argument("--stills", action="store_true", help="Process the eight UHD frames only")
    args = parser.parse_args()
    if args.stills and args.audio:
        parser.error("--audio is only for the movie")
    if not 1 <= args.start <= args.end <= 720:
        parser.error("Frame range must stay within 1..720")
    if args.audio:
        args.audio = args.audio.expanduser().resolve()
        if not args.audio.is_file():
            parser.error("Audio must be a regular local file")
    take = np.genfromtxt(root/"notes"/"flight.csv", delimiter=",", skip_header=1)
    if take.shape != (720, 8):
        raise ValueError("Expected 720 rows of camera data")
    if args.stills:
        stills()
    else:
        encode(args.start, args.end, args.audio)


if __name__ == "__main__":
    main()
