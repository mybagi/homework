"""Optionally render 1CLL with PyMOL. The standard figure build uses a bundled PNG."""

import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def render(pdb, out):
    try:
        import pymol2
    except ImportError as exc:
        raise SystemExit(
            "The optional ribbon render needs a PyMOL installation providing pymol2. The normal build uses assets/ribbon.png."
        ) from exc
    with pymol2.PyMOL() as p:
        c = p.cmd
        c.set("max_threads", 4)
        c.load(str(pdb), "cam")
        c.hide("everything")
        c.show("cartoon", "polymer")
        c.bg_color("white")
        c.set_color("deepN", [0.045, 0.353, 0.586])
        c.set_color("deepC", [0.035, 0.595, 0.515])
        c.set_color("bridge", [0.63, 0.69, 0.76])
        c.set_color("golden", [1, 0.59, 0.05])
        c.color("deepN", "resi 4-64")
        c.color("bridge", "resi 65-92")
        c.color("deepC", "resi 93-147")
        c.show("spheres", "elem Ca")
        c.color("golden", "elem Ca")
        c.set("sphere_scale", 0.8)
        c.set("cartoon_fancy_helices", 1)
        c.set("cartoon_flat_sheets", 1)
        c.set("cartoon_smooth_loops", 1)
        c.set("antialias", 2)
        c.set("ray_opaque_background", 0)
        c.set("ambient", 0.46)
        c.set("specular", 0.25)
        c.set("ray_shadow", 0.32)
        c.set("orthoscopic", 1)
        c.viewport(900, 480)
        c.orient("polymer")
        c.turn("x", 78)
        c.turn("z", 12)
        c.zoom("polymer", 1.55)
        c.png(str(out), width=2900, height=1730, dpi=550, ray=1, quiet=1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pdb",
        type=Path,
        default=ROOT / "data" / "calmodulin.pdb",
        help="1CLL in PDB format",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "output" / "figures" / "ribbon.png",
        help="Output RGBA PNG file",
    )
    args = parser.parse_args()
    if not args.pdb.is_file():
        parser.error(f"Missing input: {args.pdb}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    render(args.pdb, args.out)


if __name__ == "__main__":
    main()
