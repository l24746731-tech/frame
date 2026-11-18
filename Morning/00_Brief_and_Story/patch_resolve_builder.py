from pathlib import Path

src=Path(r"C:\davinci ai\_VideoProductionStudio\_MCP_Production\Logs\build_resolve_projects.py")
dst=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\build_resolve_morning_v2.py")
s=src.read_text(encoding="utf-8-sig")

def sub(old,new,label):
    global s
    if old not in s: raise SystemExit("PATCH_FAILED: "+label)
    s=s.replace(old,new,1)
    print("PATCHED",label)

sub('OUT=WORK/"_MCP_Production"',
    'OUT=WORK/"Morning"',
    "Morning output root")
sub('spec=importlib.util.spec_from_file_location("travel_edits",WORK/"tools"/"render_travel_edits.py")',
    'spec=importlib.util.spec_from_file_location("travel_edits",WORK/"Morning"/"00_Brief_and_Story"/"render_morning_v2.py")',
    "V2 edit definitions")
sub('project_name=f"_mcp_gm_{group_name}_20261115"',
    'project_name=f"Morning_Resolve_V2_{group_name.title()}"',
    "unique V2 project names")
sub('project_dir=OUT/"Resolve"/group_name.title()',
    'project_dir=OUT/"02_Resolve_Project"/"Native_DRP"/"Resolve_Studio19"/group_name.title()',
    "native DRP folder")
sub('''    q=ROOT/seg["file"]
  return q if q.exists() else None''',
    '''    q=WORK/"_StudioEngine"/"workspace"/"AI_Director"/"source_media"/seg["file"]
  if not q.exists(): q=ROOT/seg["file"]
  return q if q.exists() else None''',
    "source media hardlink paths")
sub(''' "vintage":{"Slope":[1.050,1.015,0.945],"Offset":[0.018,0.010,-0.004],"Power":[1.015,1.005,0.985],"Saturation":0.84}
 }.get(style,''',
    ''' "vintage":{"Slope":[1.050,1.015,0.945],"Offset":[0.018,0.010,-0.004],"Power":[1.015,1.005,0.985],"Saturation":0.84},
 "luxury":{"Slope":[1.035,1.025,0.985],"Offset":[0.010,0.006,0.001],"Power":[1.010,1.000,1.015],"Saturation":0.94},
 "documentary":{"Slope":[1.025,1.020,1.010],"Offset":[0.004,0.003,0.003],"Power":[1.000,1.000,1.000],"Saturation":1.00},
 "nostalgic":{"Slope":[1.025,1.010,0.975],"Offset":[0.020,0.012,0.003],"Power":[1.020,1.010,1.000],"Saturation":0.86}
 }.get(style,''',
    "additional style CDL profiles")
sub('''   if video_item_ids:
    grade=call("resolve-live","timeline_item_color",{"action":"apply_look_to_items","params":{"target_ids":video_item_ids,"cdl":{"NodeIndex":1,**style_cdl(edit["style"])},"dry_run":False}})
    row["grade"]=grade''',
    '''   if video_item_ids:
    grade_items=[]
    for timeline_item_id in video_item_ids:
     gr=call("resolve-live","timeline_item_color",{"action":"safe_set_cdl","params":{"timeline_item_id":timeline_item_id,"cdl":{"NodeIndex":1,**style_cdl(edit["style"])}}})
     grade_items.append(gr)
    row["grade"]={"success":all(bool(x.get("success")) for x in grade_items),"items":grade_items}''',
    "non-destructive per-item CDL")
sub('(OUT/"Logs"/(group_name+"_resolve_build_manifest.json"))',
    '(OUT/"12_Reports"/(group_name+"_resolve_build_manifest.json"))',
    "resolve manifest path")
sub('(OUT/"Logs"/"resolve_build_summary.json")',
    '(OUT/"12_Reports"/"resolve_build_summary.json")',
    "resolve summary path")

# Ensure output directories exist before writing reports.
sub('project_dir.mkdir(parents=True,exist_ok=True)',
    'project_dir.mkdir(parents=True,exist_ok=True); (OUT/"12_Reports").mkdir(parents=True,exist_ok=True)',
    "create report directory")

dst.parent.mkdir(parents=True,exist_ok=True)
dst.write_text(s,encoding="utf-8")
print("CREATED",dst)
