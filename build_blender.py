"""Build sofa + sofa-back shelf model from params.json and render views.

Run: blender -b --python build_blender.py
Outputs (in ./out): iso_front.png, iso_side.png, section.png,
                    front_ghost.png, top_ghost.png, model.glb, model.blend
"""
import bpy, bmesh, math, os, struct, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import spec as SP
import views as VW

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)

S = SP.SOFA
SH = SP.SHELF
WALL_GAP = SP.WALL_GAP
y_rear = SP.Y_REAR
y_front = SP.Y_FRONT
seat_rear_y = SP.SEAT_REAR_Y
z_seat = SP.Z_SEAT
z_total = SP.Z_TOTAL
cush_t = SP.CUSHION_T
x_out = SP.X_OUT
x_in = SP.X_IN
lean = SP.LEAN
top_front_y = SP.TOP_FRONT_Y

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

    # Three front-leg columns measured from the 2026-12-19 front photo.
    # Rear legs are not visible; mirror the same x columns conservatively.
    li = S["leg_inset"]
    top_w, bottom_w = SP.LEG_TOP_W, SP.LEG_BOTTOM_W
    if slice_x is None:
        leg_xs = SP.LEG_POSITIONS_X
    else:
        leg_xs = [x for x in SP.LEG_POSITIONS_X if slice_x[0] <= x <= slice_x[1]]
        if not leg_xs:
            leg_xs = [sum(slice_x) / 2]
    for lx in leg_xs:
        for side, ly in (("rear_assumed", y_rear + li + top_w / 2),
                         ("front", y_front - li - top_w / 2)):
            bpy.ops.mesh.primitive_cone_add(
                vertices=4, radius1=bottom_w / math.sqrt(2), radius2=top_w / math.sqrt(2),
                depth=lh, end_fill_type='NGON', location=(lx, ly, lh / 2),
                rotation=(0, 0, math.pi / 4))
            leg = bpy.context.object
            leg.name = f"leg_{side}_{lx:.3f}"
            leg.data.materials.append(M["fabric_frame"])

    # Fabric skirt hanging below the frame; bottom is ~75mm above the floor.
    skirt_z = SP.BASE_SKIRT_Z
    box("skirt_front", inner_x[0], inner_x[1], y_front - 0.012, y_front,
        skirt_z, lh, M["fabric_frame"])
    box("skirt_rear", inner_x[0], inner_x[1], y_rear, y_rear + 0.012,
        skirt_z, lh, M["fabric_frame"])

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
    yb0, yb1 = SP.BOARD_Y0, SP.BOARD_Y1
    y_up0, y_up1 = SP.UPRIGHT_Y0, SP.UPRIGHT_Y1

    centers = SH["upright_centers_x"]
    if slice_x is not None:
        centers = [c for c in centers if slice_x[0] - 0.03 <= c <= slice_x[1] + 0.03]
        if not centers:
            centers = [sum(slice_x) / 2.0]

    for c in centers:
        ux0, ux1 = c - SH["upright_w"] / 2, c + SH["upright_w"] / 2
        # upright
        box(f"upright_{c:.3f}", ux0, ux1, y_up0, y_up1, SH["foot_h"], SP.UPRIGHT_TOP_Z,
            M["steel"])
        # fixed product foot: 350mm long x 70mm wide x 50mm high
        fy0, fy1 = (SP.FOOT_Y0, SP.FOOT_Y0 + fl) if foot_len is not None else (SP.FOOT_Y0, SP.FOOT_Y1)
        fx0, fx1 = c - SH["foot_w"] / 2, c + SH["foot_w"] / 2
        box(f"foot_ok_{c:.3f}", fx0, fx1, fy0, fy1, 0.0, SH["foot_h"], M["steel"])
        # brackets + board for each level (board is a shared long slab)
    # boards
    for zi, zt in enumerate(SH["board_top_z"]):
        if levels is not None and zi not in levels:
            continue
        bx0, bx1 = (-SH["board_len"] / 2, SH["board_len"] / 2)
        if slice_x is not None:
            bx0, bx1 = slice_x
        board = box(f"board_{zi}", bx0, bx1, yb0, yb1, zt - SH["board_t"], zt, M["board"])
        # Round the outer board edges before cutting notches; beveling after booleans
        # can create non-manifold edges at notch corners.
        bevel = board.modifiers.new("edge_radius", 'BEVEL')
        bevel.width = SH["edge_radius"]
        bevel.segments = 3
        bevel.limit_method = 'ANGLE'
        bevel.angle_limit = math.radians(30)
        bpy.context.view_layer.objects.active = board
        bpy.ops.object.modifier_apply(modifier=bevel.name)
        # Every board has rear-open U notches; the top board engages the uprights.
        if slice_x is None:
            for c in centers:
                cutter = box(f"notch_cutter_{zi}_{c:.3f}",
                             c - SP.NOTCH_W / 2, c + SP.NOTCH_W / 2,
                             yb0 - 0.01, yb0 + SP.NOTCH_DEPTH,
                             zt - SH["board_t"] - 0.01, zt + 0.01, M["steel"])
                cut_bevel = cutter.modifiers.new("notch_corner_r", 'BEVEL')
                cut_bevel.width = SH["notch_corner_r"]
                cut_bevel.segments = 4
                cut_bevel.limit_method = 'ANGLE'
                cut_bevel.angle_limit = math.radians(30)
                bpy.context.view_layer.objects.active = cutter
                bpy.ops.object.modifier_apply(modifier=cut_bevel.name)
                bpy.context.view_layer.objects.active = board
                mod = board.modifiers.new(f"notch_{c:.3f}", 'BOOLEAN')
                mod.operation = 'DIFFERENCE'
                mod.solver = 'EXACT'
                mod.object = cutter
                bpy.ops.object.modifier_apply(modifier=mod.name)
                bpy.data.objects.remove(cutter, do_unlink=True)
            # Bottom pilot holes for the bracket screws.
            for c in centers:
                bpy.ops.mesh.primitive_cylinder_add(
                    vertices=24, radius=SP.FIXING["pilot_diameter"] / 2,
                    depth=SP.FIXING["pilot_depth"],
                    location=(c, SP.SCREW_Y, zt - SH["board_t"] + SP.FIXING["pilot_depth"] / 2))
                cutter = bpy.context.object
                cutter.name = f"pilot_cutter_{zi}_{c:.3f}"
                bpy.context.view_layer.objects.active = board
                mod = board.modifiers.new(f"pilot_{c:.3f}", 'BOOLEAN')
                mod.operation = 'DIFFERENCE'
                mod.solver = 'EXACT'
                mod.object = cutter
                bpy.ops.object.modifier_apply(modifier=mod.name)
                bpy.data.objects.remove(cutter, do_unlink=True)
        # brackets under each board (skip the one sitting on the upright top only for looks)
        for c in centers:
            z_arm_top = zt - SH["board_t"]
            arm_x0, arm_x1 = c - SH["upright_w"] / 2 + 0.004, c + SH["upright_w"] / 2 - 0.004
            box(f"brk_arm_{zi}_{c:.3f}", arm_x0, arm_x1, y_up1, y_up1 + SH["bracket_len"],
                z_arm_top - SH["bracket_th"], z_arm_top, M["steel"])
            box(f"brk_plate_{zi}_{c:.3f}", arm_x0, arm_x1, y_up1, y_up1 + 0.004,
                z_arm_top - SH["bracket_plate_h"], z_arm_top, M["steel"])
            # Schematic screw from below the bracket into the board.
            screw_len = SH["bracket_th"] + SP.FIXING["penetration"]
            screw_z0 = z_arm_top - SH["bracket_th"]
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=20, radius=SP.FIXING["screw_diameter"] / 2,
                depth=screw_len, location=(c, SP.SCREW_Y, screw_z0 + screw_len / 2))
            shaft = bpy.context.object
            shaft.name = f"screw_{zi}_{c:.3f}"
            shaft.data.materials.append(M["steel"])
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=20, radius=SP.FIXING["head_diameter"] / 2,
                depth=SP.FIXING["head_height"],
                location=(c, SP.SCREW_Y, screw_z0 - SP.FIXING["head_height"] / 2))
            head = bpy.context.object
            head.name = f"screw_head_{zi}_{c:.3f}"
            head.data.materials.append(M["steel"])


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


