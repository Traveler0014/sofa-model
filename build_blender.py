"""Build sofa + sofa-back shelf model from params.json and render views.

Run: blender -b --python build_blender.py
Outputs (in ./out): iso_front.png, iso_side.png, section.png,
                    front_ghost.png, top_ghost.png, model.glb, model.blend
"""
import bpy, bmesh, json, math, os
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(HERE, "params.json")))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

WALL_GAP = P["wall"]["gap"]
S = P["sofa"]
SH = P["shelf"]
TV = P["tv_box"]

# ---------- derived ----------
y_rear = WALL_GAP + SH["depth"]          # sofa rear plane (also shelf front face)
y_front = y_rear + S["D"]                # sofa front
seat_rear_y = y_front - S["seat_depth"]  # where the seat cushion ends
z_seat = S["seat_h"]
z_total = S["total_h"]
cush_t = S["cushion_t"]
x_out = S["W"] / 2.0
x_in = S["inner_len"] / 2.0

# back cushion leans back so that its top-rear edge meets the rear plane
lean = math.atan((seat_rear_y - cush_t - y_rear) / S["back_h"])
top_front_y = seat_rear_y - S["back_h"] * math.tan(lean)

# ============================================================ helpers
def new_material(name, rgb, metallic=0.0, rough=0.6, alpha=1.0, emission=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if emission > 0:
        try:
            b.inputs["Emission Color"].default_value = (*rgb, 1.0)
            b.inputs["Emission Strength"].default_value = emission
        except KeyError:
            pass
    m["_alpha"] = alpha
    m["_color"] = list(rgb)
    return m


def poly_prism(name, pts, axis, a0, a1, mat, bevel=0.0, bevel_seg=3):
    """Extrude a 2D polygon along `axis` from a0 to a1."""
    bm = bmesh.new()
    if axis == 'x':
        f = lambda p, a: (a, p[0], p[1])
    elif axis == 'y':
        f = lambda p, a: (p[0], a, p[1])
    else:
        f = lambda p, a: (p[0], p[1], a)
    v0 = [bm.verts.new(f(p, a0)) for p in pts]
    v1 = [bm.verts.new(f(p, a1)) for p in pts]
    n = len(pts)
    try:
        bm.faces.new(v0)
    except ValueError:
        pass
    try:
        bm.faces.new(list(reversed(v1)))
    except ValueError:
        pass
    for i in range(n):
        j = (i + 1) % n
        try:
            bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    me.materials.append(mat)
    if bevel > 0:
        md = ob.modifiers.new("bev", 'BEVEL')
        md.width = bevel
        md.segments = bevel_seg
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(40)
    return ob


def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.0):
    pts = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
    return poly_prism(name, pts, 'x', x0, x1, mat, bevel=bevel)


def rounded(name, x0, x1, y0, y1, z0, z1, mat, r=0.04, axis='x'):
    """Box with rounded edges on profile corners perpendicular to `axis`."""
    if axis == 'x':
        pts = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]
        return poly_prism(name, pts, 'x', x0, x1, mat, bevel=r, bevel_seg=4)
    if axis == 'z':
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return poly_prism(name, pts, 'z', z0, z1, mat, bevel=r, bevel_seg=4)
    pts = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    return poly_prism(name, pts, 'y', y0, y1, mat, bevel=r, bevel_seg=4)


def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


# ============================================================ materials
M = {}
def build_materials():
    M["wall"] = new_material("wall", (0.58, 0.58, 0.56), rough=0.9)
    M["floor"] = new_material("floor", (0.32, 0.23, 0.15), rough=0.8)
    M["fabric"] = new_material("fabric", (0.33, 0.29, 0.24), rough=0.92)
    M["fabric_frame"] = new_material("fabric_frame", (0.24, 0.21, 0.18), rough=0.92)
    M["cushion"] = new_material("cushion", (0.40, 0.36, 0.30), rough=0.92)
    M["board"] = new_material("board", (0.15, 0.065, 0.028), rough=0.42)
    M["steel"] = new_material("steel", (0.025, 0.025, 0.03), metallic=0.8, rough=0.38)
    M["red"] = new_material("red", (0.85, 0.10, 0.08), rough=0.5, emission=0.5)
    M["carton"] = new_material("carton", (0.52, 0.40, 0.26), rough=0.85)


