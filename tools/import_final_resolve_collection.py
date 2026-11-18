from pathlib import Path
import os, json, math, subprocess, sys, traceback
ROOT=Path(r'C:\davinci ai\_VideoProductionStudio')
PLAN=json.loads((ROOT/'edit_plan.json').read_text(encoding='utf-8'))
RESOLVE_VENV=Path(r'C:\Users\AMITH REDDY YANALA\AppData\Local\davinci-resolve-mcp\venv\Scripts\python.exe')
FF=Path(r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe')
BED_DIR=ROOT/'03_DaVinci_Resolve'/'music_beds'; BED_DIR.mkdir(parents=True,exist_ok=True)
import DaVinciResolveScript as d
app=d.scriptapp('Resolve')
if not app: raise RuntimeError('DaVinci Resolve scripting connection unavailable')
pm=app.GetProjectManager()
project_name='Guwahati Meghalaya - Final Edit Collection'
existing=pm.GetProjectListInCurrentFolder() or []
project=pm.LoadProject(project_name) if project_name in existing else pm.CreateProject(project_name)
if not project: raise RuntimeError('Could not create final Resolve project')
mp=project.GetMediaPool(); results=[]
for edit in PLAN:
    edit_id=edit['id']
    xml=ROOT/'07_Project_Files'/'DaVinci'/edit_id/(edit_id+'.fcpxml')
    if not xml.exists():
        results.append({'id':edit_id,'status':'missing_fcpxml'}); print('MISSING_XML',edit_id,flush=True); continue
    try:
        timeline=mp.ImportTimelineFromFile(str(xml))
        if not timeline:
            raise RuntimeError('ImportTimelineFromFile returned None')
        fps=float(edit.get('fps',24))
        start=int(timeline.GetStartFrame()); end=int(timeline.GetEndFrame())
        frames=max(1,end-start); duration=frames/fps
        # Make the selected licensed music bed exactly match the imported Resolve timeline duration.
        music_src=ROOT/'02_Audio'/(edit['music']+'.mp3')
        bed=BED_DIR/(edit_id+'.m4a')
        vol=float(edit.get('music_volume',0.65)); db=20*math.log10(max(vol,0.001))
        fade_dur=min(3.0,max(0.5,duration/3)); fade_start=max(0.0,duration-fade_dur)
        af=f'volume={db:.2f}dB,afade=t=in:st=0:d=1.5,afade=t=out:st={fade_start:.3f}:d={fade_dur:.3f}'
        cmd=[str(FF),'-y','-hide_banner','-loglevel','error','-stream_loop','-1','-i',str(music_src),'-t',f'{duration:.4f}','-vn','-af',af,'-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-movflags','+faststart',str(bed)]
        proc=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
        if proc.returncode: raise RuntimeError('Music bed encode: '+proc.stderr[-500:])
        # Add a dedicated second audio track for music; keep camera/location audio on A1.
        while timeline.GetTrackCount('audio')<2:
            if not timeline.AddTrack('audio'):
                raise RuntimeError('Could not add A2 music track')
        bed_item_list=mp.ImportMedia([str(bed)])
        if not bed_item_list: raise RuntimeError('Music bed import returned no media pool item')
        source_end=max(0,round(duration*fps)-1)
        appended=mp.AppendToTimeline([{'mediaPoolItem':bed_item_list[0],'startFrame':0,'endFrame':source_end,'recordFrame':start,'trackIndex':2,'mediaType':2}])
        if not appended: raise RuntimeError('Music bed could not be appended to A2')
        pm.SaveProject()
        result={'id':edit_id,'status':'imported','timeline':timeline.GetName(),'duration_sec':round(duration,3),'video_tracks':timeline.GetTrackCount('video'),'audio_tracks':timeline.GetTrackCount('audio'),'resolution':[timeline.GetSetting('timelineResolutionWidth'),timeline.GetSetting('timelineResolutionHeight')],'fps':timeline.GetSetting('timelineFrameRate'),'music':edit['music'],'music_clip':'A2'}
        results.append(result); print('RESOLVE_FINAL_IMPORT',json.dumps(result,ensure_ascii=False),flush=True)
    except Exception as exc:
        item={'id':edit_id,'status':'error','error':str(exc),'trace':traceback.format_exc()[-900:]}
        results.append(item); print('RESOLVE_IMPORT_ERROR',json.dumps(item,ensure_ascii=False),flush=True)
        try: pm.SaveProject()
        except: pass
out=ROOT/'03_DaVinci_Resolve'/'final_resolve_import_results.json'
out.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
print('FINAL_RESOLVE_IMPORT_DONE',sum(x['status']=='imported' for x in results),'/',len(results),flush=True)


