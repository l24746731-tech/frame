import json
p=r'C:\davinci ai\_VideoProductionStudio\_MCP_Production\Logs\mcp_tool_catalogs_summary.json'
d=json.load(open(p,encoding='utf-8-sig'))
for server in d:
 if server.get('server') in ['resolve-live','resolve-advanced']:
  print('\nSERVER',server.get('server'),server.get('tool_count'))
  for t in server.get('tools',[]):
   if t.get('name') in ['project_manager','project_settings','media_pool','timeline','render','resolve_control']:
    print('\nTOOL',t['name'],'\n',t.get('description','')[:12000])