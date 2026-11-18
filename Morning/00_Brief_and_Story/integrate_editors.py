import json, os, subprocess
from pathlib import Path
root=Path(r'C:\davinci ai\_VideoProductionStudio')
morning=root/'Morning'
catalog=root/'_MCP_Production'/'Logs'/'mcp_tool_catalogs_summary.json'
d=json.loads(catalog.read_text(encoding='utf-8-sig'))
targets={'create_project','open_project','save_project_as','get_project_info','list_sequences','get_active_sequence','get_sequence_settings','import_media','create_sequence_from_clips','create_sequence','set_sequence_settings','export_sequence','export_sequence_job_start','get_export_job_status','validate_export_preset','export_and_verify','get_timeline_summary','get_used_media_report','set_sequence_in_out_points','clear_sequence_in_out'}
server=next(x for x in d if x.get('server')=='premiere')
tools={t['name']:{'description':t.get('description',''),'inputSchema':t.get('inputSchema',{})} for t in server.get('tools',[]) if t.get('name') in targets}
(morning/'12_Reports'/'premiere_tool_schemas.json').write_text(json.dumps(tools,indent=2),encoding='utf-8')
cfg=Path(r'C:\Tools\Obscura\VideoProductionStudio\mcp\video-production-studio.local.json')
obj=json.loads(cfg.read_text(encoding='utf-8-sig'))
entry=obj['mcpServers']['makemyclip-editor']
entry.setdefault('env',{})['MAKEMYCLIP_WHISPER_PATH']=r'C:\Tools\Obscura\VideoProductionStudio\tools\whisper-1.9.2-win-x64\Release\whisper-cli.exe'
entry['env']['MAKEMYCLIP_WHISPER_MODEL']=r'C:\Tools\Obscura\VideoProductionStudio\tools\whisper-1.9.2-win-x64\ggml-base.bin'
cfg.write_text(json.dumps(obj,indent=2),encoding='utf-8')
cli=Path(os.environ['APPDATA'])/'npm'/'node_modules'/'@makemyclip'/'editor'/'dist'/'cli.js'
node=Path(r'C:\Program Files\nodejs\node.exe')
env=os.environ.copy(); env['MAKEMYCLIP_WORKSPACE']=str(morning); env['MAKEMYCLIP_WHISPER_PATH']=entry['env']['MAKEMYCLIP_WHISPER_PATH']; env['MAKEMYCLIP_WHISPER_MODEL']=entry['env']['MAKEMYCLIP_WHISPER_MODEL']
cp=subprocess.run([str(node),str(cli),'doctor','--json'],env=env,capture_output=True,text=True,timeout=90)
report={'premiere_server_exists':Path(r'C:\Users\AMITH REDDY YANALA\AppData\Roaming\npm\node_modules\premiere-pro-mcp\dist\index.js').exists(),'premiere_tools_found':len(tools),'premiere_tools':list(tools),'makemyclip_doctor_exit':cp.returncode,'makemyclip_doctor_stdout':cp.stdout,'makemyclip_doctor_stderr':cp.stderr,'whisper_binary_exists':Path(env['MAKEMYCLIP_WHISPER_PATH']).exists(),'whisper_model_exists':Path(env['MAKEMYCLIP_WHISPER_MODEL']).exists(),'updated_mcp_config':str(cfg)}
(morning/'12_Reports'/'local_editorial_integration_audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))