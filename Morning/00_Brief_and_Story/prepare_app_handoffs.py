from pathlib import Path
import subprocess,json,xml.etree.ElementTree as ET,urllib.parse
from fractions import Fraction
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
export=root/"09_Exports"/"FFmpeg_StudioEngine"
prem=root/"09_Exports"/"Adobe_Premiere_Pro_2020"/"Import_Ready"
res=root/"09_Exports"/"DaVinci_Resolve_Studio19"/"Final_Masters"
xml_dir=root/"03_Premiere_Project"/"Interchange_XMEML_Legacy"/"Morning_V2"
for p in [prem/"Longform",prem/"Shorts",res/"Longform",res/"Shorts",xml_dir]: p.mkdir(parents=True,exist_ok=True)
ffprobe=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe"
rows=[]
for folder in ["Longform_16x9","Shorts_9x16"]:
 for f in sorted((export/folder).glob("*.mp4")):
  d=json.loads(subprocess.check_output([ffprobe,"-v","error","-show_entries","format=duration:stream=codec_type,avg_frame_rate,width,height,sample_rate","-of","json",str(f)],text=True))
  v=next(x for x in d["streams"] if x.get("codec_type")=="video"); a=next((x for x in d["streams"] if x.get("codec_type")=="audio"),{})
  fps=Fraction(v["avg_frame_rate"]); duration=float(d["format"]["duration"]); frames=round(duration*float(fps)); width,height=v["width"],v["height"]
  typ="Longform" if folder.startswith("Long") else "Shorts"
  for destdir in [prem/typ,res/typ]:
   dest=destdir/f.name
   if not dest.exists(): dest.hardlink_to(f)
  xmeml=ET.Element("xmeml",{"version":"5"}); seq=ET.SubElement(xmeml,"sequence",{"id":"sequence-1"})
  ET.SubElement(seq,"name").text=f.stem; ET.SubElement(seq,"duration").text=str(frames)
  rate=ET.SubElement(seq,"rate"); ET.SubElement(rate,"timebase").text=str(fps.numerator); ET.SubElement(rate,"ntsc").text="FALSE"
  tc=ET.SubElement(seq,"timecode"); tcr=ET.SubElement(tc,"rate"); ET.SubElement(tcr,"timebase").text=str(fps.numerator); ET.SubElement(tcr,"ntsc").text="FALSE"
  ET.SubElement(tc,"string").text="00:00:00:00"; ET.SubElement(tc,"frame").text="0"; ET.SubElement(tc,"displayformat").text="NDF"
  media=ET.SubElement(seq,"media"); video=ET.SubElement(media,"video"); fmt=ET.SubElement(video,"format"); sc=ET.SubElement(fmt,"samplecharacteristics")
  sr=ET.SubElement(sc,"rate"); ET.SubElement(sr,"timebase").text=str(fps.numerator); ET.SubElement(sr,"ntsc").text="FALSE"
  ET.SubElement(sc,"width").text=str(width); ET.SubElement(sc,"height").text=str(height); ET.SubElement(sc,"anamorphic").text="FALSE"; ET.SubElement(sc,"pixelaspectratio").text="square"; ET.SubElement(sc,"fielddominance").text="none"
  vtrack=ET.SubElement(video,"track"); vclip=ET.SubElement(vtrack,"clipitem",{"id":"clipitem-video"})
  ET.SubElement(vclip,"name").text=f.name; ET.SubElement(vclip,"duration").text=str(frames)
  cr=ET.SubElement(vclip,"rate"); ET.SubElement(cr,"timebase").text=str(fps.numerator); ET.SubElement(cr,"ntsc").text="FALSE"
  ET.SubElement(vclip,"start").text="0"; ET.SubElement(vclip,"end").text=str(frames); ET.SubElement(vclip,"in").text="0"; ET.SubElement(vclip,"out").text=str(frames)
  ET.SubElement(vclip,"enabled").text="TRUE"; ET.SubElement(vclip,"anamorphic").text="FALSE"; ET.SubElement(vclip,"alphatype").text="none"; ET.SubElement(vclip,"pixelaspectratio").text="square"
  fileel=ET.SubElement(vclip,"file",{"id":"file-1"}); ET.SubElement(fileel,"name").text=f.name; ET.SubElement(fileel,"pathurl").text=urllib.parse.quote(f.resolve().as_uri(),safe=":/"); ET.SubElement(fileel,"duration").text=str(frames)
  fr=ET.SubElement(fileel,"rate"); ET.SubElement(fr,"timebase").text=str(fps.numerator); ET.SubElement(fr,"ntsc").text="FALSE"
  fmedia=ET.SubElement(fileel,"media"); fvideo=ET.SubElement(fmedia,"video"); fsc=ET.SubElement(fvideo,"samplecharacteristics"); ET.SubElement(fsc,"width").text=str(width); ET.SubElement(fsc,"height").text=str(height)
  faudio=ET.SubElement(fmedia,"audio"); asamp=ET.SubElement(faudio,"samplecharacteristics"); ET.SubElement(asamp,"depth").text="16"; ET.SubElement(asamp,"samplerate").text=str(int(a.get("sample_rate",48000)))
  atrack=ET.SubElement(ET.SubElement(media,"audio"),"track"); aclip=ET.SubElement(atrack,"clipitem",{"id":"clipitem-audio"})
  ET.SubElement(aclip,"name").text=f.name; ET.SubElement(aclip,"duration").text=str(frames)
  ar=ET.SubElement(aclip,"rate"); ET.SubElement(ar,"timebase").text=str(fps.numerator); ET.SubElement(ar,"ntsc").text="FALSE"
  ET.SubElement(aclip,"start").text="0"; ET.SubElement(aclip,"end").text=str(frames); ET.SubElement(aclip,"in").text="0"; ET.SubElement(aclip,"out").text=str(frames); ET.SubElement(aclip,"enabled").text="TRUE"; ET.SubElement(aclip,"file",{"id":"file-1"})
  xmlfile=xml_dir/(f.stem+".xml"); ET.indent(xmeml,space="  "); ET.ElementTree(xmeml).write(xmlfile,encoding="utf-8",xml_declaration=True)
  rows.append({"file":f.name,"folder":typ,"duration_s":round(duration,3),"fps":str(fps),"resolution":f"{width}x{height}","premiere_media":str(prem/typ/f.name),"resolve_media":str(res/typ/f.name),"premiere_xml":str(xmlfile)})