# ============================================================ geometry
def build_wall_floor(wide=True):
    xl = 1.6 if wide else 0.9
    box("wall", -xl, xl, -0.05, 0.0, 0.0, 4.0, M["wall"])
    box("floor", -xl, xl, -0.05, 1.75, -0.03, 0.0, M["floor"])


def build_sofa(slice_x=None):
    """slice_x=(x0,x1) builds only the inner slice for the section view."""
    if slice_x is None:
        xa, xb = -x_out, x_out
        armL = (-x_out, -x_in)
        armR = (x_in, x_out)
        cushion_x = [(-x_in, -0.01), (0.01, x_in)]
    else:
        xa, xb = slice_x
        armL = armR = None
        cushion_x = [(xa, xb)]

    lh = S["leg_h"]
    # base + rear platform (till seat height at the back), lifted by leg height
    base_pts = [(y_rear, lh), (y_front, lh), (y_front, S["base_h"]),
                (seat_rear_y, S["base_h"]), (seat_rear_y, z_seat), (y_rear, z_seat)]
    inner_x = (xa, xb) if slice_x is not None else (-x_in, x_in)
    poly_prism("sofa_base", base_pts, 'x', inner_x[0], inner_x[1], M["fabric_frame"])

    # four support legs (assumption: leg_h / leg_size / leg_inset in params.json)
    ls, li = S["leg_size"], S["leg_inset"]
    if slice_x is None:
        leg_xs = [-(x_out - li - ls / 2), (x_out - li - ls / 2)]
    else:
        leg_xs = [slice_x[0], slice_x[1]]        # projected leg in the section slice
    for lx in leg_xs:
        for ly in (y_rear + li + ls / 2, y_front - li - ls / 2):
            box(f"leg_{lx:.3f}_{ly:.3f}", lx - ls / 2, lx + ls / 2,
                ly - ls / 2, ly + ls / 2, 0.0, lh, M["fabric_frame"], bevel=0.008)

    # seat cushion
    rounded("seat_cushion", inner_x[0], inner_x[1], seat_rear_y, y_front, S["base_h"], z_seat,
            M["cushion"], r=0.045)

    # back frame wedge (behind the loose back cushions)
    wedge_pts = [(y_rear, z_seat), (seat_rear_y - cush_t, z_seat),
                 (y_rear, z_total)]
    poly_prism("back_frame", wedge_pts, 'x', inner_x[0], inner_x[1], M["fabric_frame"])

    # loose back cushions, leaning
    for i, (cxa, cxb) in enumerate(cushion_x):
        pad = 0.006
        pts = [(seat_rear_y, z_seat), (seat_rear_y - cush_t, z_seat),
               (y_rear + 0.002, z_total - pad), (top_front_y, z_total - pad)]
        poly_prism(f"back_cushion_{i}", pts, 'x', cxa, cxb, M["cushion"],
                   bevel=0.035, bevel_seg=4)

    # armrests
    for nm, ax in (("arm_L", armL), ("arm_R", armR)):
        if ax is None:
            continue
        rounded(nm, ax[0], ax[1], y_rear, y_front, 0.0, S["arm_h"],
                M["fabric"], r=0.045)


