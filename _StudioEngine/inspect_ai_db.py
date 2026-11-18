import sqlite3,json,os
p=r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3'
c=sqlite3.connect(p); c.row_factory=sqlite3.Row
tables=[r[0] for r in c.execute("select name from sqlite_master where type='table' order by name") if not r[0].startswith('sqlite_')]
out={'db':p,'tables':{}}
for t in tables:
 cols=[r[1] for r in c.execute('pragma table_info('+chr(34)+t+chr(34)+')')]
 count=c.execute('select count(*) from "'+t+'"').fetchone()[0]
 item={'count':count,'columns':cols}
 if count and any(k in t.lower() for k in ['asset','segment','transcript','semantic','technical','analysis','frame','embed','media']):
  try:item['sample']=dict(c.execute('select * from "'+t+'" limit 2').fetchone())
  except Exception as e:item['sample_error']=str(e)
 out['tables'][t]=item
dst=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\ai_director_db_audit.json'
json.dump(out,open(dst,'w',encoding='utf-8'),indent=2,default=str)
print('tables',len(tables),'output',dst)
for t,x in out['tables'].items(): print(t,x['count'],','.join(x['columns']))