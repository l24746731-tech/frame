import subprocess,json,threading,queue,os,time
node=r'C:\Program Files\nodejs\node.exe'; server=r'C:\Users\AMITH REDDY YANALA\AppData\Roaming\npm\node_modules\premiere-pro-mcp\dist\index.js'
p=subprocess.Popen([node,server],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8',bufsize=1)
def recv(timeout=90):
 q=queue.Queue(); threading.Thread(target=lambda:q.put(p.stdout.readline()),daemon=True).start()
 try:s=q.get(timeout=timeout)
 except queue.Empty:raise TimeoutError('MCP wait timeout')
 if not s: raise RuntimeError('server closed stdout')
 return json.loads(s)
def send(obj):p.stdin.write(json.dumps(obj)+'\n');p.stdin.flush()
send({'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'Premiere Bridge Telemetry','version':'1'}}});init=recv()
send({'jsonrpc':'2.0','method':'notifications/initialized','params':{}})
send({'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':'get_bridge_telemetry','arguments':{}}});tele=recv()
out={'initialize':init.get('result',{}).get('serverInfo'),'telemetry':tele}
p=r'C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\premiere_bridge_telemetry.json';open(p,'w',encoding='utf-8').write(json.dumps(out,indent=2,default=str))
print(json.dumps(out,indent=2)[:18000],flush=True)
p.stdin.close();p.terminate()