import json
from pathlib import Path
p=Path(r'C:\davinci ai\_VideoProductionStudio\_MCP_Production\Logs\mcp_tool_catalogs_summary.json')
d=json.loads(p.read_text(encoding='utf-8-sig'))
sel=[]
for server in d:
 name=server.get('server','')
 if any(k in name.lower() for k in ('resolve','premiere','makemyclip')):
  tools=[]
  for t in server.get('tools',[]):
   nm=t.get('name','')
   if any(k in nm.lower() for k in ('render','project','timeline','media_pool','sequence','export','color','import','save','open','media')):
    tools.append({'name':nm,'description':t.get('description',''),'inputSchema':t.get('inputSchema',{})})
  sel.append({'server':name,'tool_count':server.get('tool_count'),'tools':tools})
out=Path(r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\nle_tool_schema_extract.json')
out.write_text(json.dumps(sel,indent=2),encoding='utf-8')
print([(x['server'],x['tool_count'],len(x['tools'])) for x in sel])