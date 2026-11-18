import bpy, math, os
from mathutils import Vector
from pathlib import Path

OUT=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\16_Quality_Reframe_Studio\CGI")
FRAMES=OUT/"frames"
FRAMES.mkdir(parents=True,exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.materials,bpy.data.curves,bpy.data.meshes,bpy.data.cameras,bpy.data.lights):
    for x in list(datablocks):
        if x.users==0: datablocks.remove(x)

def emission(name,color,strength=1.0,metallic=0.0,roughness=0.4):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    nodes=m.node_tree.nodes;nodes.clear()
    out=nodes.new("ShaderNodeOutputMaterial");em=nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value=(*color,1);em.inputs["Strength"].default_value=strength
    m.node_tree.links.new(em.outputs[0],out.inputs["Surface"])
    return m
teal=emission("FRAME Teal Emission",(0.08,0.86,0.79),2.2)
gold=emission("FRAME Warm Gold",(0.95,0.58,0.22),1.8)
white=emission("FRAME Soft White",(0.78,0.9,1.0),1.25)
blue=emission("FRAME Deep Blue",(0.035,0.16,0.36),0.8)
bgmat=emission("FRAME Midnight Background",(0.004,0.012,0.024),0.55)

# A dark seamless backing plane.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-3.2))
plane=bpy.context.object;plane.name="Midnight seamless stage";plane.data.materials.append(bgmat)

# Central rotating wireframe globe: abstract world / production network.
bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=2.15,location=(0,1.25,0))
globe=bpy.context.object;globe.name="CGI wireframe globe";globe.data.materials.append(teal)
wire=globe.modifiers.new("Fine luminous longitude / latitude mesh","WIREFRAME")
wire.thickness=0.012;wire.use_replace=True
bev=globe.modifiers.new("Soft wire highlights","BEVEL");bev.width=0.008;bev.segments=2
globe.rotation_euler=(math.radians(13),math.radians(-8),0)
globe.keyframe_insert(data_path="rotation_euler",frame=1)
globe.rotation_euler.z=math.tau
globe.keyframe_insert(data_path="rotation_euler",frame=120)

# Three inclined orbital rings.
rings=[]
for i,(radius,minor,mat,tilt,phase) in enumerate([
    (2.65,.020,gold,24,0),(3.05,.012,teal,-18,38),(3.55,.009,white,48,-22)]):
    bpy.ops.mesh.primitive_torus_add(major_segments=128,minor_segments=12,location=(0,1.25,-.35+i*.08),
        major_radius=radius,minor_radius=minor)
    o=bpy.context.object;o.name=f"Orbital VFX ring {i+1}";o.rotation_euler.x=math.radians(tilt)
    o.rotation_euler.y=math.radians(phase);o.data.materials.append(mat);rings.append(o)
    o.keyframe_insert(data_path="rotation_euler",frame=1)
    o.rotation_euler.z += math.radians(70 if i%2==0 else -54)
    o.keyframe_insert(data_path="rotation_euler",frame=120)

# Small orbiting signal nodes and connecting arcs.
for i in range(18):
    angle=math.tau*i/18
    radius=3.65+(0.22 if i%3==0 else 0)
    loc=(math.cos(angle)*radius,1.25+math.sin(angle)*radius*.54,-.1+0.1*math.sin(angle*2))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=.045 if i%3 else .075,location=loc)
    dot=bpy.context.object;dot.name=f"Signal particle {i+1}";dot.data.materials.append(gold if i%4==0 else teal)
    dot.keyframe_insert(data_path="location",frame=1)
    dot.location.x += .24*math.sin(angle);dot.location.y += .14*math.cos(angle)
    dot.keyframe_insert(data_path="location",frame=120)

def add_text(body,name,loc,size,mat,extrude=.025,bevel=.008,spacing=1.05):
    cu=bpy.data.curves.new(name,"FONT");cu.body=body;cu.align_x="CENTER";cu.align_y="CENTER"
    cu.size=size;cu.extrude=extrude;cu.bevel_depth=bevel;cu.bevel_resolution=3;cu.space_character=spacing
    ob=bpy.data.objects.new(name,cu);bpy.context.collection.objects.link(ob);ob.location=loc
    ob.data.materials.append(mat)
    return ob

