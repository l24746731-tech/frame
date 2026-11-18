import json
p=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\premiere_tool_schemas.json'
d=json.load(open(p,encoding='utf-8'))
for n in ['open_project','create_project','save_project_as','import_media','create_sequence','create_sequence_from_clips','set_sequence_settings','export_sequence','export_sequence_job_start','export_and_verify','get_bridge_telemetry']:
 if n in d: print('\n### '+n+'\n'+json.dumps({'description':d[n].get('description'),'schema':d[n].get('inputSchema')},indent=2))