def build_shelf(slice_x=None, foot_len=None, levels=None):
    """Metal frame: uprights, base feet, brackets, wood boards."""
    fl = SH["foot_len"] if foot_len is None else foot_len
    yb0 = WALL_GAP                      # board back edge
    yb1 = WALL_GAP + SH["depth"]        # board front edge (= sofa rear plane)
    y_up0, y_up1 = yb0 + 0.005, yb0 + 0.005 + SH["upright_t"]

    centers = SH["upright_centers_x"]
    if slice_x is not None:
        centers = [c for c in centers if slice_x[0] - 0.03 <= c <= slice_x[1] + 0.03]
        if not centers:
            centers = [sum(slice_x) / 2.0]

    for c in centers:
        ux0, ux1 = c - SH["upright_w"] / 2, c + SH["upright_w"] / 2
        # upright
        box(f"upright_{c:.3f}", ux0, ux1, y_up0, y_up1, SH["foot_h"], SH["upright_h"] - 0.0,
            M["steel"])
        # base foot: back part + forward part (red if it invades the sofa plane)
        fy0, fy1 = y_up0 - 0.01, y_up0 - 0.01 + fl + 0.01
        collide = S["leg_h"] < SH["foot_h"] + 0.004     # sofa standing on legs -> foot passes under
        back_end = min(fy1, y_rear) if collide else fy1
        box(f"foot_ok_{c:.3f}", ux0 - 0.005, ux1 + 0.005, fy0, back_end, 0.0, SH["foot_h"],
            M["steel"])
        if collide and fy1 > y_rear + 1e-4:
            box(f"foot_HIT_{c:.3f}", ux0 - 0.005, ux1 + 0.005, y_rear, fy1, 0.0, SH["foot_h"],
                M["red"])
        # brackets + board for each level (board is a shared long slab)
    # boards
    for zi, zt in enumerate(SH["board_top_z"]):
        if levels is not None and zi not in levels:
            continue
        bx0, bx1 = (-SH["board_len"] / 2, SH["board_len"] / 2)
        if slice_x is not None:
            bx0, bx1 = slice_x
        box(f"board_{zi}", bx0, bx1, yb0, yb1, zt - SH["board_t"], zt, M["board"])
        # brackets under each board (skip the one sitting on the upright top only for looks)
        for c in centers:
            z_arm_top = zt - SH["board_t"]
            arm_x0, arm_x1 = c - SH["upright_w"] / 2 + 0.004, c + SH["upright_w"] / 2 - 0.004
            box(f"brk_arm_{zi}_{c:.3f}", arm_x0, arm_x1, y_up1, y_up1 + SH["bracket_len"],
                z_arm_top - SH["bracket_th"], z_arm_top, M["steel"])
            box(f"brk_plate_{zi}_{c:.3f}", arm_x0, arm_x1, y_up1, y_up1 + 0.004,
                z_arm_top - SH["bracket_plate_h"], z_arm_top, M["steel"])


def build_tvbox(visible=True):
    """Xiaomi TV S Mini LED 55 2026 carton, standing on its long edge behind the sofa."""
    if not visible:
        return
    x0, x1 = -TV["w"] / 2, TV["w"] / 2
    y0 = TV["y_inset"]
    y1 = y0 + TV["t"]
    # stands on the base feet (foot_h) - add a 20mm levelling board under it
    z0, z1 = SH["foot_h"] + 0.02, SH["foot_h"] + 0.02 + TV["h"]
    box("tv_box", x0, x1, y0, y1, z0, z1, M["carton"])
    box("tv_leveller", x0, x1, 0.03, y1, SH["foot_h"], z0, M["board"])
    # handle hole hints
    box("tv_handles", x0 + 0.02, x1 - 0.02, y0, y0 + 0.001, z1 - 0.05, z1 - 0.02, M["steel"])


# ============================================================ scene / render
def setup_render(engine="CYCLES", samples=40, res=(1600, 1000)):
    sc = bpy.context.scene
    sc.render.engine = engine
    if engine == "CYCLES":
        sc.cycles.device = 'CPU'
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.exposure = -0.55
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception as e:
        print('view settings:', e)
    # world
    if not sc.world:
        sc.world = bpy.data.worlds.new("W")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.80, 0.83, 0.88, 1.0)
    bg.inputs[1].default_value = 0.55
    # lights
    for nm, loc, energy, size in (("sun", (2.5, 2.5, 4.0), 2.8, 0.10),
                                  ("fill", (-2.5, 3.0, 2.6), 160.0, 2.0)):
        if nm in bpy.data.objects:
            continue
        if nm == "sun":
            ld = bpy.data.lights.new(nm, 'SUN')
            ld.energy = energy
            ld.angle = size
            ob = bpy.data.objects.new(nm, ld)
            ob.location = loc
            ob.rotation_euler = (math.radians(52), 0, math.radians(38))
        else:
            ld = bpy.data.lights.new(nm, 'AREA')
            ld.energy = energy
            ld.size = size
            ob = bpy.data.objects.new(nm, ld)
            ob.location = loc
            d = Vector((0, 0.6, 0.5)) - Vector(loc)
            ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        bpy.context.collection.objects.link(ob)
    return sc


def render(name, cam_loc, target, ortho=None, lens=50, res=(1600, 1000), samples=40, roll=0.0):
    sc = setup_render(samples=samples, res=res)
    cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in bpy.context.collection.objects:
        bpy.context.collection.objects.link(cam)
    cam.location = cam_loc
    d = Vector(target) - Vector(cam_loc)
    R = d.to_track_quat('-Z', 'Y').to_matrix()
    if roll:
        R = R @ Matrix.Rotation(roll, 3, 'Z')
    cam.rotation_euler = R.to_euler()
    if ortho is not None:
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = ortho
    else:
        cam.data.type = 'PERSP'
        cam.data.lens = lens
    sc.camera = cam
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("rendered", name)