top=add_text("VISUAL PRODUCTION SYSTEMS","Top micro typography",(0,4.45,.2),.24,teal,.006,.002,1.2)
main=add_text("FRAME STUDIO","Main 3D extruded title",(0,-2.65,.15),1.15,white,.12,.018,1.1)
sub=add_text("CINEMATIC  /  VFX  /  POST","Subtitle typography",(0,-3.65,.15),.32,gold,.012,.004,1.3)
tag=add_text("LOCAL-FIRST CREATIVE ENGINE","Footer typography",(0,-4.65,.15),.21,teal,.005,.002,1.1)
for ob in (main,sub,tag):
    ob.scale=(.82,.82,.82);ob.keyframe_insert(data_path="scale",frame=1)
    ob.scale=(1,1,1);ob.keyframe_insert(data_path="scale",frame=28)
    ob.keyframe_insert(data_path="scale",frame=120)

# Subtle horizontal data lines.
for i in range(7):
    y=-1.45+i*.22
    cu=bpy.data.curves.new(f"Data trace {i+1}","CURVE");cu.dimensions="3D";cu.bevel_depth=.006;cu.bevel_resolution=2
    sp=cu.splines.new("POLY");sp.points.add(1)
    sp.points[0].co=(-5.8,y,-.35,1);sp.points[1].co=(5.8,y,-.35,1)
    ob=bpy.data.objects.new(f"Data trace {i+1}",cu);bpy.context.collection.objects.link(ob);ob.data.materials.append(teal if i%2 else blue)

# Camera looks directly down the XY title plane.
camdata=bpy.data.cameras.new("FRAME Studio ident camera");cam=bpy.data.objects.new("FRAME Studio ident camera",camdata)
bpy.context.collection.objects.link(cam);cam.location=(0,0,19);cam.rotation_euler=(0,0,0)
camdata.type="ORTHO";camdata.ortho_scale=13.7;bpy.context.scene.camera=cam

# Large soft studio key plus a narrow gold rim.
def area(name,loc,power,color,size):
    ld=bpy.data.lights.new(name,"AREA");ld.energy=power;ld.color=color;ld.shape="DISK";ld.size=size
    ob=bpy.data.objects.new(name,ld);bpy.context.collection.objects.link(ob);ob.location=loc
    direction=Vector((0,0,0))-ob.location;ob.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
area("Soft cyan top light",(0,5,9),1600,(.25,.8,1),8)
area("Warm edge light",(5,-4,6),1100,(1,.55,.23),6)
area("Cool fill light",(-5,-2,5),850,(.15,.45,1),7)

scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE"
scene.eevee.taa_render_samples=48
scene.render.resolution_x=1920;scene.render.resolution_y=1080;scene.render.resolution_percentage=100
scene.render.fps=24;scene.frame_start=1;scene.frame_end=120
scene.render.image_settings.file_format="PNG";scene.render.image_settings.color_mode="RGB"
scene.render.filepath=str(FRAMES/"frame_")
scene.render.film_transparent=False
scene.view_settings.view_transform="AgX"
scene.world.color=(.004,.01,.02)
scene.render.image_settings.color_mode="RGB"
scene.render.use_file_extension=True

# Emissive materials and area lighting provide the glow-ready CGI look.
# Blender 5.2 migrated scene compositor ownership to node-group assignments; keep
# the portable scene render stable here and add post-glow in the FFmpeg finishing pass.

# Default Blender keyframe interpolation is Bezier; set a deterministic first frame.
scene.frame_set(1)
scene.render.image_settings.color_depth="8"
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"FRAME_Studio_CGI_Ident.blend"))
bpy.ops.render.render(animation=True)
print("FRAME_STUDIO_CGI_RENDER_COMPLETE",str(FRAMES),flush=True)
