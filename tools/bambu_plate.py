"""Build and slice a multicolour Bambu Studio plate for the A2L from module region STLs.

python3 tools/bambu_plate.py PLATE_DIR MODULE_PREFIX@X,Y [MODULE_PREFIX@X,Y ...]

MODULE_PREFIX is a blender_module.py output prefix (…/d66-21): its _black, _slate,
_beige and _white STLs become parts on AMS slots 1-4 (profiles/a2l-04mm). Each
module is shifted to (X, Y) mm; all parts are assembled by Bambu Studio into one
object (positions kept), slots and flush_into_infill are patched into the project,
then the plate is sliced with profiles/a2l-04mm. Writes in PLATE_DIR:
plate.3mf (project), plate.gcode.3mf, budget.txt, parts/ (shifted STLs).
Bambu runs as a flatpak: paths must be absolute and not under /tmp.
"""
import os, struct, subprocess, sys, zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRO = os.path.join(REPO, "profiles", "a2l-04mm")
SLOTS = {"black": 1, "slate": 2, "beige": 3, "white": 4}


def shift_stl(src, dst, dx, dy):
    data = bytearray(open(src, "rb").read())
    n = struct.unpack_from("<I", data, 80)[0]
    for i in range(n):
        o = 84 + 50 * i + 12
        for v in range(3):
            x, y, z = struct.unpack_from("<3f", data, o + 12 * v)
            struct.pack_into("<3f", data, o + 12 * v, x + dx, y + dy, z)
    open(dst, "wb").write(data)


def bambu(*args, cwd):
    r = subprocess.run(["flatpak", "run", "--command=bambu-studio", "com.bambulab.BambuStudio", *args],
                       cwd=cwd, capture_output=True, text=True)
    for f in ("result.json",):
        p = os.path.join(cwd, f)
        if os.path.exists(p): os.replace(p, os.path.join(cwd, "bambu_" + f))
    return r


def main(plate_dir, specs, arrange="0"):
    plate_dir = os.path.abspath(plate_dir); parts_dir = os.path.join(plate_dir, "parts")
    os.makedirs(parts_dir, exist_ok=True)
    stls, slots = [], []
    for spec in specs:
        prefix, xy = spec.split("@"); dx, dy = map(float, xy.split(","))
        name = os.path.basename(prefix)
        for region, slot in SLOTS.items():
            src = f"{prefix}_{region}.stl"
            if not os.path.exists(src): continue
            dst = os.path.join(parts_dir, f"{name}_{region}.stl")
            shift_stl(src, dst, dx, dy); stls.append(dst); slots.append(slot)
    settings = f"{PRO}/machine.json;{PRO}/process.json"
    fil = ";".join(f"{PRO}/filament_{i}.json" for i in range(1, 5))
    asm = os.path.join(plate_dir, "assembled.3mf")
    r = bambu("--load-settings", settings, "--load-filaments", fil, "--assemble", "--arrange", "0",
              "--export-3mf", asm, *stls, cwd=plate_dir)
    if not os.path.exists(asm): sys.exit("assemble failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    proj = os.path.join(plate_dir, "plate.3mf")
    zi, zo = zipfile.ZipFile(asm), zipfile.ZipFile(proj, "w", zipfile.ZIP_DEFLATED)
    for it in zi.infolist():
        d = zi.read(it.filename)
        if it.filename == "Metadata/model_settings.config":
            s = d.decode().split("<part ")
            assert len(s) - 1 == len(slots), f"{len(s) - 1} parts vs {len(slots)} slots"
            for i, slot in enumerate(slots, 1):
                s[i] = s[i].replace('key="extruder" value="1"', f'key="extruder" value="{slot}"', 1)
            s = "<part ".join(s).replace('<metadata key="name" value="Assembly"/>',
                f'<metadata key="name" value="{os.path.basename(plate_dir)}"/>\n    <metadata key="extruder" value="1"/>'
                '\n    <metadata key="flush_into_infill" value="1"/>', 1)
            d = s.encode()
        zo.writestr(it, d)
    zo.close(); os.remove(asm)
    gc = os.path.join(plate_dir, "plate.gcode.3mf")
    r = bambu("--load-settings", settings, "--load-filaments", fil, "--arrange", arrange, "--slice", "0",
              "--export-3mf", gc, proj, cwd=plate_dir)
    if not os.path.exists(gc): sys.exit("slice failed:\n" + r.stdout[-2000:] + r.stderr[-2000:])
    out = subprocess.run([sys.executable, os.path.join(REPO, "tools", "gcode_budget.py"), gc],
                         capture_output=True, text=True).stdout
    open(os.path.join(plate_dir, "budget.txt"), "w").write(out); print(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
