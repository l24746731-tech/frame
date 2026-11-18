
import bpy, math, sys, os
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
title=args[0] if len(args)>0 else "THE WAY TO THE CLOUDS"
subtitle=args[1] if len(args)>1 else "GUWAHATI  /  MEGHALAYA"
out=args[2] if len(args)>2 else r"C:\temp\blender_title.mp4"
accent_name=args[3] if len(args)>3 else "teal"
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
for db in (bpy.data.curves,bpy.data.meshes,bpy.data.materials,bpy.data.cameras,bpy.data.lights):
    pass
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE"
scene.eevee.taa_render_samples=16
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.render.fps=24;scene.frame_start=1;scene.frame_end=72
scene.render.image_settings.color_mode="RGB"
scene.render.image_settings.file_format="PNG"
scene.render.ffmpeg.format="MPEG4";scene.render.ffmpeg.codec="H264"
scene.render.ffmpeg.constant_rate_factor="HIGH"
frame_dir=os.path.splitext(out)[0]+"_frames"
os.makedirs(frame_dir,exist_ok=True)
scene.render.filepath=os.path.join(frame_dir,"frame_")
scene.render.film_transparent=False
scene.view_settings.view_transform="Standard"
world=bpy.data.worlds.new("Studio Night World") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world=world;world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(0.002,0.012,0.016,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=0.6
def emissive(name,color,strength):
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);mat.use_nodes=True
    nt=mat.node_tree;nt.nodes.clear();outn=nt.nodes.new("ShaderNodeOutputMaterial")
    em=nt.nodes.new("ShaderNodeEmission");em.inputs["Color"].default_value=(*color,1);em.inputs["Strength"].default_value=strength
    nt.links.new(em.outputs["Emission"],outn.inputs["Surface"])
    return mat,em
bgmat,_=emissive("Deep Teal Background",(0.004,0.028,0.034),1.0)
linecolor=(0.04,0.46,0.44) if accent_name=="teal" else (0.74,0.36,0.13)
linemat,_=emissive("Topographic Contours",linecolor,1.25)
brightmat,brightem=emissive("Title Ivory",(0.88,0.93,0.88),1.35)
accentmat,accentem=emissive("Accent",linecolor,1.6)
# Background plane
bpy.ops.mesh.primitive_plane_add(size=40,location=(0,0,-1.1))
plane=bpy.context.object;plane.name="Matte cartographic ground";plane.data.materials.append(bgmat)
# Topographic contour bands: irregular closed curves, animated with a small drift.
for ring in range(25):
    curve=bpy.data.curves.new("Contour_%02d"%ring,"CURVE");curve.dimensions="3D";curve.resolution_u=1
    curve.bevel_depth=0.009 if ring%4 else 0.014;curve.bevel_resolution=2
    spline=curve.splines.new("POLY");N=180;spline.points.add(N-1)
    radius=2.4+ring*0.31
    phase=ring*0.41
    for i in range(N):
        t=2*math.pi*i/(N-1)
        wobble=1+0.045*math.sin(3*t+phase)+0.024*math.sin(7*t-phase*0.7)
        x=radius*math.cos(t)*wobble
        y=radius*0.58*math.sin(t)*wobble+0.28*math.sin(2*t+phase)
        spline.points[i].co=(x,y,-0.15+0.003*ring,1)
    obj=bpy.data.objects.new("Contour line %02d"%ring,curve);scene.collection.objects.link(obj);obj.data.materials.append(linemat)
    obj.scale=(0.94,0.94,1);obj.keyframe_insert(data_path="scale",frame=1)
    obj.scale=(1.035,1.035,1);obj.keyframe_insert(data_path="scale",frame=72)
# Camera
camdata=bpy.data.cameras.new("Topographic Title Camera");cam=bpy.data.objects.new("Topographic Title Camera",camdata)
scene.collection.objects.link(cam);cam.location=(0,0,20);cam.rotation_euler=(0,0,0);camdata.type="ORTHO";camdata.ortho_scale=19
scene.camera=cam;camdata.ortho_scale=20.0;camdata.keyframe_insert(data_path="ortho_scale",frame=1)
camdata.ortho_scale=17.7;camdata.keyframe_insert(data_path="ortho_scale",frame=72)
def add_text(body,name,size,loc,mat,fontpath=None):
    cu=bpy.data.curves.new(name,"FONT");cu.body=body;cu.size=size;cu.align_x="CENTER";cu.align_y="CENTER";cu.space_character=1.08
    if fontpath and os.path.exists(fontpath):
        try:cu.font=bpy.data.fonts.load(fontpath)
        except:pass
    ob=bpy.data.objects.new(name,cu);scene.collection.objects.link(ob);ob.location=loc;ob.data.materials.append(mat)
    ob.scale=(0.94,0.94,0.94);ob.keyframe_insert(data_path="scale",frame=1)
    ob.scale=(1,1,1);ob.keyframe_insert(data_path="scale",frame=34)
    return ob
fontbold=r"C:\Windows\Fonts\segoeuib.ttf";fontreg=r"C:\Windows\Fonts\segoeui.ttf"
add_text("FIELD FILM  /  NORTH EAST INDIA","Eyebrow",0.25,(0,1.55,0.8),accentmat,fontreg)
add_text(title,"Main title",0.84,(0,0.30,0.8),brightmat,fontbold)
add_text(subtitle,"Subtitle",0.30,(0,-0.58,0.8),accentmat,fontreg)
# Thin editorial rules
for y in (1.12,-0.94):
    cu=bpy.data.curves.new("Editorial Rule","CURVE");cu.dimensions="3D";cu.bevel_depth=0.008
    sp=cu.splines.new("POLY");sp.points.add(1);sp.points[0].co=(-4.3,y,0.8,1);sp.points[1].co=(4.3,y,0.8,1)
    ob=bpy.data.objects.new("Editorial Rule",cu);scene.collection.objects.link(ob);ob.data.materials.append(accentmat)
# Small animated corner markers
for x in (-7.6,7.6):
    for y in (-3.9,3.9):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=6,radius=0.045,location=(x,y,0.8))
        bpy.context.object.data.materials.append(accentmat)
# Lighting is not needed for emission materials, but provides a physically valid scene setup.
ld=bpy.data.lights.new("Soft top light","AREA");lo=bpy.data.objects.new("Soft top light",ld);scene.collection.objects.link(lo)
lo.location=(0,0,8);ld.energy=220;ld.shape="DISK";ld.size=10
scene.frame_set(1)
bpy.ops.render.render(animation=True)
print("BLENDER_TITLE_RENDERED",out,flush=True)
