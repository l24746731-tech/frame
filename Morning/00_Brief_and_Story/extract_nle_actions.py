import json
from pathlib import Path
p=Path(r'C:\davinci ai\_VideoProductionStudio\_MCP_Production\Logs\mcp_tool_catalogs_summary.json')
d=json.loads(p.read_text(encoding='utf-8-sig'))
out=[]
for server in d:
 name=server.get('server','')
 if name in ('resolve-live','resolve-advanced','premiere','makemyclip'):
  out.append('\n\n### SERVER '+name+' count='+str(server.get('tool_count')))
  for t in server.get('tools',[]):
   nm=t.get('name','')
   if name.startswith('resolve') and nm in ('project_manager','project_settings','render','media_pool','timeline','timeline_item','timeline_item_color','resolve_control','timeline_versioning'):
    out.append('\n## '+nm+'\n'+t.get('description',''))
   elif name=='premiere' and any(k in nm.lower() for k in ('project','sequence','render','export','timeline','media','transcode')):
    out.append('\n## '+nm+'\n'+t.get('description','')[:2200])
   elif name=='makemyclip':
    out.append('\n## '+nm+'\n'+t.get('description','')[:1600])
dest=Path(r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\nle_api_actions.txt')
dest.write_text('\n'.join(out),encoding='utf-8')
print('wrote',dest,'lines',sum(x.count('\n')+1 for x in out))