def render_view(name, view_name, samples=16):
    """Render an orthographic view using the shared VIEWS definition."""
    v = VW.VIEWS[view_name]
    sc = setup_render(samples=samples, res=tuple(v["res"]))
    sc.render.film_transparent = True
    cam = bpy.data.objects.get("cam") or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    if cam.name not in bpy.context.collection.objects:
        bpy.context.collection.objects.link(cam)
    cam.location = v["camera"]
    right = Vector(v["right"])
    up = Vector(v["up"])
    back = -Vector(v["forward"])
    cam.rotation_euler = Matrix((right, up, back)).transposed().to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = v["ortho_scale"]
    sc.camera = cam
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("rendered view", name, view_name)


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

    def scene(slice_x=None, xray=False):
        clear_scene()
        build_wall_floor(wide=slice_x is None)
        build_sofa(slice_x=slice_x)
        build_shelf(slice_x=slice_x)
        ghost(xray, GHOST)

    def export(name):
        bpy.ops.object.select_all(action='SELECT')
        try:
            bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, name),
                                      export_format='GLB', use_selection=True,
                                      export_apply=True)
        except Exception as e:
            print("glb export failed:", e)

    def export_boards():
        bpy.ops.object.select_all(action='DESELECT')
        for ob in bpy.data.objects:
            if ob.name.startswith("board_"):
                ob.select_set(True)
        try:
            bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "boards.glb"),
                                      export_format='GLB', use_selection=True,
                                      export_apply=True)
        except Exception as e:
            print("boards glb export failed:", e)

    def write_stl(filepath, objects, translation=(0.0, 0.0, 0.0), scale=1000.0):
        """Binary STL in millimetres, without relying on Blender's STL add-on."""
        depsgraph = bpy.context.evaluated_depsgraph_get()
        tris = []
        for ob in objects:
            ev = ob.evaluated_get(depsgraph)
            mesh = ev.to_mesh()
            mw = ob.matrix_world
            verts = []
            for v in mesh.vertices:
                p = mw @ v.co
                verts.append(((p.x + translation[0]) * scale,
                              (p.y + translation[1]) * scale,
                              (p.z + translation[2]) * scale))
            mesh.calc_loop_triangles()
            for tri in mesh.loop_triangles:
                idx = list(tri.vertices)
                tris.append((idx[0], idx[1], idx[2], verts))
            ev.to_mesh_clear()
        with open(filepath, "wb") as f:
            header = b"sofa-model shelf boards - units: mm".ljust(80, b"\0")
            f.write(header)
            f.write(struct.pack("<I", len(tris)))
            for ia, ib, ic, verts in tris:
                a, b, c = verts[ia], verts[ib], verts[ic]
                u = [b[i] - a[i] for i in range(3)]
                v = [c[i] - a[i] for i in range(3)]
                n = [u[1]*v[2] - u[2]*v[1],
                     u[2]*v[0] - u[0]*v[2],
                     u[0]*v[1] - u[1]*v[0]]
                ln = math.sqrt(sum(x*x for x in n)) or 1.0
                n = [x / ln for x in n]
                f.write(struct.pack("<12fH", n[0], n[1], n[2],
                                    a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2], 0))
        print("wrote", filepath, len(tris), "triangles")

    def export_board_stls():
        boards = [bpy.data.objects[f"board_{i}"] for i in range(len(SH["board_top_z"]))]
        write_stl(os.path.join(OUT, "shelf_boards_assembly.stl"), boards)
        write_stl(os.path.join(OUT, "board_slotted.stl"), [boards[0]],
                  translation=(0.0, -SP.BOARD_Y0, -(SH["board_top_z"][0] - SH["board_t"])))

    # ---------- display scene: 3 boards
    scene()
    render("iso_front.png", (2.75, 3.30, 2.10), (0.0, 0.50, 0.62), lens=45, samples=24)
    render("iso_side.png", (3.70, 1.65, 1.85), (0.0, 0.45, 0.60), lens=55, samples=24)
    render("side_ortho.png", (5.0, 0.62, 0.72), (0.0, 0.62, 0.72), ortho=1.60,
           res=(1500, 1500), samples=24)
    export("model.glb")
    export_boards()
    export_board_stls()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "model.blend"))

    # ---------- model-rendered drawing views
    scene(xray=True)
    render_view("front_ghost.png", "front", samples=16)
    render_view("top_ghost.png", "top", samples=16)

    scene(slice_x=(-0.60, 0.60))
    render_view("section.png", "side", samples=16)

    # Single board and notch detail, rendered from the same Boolean mesh.
    clear_scene()
    build_shelf(levels=[0])
    for ob in list(bpy.data.objects):
        if not ob.name.startswith("board_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    render_view("board_plan.png", "board", samples=16)
    render_view("notch_detail.png", "notch", samples=20)

    # ---------- numbers
    print("=== derived ===")
    print(f"y_rear (wall->sofa rear) = {y_rear*1000:.1f} mm")
    print(f"footprint total depth     = {y_front*1000:.1f} mm")
    print(f"lean angle                = {math.degrees(lean):.2f} deg")
    print(f"visible zone above back   = {(SH['board_top_z'][-1]-z_total)*1000:.0f} mm")
    print(f"board tops                 = {[round(z*1000) for z in SH['board_top_z']]} mm")
    print(f"depth in front of uprights = {SP.FRONT_CLEAR_DEPTH*1000:.0f} mm")
    print(f"support centre span        = {SP.SUPPORT_CENTER_SPAN*1000:.0f} mm")
    print(f"clear upright span         = {SP.CLEAR_SPAN*1000:.0f} mm")

main()
