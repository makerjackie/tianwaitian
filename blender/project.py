"""Build and render the scene from any working directory. Python 3.10+."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "task",
        choices=["build", "check", "preview", "render", "encode", "stills", "web", "movie"],
        help="movie runs build, render and encode",
    )
    cli.add_argument("--blender", default="blender", help="Blender executable or absolute path")
    cli.add_argument("--output-dir", type=Path, default=HERE/"build")
    cli.add_argument("--audio", type=Path, help="Optional local music for encode or movie")
    cli.add_argument("--frame", type=int, default=250, help="Frame for preview")
    cli.add_argument("--start", type=int, default=1)
    cli.add_argument("--end", type=int, default=720)
    cli.add_argument("--overwrite", action="store_true", help="Replace existing rendered frames")
    args = cli.parse_args()
    if not 1 <= args.start <= args.end <= 720 or not 1 <= args.frame <= 720:
        cli.error("Expected frame numbers in 1..720")
    if args.audio:
        args.audio = args.audio.expanduser().resolve()
        if args.task not in ("movie", "encode") or not args.audio.is_file():
            cli.error("Use --audio FILE with movie or encode")
    folder = args.output_dir.expanduser().resolve()
    scene = folder/"Tianwaitian.blend"
    env = dict(os.environ, TWT_BUILD_DIR=str(folder))
    options = ["--overwrite"] if args.overwrite else []
    bounds = [str(args.start), str(args.end)]

    def run(*cmd):
        subprocess.run([str(x) for x in cmd], check=True, env=env)

    def blender(script, *params):
        if script == "stage.py":
            load = "--factory-startup"
        else:
            if not scene.is_file():
                cli.error(f"Missing {scene}. Run the build step first.")
            load = scene
        suffix = ["--", *params] if params else []
        run(args.blender, "-b", load, "--python-exit-code", "1", "-P", HERE/script, *suffix)

    if args.task in ("build", "movie"):
        blender("stage.py")
    if args.task == "preview":
        blender("render.py", args.frame, args.frame, "--preview")
    if args.task == "check":
        blender("clearance.py")
    if args.task == "web":
        blender("webmesh.py")
        run(sys.executable, HERE/"webflight.py")
    if args.task == "stills":
        blender("posters.py")
        run(sys.executable, HERE/"finish.py", "--stills")
    if args.task in ("render", "movie"):
        blender("render.py", *bounds, *options)
    if args.task in ("encode", "movie"):
        soundtrack = ["--audio", args.audio] if args.audio else []
        run(sys.executable, HERE/"finish.py", "--start", bounds[0], "--end", bounds[1], *soundtrack)


if __name__ == "__main__":
    main()