def ghost(on=True, alphas=None):
    alphas = alphas or {"fabric": 0.12, "fabric_frame": 0.10, "cushion": 0.22}
    for key in ("fabric", "fabric_frame", "cushion"):
        m = M[key]
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Alpha"].default_value = alphas[key] if on else m["_alpha"]


# ============================================================ main
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_materials()
    GHOST = {"fabric": 0.12, "fabric_frame": 0.10, "cushion": 0.22}

    def scene(full_boards=True, box=False, slice_x=None, xray=False):
        clear_scene()
        build_wall_floor(wide=slice_x is None)
        build_sofa(slice_x=slice_x)
        build_shelf(slice_x=slice_x,
                    levels=None if full_boards else SH["storage_levels"])
        build_tvbox(box)
        ghost(xray, GHOST)

    def export(name):
        bpy.ops.object.select_all(action='SELECT')
        try:
            bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name),
                                      export_format='GLB', use_selection=True,
                                      export_apply=True)
        except Exception as e:
            print("glb export failed:", e)

    # ---------- mode 1: 4 boards (display mode)
    scene(full_boards=True)
    render("iso_front.png", (2.75, 3.30, 2.10), (0.0, 0.50, 0.62), lens=45, samples=24)
    render("iso_side.png", (3.70, 1.65, 1.85), (0.0, 0.45, 0.60), lens=55, samples=24)
    render("side_ortho.png", (5.0, 0.62, 0.72), (0.0, 0.62, 0.72), ortho=1.60,
           res=(1500, 1500), samples=24)
    export("model.glb")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "model.blend"))

    scene(full_boards=True, xray=True)
    render("front_ghost.png", (0.0, 6.0, 0.70), (0.0, 0.60, 0.70), ortho=2.60,
           res=(1800, 1150), samples=24)
    render("top_ghost.png", (0.0, 0.62, 6.0), (0.0, 0.62, 0.0), ortho=2.60,
           res=(1800, 1000), samples=24, roll=math.pi)

    # ---------- mode 2: TV carton stored, only upper boards installed
    scene(full_boards=False, box=True)
    render("iso_storage.png", (2.75, 3.30, 2.10), (0.0, 0.50, 0.62), lens=45, samples=24)
    render("iso_storage_side.png", (3.60, 1.15, 1.75), (0.0, 0.45, 0.58), lens=55, samples=24)
    export("model_storage.glb")

    scene(full_boards=False, box=True, xray=True)
    render("front_storage_ghost.png", (0.0, 6.0, 0.70), (0.0, 0.60, 0.70), ortho=2.60,
           res=(1800, 1150), samples=24)

    # ---------- sections
    scene(full_boards=True, slice_x=(-0.60, 0.60))
    render("section.png", (5.0, 0.62, 0.74), (0.0, 0.62, 0.74), ortho=1.66,
           res=(1500, 1500), samples=24)
    scene(full_boards=False, box=True, slice_x=(-0.60, 0.60))
    render("section_storage.png", (5.0, 0.62, 0.74), (0.0, 0.62, 0.74), ortho=1.66,
           res=(1500, 1500), samples=24)

    # ---------- numbers
    print("=== derived ===")
    print(f"y_rear (wall->sofa rear) = {y_rear*1000:.1f} mm")
    print(f"footprint total depth     = {y_front*1000:.1f} mm")
    print(f"lean angle                = {math.degrees(lean):.2f} deg")
    print(f"visible zone above back   = {(SH['board_top_z'][-1]-z_total)*1000:.0f} mm")
    print(f"tv box  y:{TV['y_inset']*1000:.0f}-{(TV['y_inset']+TV['t'])*1000:.0f} mm,"
          f" z:{(SH['foot_h']+0.02)*1000:.0f}-{(SH['foot_h']+0.02+TV['h'])*1000:.0f} mm"
          f"  top gap to 1.07 board underside = "
          f"{(SH['board_top_z'][2]-SH['board_t']-(SH['foot_h']+0.02+TV['h']))*1000:.0f} mm")
    print(f"depth in front of uprights = {(y_rear - (WALL_GAP+0.005+SH['upright_t']))*1000:.0f} mm"
          f"  vs box thickness {TV['t']*1000:.0f} mm")

main()
