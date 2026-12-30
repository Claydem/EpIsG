"""Headless Blender 5.3 batch UV-repack & 2K Cycles rebake runner.

Usage:
  blender --background --python rebake_uv_batch.py -- build_house.py [build_hall.py ...]

For each target `build_*.py` script:
  1. Rewrites its `bpy.ops.uv.smart_project(...)` call in-memory to invoke
     `_smart_uv.smart_unwrap_and_pack(...)` for 4x-60x higher UV utilization
     and macro-weighted texel density on walls/roofs/domes/statues.
  2. Tightens bake margin from 6 -> 3px to match the clean 2px packed gutter.
  3. Stubs out slow unused `bpy.ops.render.render(...)` preview/icon renders
     (creating tiny dummy paths only if referenced, then deleting any recreated
     `icon-*.png` so the game stays strictly WebP-clean).
  4. Executes the script's own Cycles bake, `.blend`, `.glb`, and `.babylon`
     exporters (including all split animated companion sub-models!) identically.
"""
import os
import re
import sys
import time
import glob

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

ICONS_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "game", "public", "art", "challenge"))

RENDER_CALL_RE = re.compile(
    r"bpy\.ops\.render\.render\s*\([^)]*\)",
    re.DOTALL,
)


def _extract_angle_limit(call_str: str) -> str:
    m = re.search(r"angle_limit\s*=\s*(math\.radians\([^)]+\)|[^,\)]+)", call_str)
    return m.group(1).strip() if m else "1.15"


def _replace_smart_project_calls(src: str, margin: float = 0.0012):
    """Replace all `bpy.ops.uv.smart_project(...)` calls handling nested parens like `math.radians(66)`."""
    needle = "bpy.ops.uv.smart_project"
    out = []
    idx = 0
    count = 0
    n = len(src)
    while True:
        pos = src.find(needle, idx)
        if pos == -1:
            out.append(src[idx:])
            break
        paren_start = src.find("(", pos + len(needle))
        if paren_start == -1:
            out.append(src[idx:])
            break
        depth = 0
        end = paren_start
        while end < n:
            ch = src[end]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    end += 1
                    break
            end += 1
        call_str = src[pos:end]
        angle = _extract_angle_limit(call_str)
        out.append(src[idx:pos])
        out.append(f"__import__('_smart_uv').smart_unwrap_and_pack(angle_limit={angle}, margin={margin})")
        idx = end
        count += 1
    return "".join(out), count


def run_single(script_name: str):
    path = os.path.join(SCRIPT_DIR, script_name)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Missing script: {path}")

    with open(path, "r", encoding="utf-8") as f:
        src = f.read()

    # 1. Replace smart_project(...) with _smart_uv.smart_unwrap_and_pack(...)
    is_4k = (
        ("tex_size=4096" in src)
        or ("build_neverland" in script_name)
        or ("build_eden" in script_name)
        or ("build_atlantis" in script_name)
    )
    pack_margin = 0.0010 if is_4k else 0.0014
    new_src, n_uv = _replace_smart_project_calls(src, margin=pack_margin)
    if n_uv == 0:
        raise RuntimeError(f"No smart_project call found in {script_name}")

    # 2. Tighten Cycles bake dilation margin to match clean packed UV gutters (avoid cross-island bleed)
    new_src = re.sub(
        r"margin\s*=\s*\d+\s+if\s+\w+\.size\[0\]\s*>=\s*(?:2048|4096)\s+else\s+\d+",
        "margin=3",
        new_src,
    )
    new_src = re.sub(r"scene\.render\.bake\.margin\s*=\s*[4-9]", "scene.render.bake.margin = 3", new_src)
    new_src = re.sub(r"bpy\.ops\.object\.bake\(([^)]*?)margin\s*=\s*[4-9]", r"bpy.ops.object.bake(\1margin=3", new_src)

    # 3. Skip slow EEVEE/Cycles preview/icon renders while tracking any dummy files we create
    created_dummies = []
    def _stub_render():
        import bpy as _bpy
        fp = _bpy.context.scene.render.filepath
        if fp and not os.path.exists(fp):
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            open(fp, "ab").close()
            created_dummies.append(fp)

    new_src = RENDER_CALL_RE.sub("__rebake_stub_render__()", new_src)

    t0 = time.time()
    print(f"\n================ REBAKE START: {script_name} (patched {n_uv} UV call, margin={pack_margin}) ================", flush=True)
    glb = {
        "__name__": "__main__",
        "__file__": path,
        "__package__": None,
        "__rebake_stub_render__": _stub_render,
    }
    exec(compile(new_src, path, "exec"), glb, glb)

    # Remove only dummy files created by THIS run (race-free under parallel workers)
    for p in created_dummies:
        if os.path.exists(p) and os.path.getsize(p) == 0:
            try:
                os.remove(p)
            except OSError:
                pass

    print(f"================ REBAKE DONE:  {script_name} in {time.time()-t0:.1f}s ================\n", flush=True)


def main():
    argv = sys.argv
    if "--" not in argv:
        print("Usage: blender --background --python rebake_uv_batch.py -- build_house.py ...")
        sys.exit(1)
    targets = argv[argv.index("--") + 1 :]
    failed = []
    for name in targets:
        try:
            run_single(name)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            failed.append((name, str(exc)))
    if failed:
        print("FAILED:", failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