(root/"12_Reports"/"premiere_xml_manifest.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
(root/"03_Premiere_Project"/"README.md").write_text("""# Adobe Premiere Pro 2020 handoff

Interchange_XMEML_Legacy/Morning_V2 contains one Final Cut Pro 7 XML interchange file per video or Short. Import each XML using File > Import in Premiere Pro 2020; the linked MP4 media is in 09_Exports/Adobe_Premiere_Pro_2020/Import_Ready.

The Premiere MCP bridge process launched and its telemetry reported healthy, but project read/write calls returned Unknown error exception against the installed Premiere Pro 2020 host. Therefore no new native PRPROJ containing these 20 Morning V2 sequences is claimed. The existing copied PRPROJ baseline is preserved separately. The XML files are import packages, not native Premiere project files.

The MP4 masters were created by the local FFmpeg Studio Engine, not rendered by Premiere.
""",encoding="utf-8")
(root/"02_Resolve_Project"/"README.md").write_text("""# DaVinci Resolve Studio 19 handoff

Morning_V2_Native contains Resolve DRP projects with a separate timeline for each long-form master and Short. Each timeline places the finished MP4 on V1 and its embedded audio on A1. The master media is also linked into 09_Exports/DaVinci_Resolve_Studio19/Final_Masters.

The MP4 files were authored by the FFmpeg Studio Engine. The Resolve projects are native editable NLE containers for review and further finishing; they are not evidence that Resolve itself performed the original render.
""",encoding="utf-8")
print(json.dumps({"premiere_xml_count":len(rows),"premiere_media_count":len(rows),"resolve_media_count":len(rows),"xml_folder":str(xml_dir)},indent=2))
