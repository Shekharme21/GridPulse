import urllib.error
import os,json,re,urllib.request
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
os.chdir(Path(__file__).parent)
if Path('.env').exists():
 for line in Path('.env').read_text().splitlines():
  if '=' in line and not line.startswith('#'):
   k,v=line.split('=',1); os.environ.setdefault(k.strip(),v.strip())
GRID=[dict(id=f'F{i}',station=s,status='Alarm' if i==3 else 'Normal',reading='Simulated alarm' if i==3 else 'Within demo range') for i,s in enumerate(['A','A','B','B','C','D','E','E'],1)]
def analyze(report):
 key=os.getenv('GEMINI_API_KEY'); source='Local demo matcher'; match=re.search(r'\b(?:feeder\s*[- ]?|f)([1-8])\b',report,re.I); station=re.search(r'\b(?:substation|station)\s+([A-E])\b',report,re.I)
 candidates=[x for x in GRID if (not match or x['id']==f'F{match[1]}') and (not station or x['station']==station[1].upper())]; chosen=candidates[0]['id'] if len(candidates)==1 else None
 if key:
  model=os.getenv('GEMINI_MODEL','gemini-3.8-flash'); assert re.fullmatch(r'[\w.-]+',model)
  prompt='Classify a fictional training report against this fictional grid. Return JSON only with feeder (one of F1..F8 or null if ambiguous). Never give electrical instructions. Grid: '+json.dumps(GRID)+' Report: '+json.dumps(report)
  req=urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent',data=json.dumps({'contents':[{'parts':[{'text':prompt}]}],'generationConfig':{'responseMimeType':'application/json'}}).encode(),headers={'x-goog-api-key':key,'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=30) as response: data=json.load(response)
  result=json.loads(data['candidates'][0]['content']['parts'][0]['text']); proposed=result.get('feeder'); chosen=proposed if proposed in [x['id'] for x in candidates] else None; source='Gemini classification'
 row=next((x for x in GRID if x['id']==chosen),None)
 return {'section':f"Substation {row['station']} / Feeder {row['id'][1:]}" if row else 'Unresolved — review required','confidence':'High match' if row and match and station else 'Moderate match' if row else 'Insufficient evidence','source':source,'steps':['Record the reported symptoms in the simulated incident log.','Review the displayed fictional alarm and reading records.','Request an authorized engineer review in the training workflow.','Record the review request and prepare shift handover. No equipment action is performed.']}
class Handler(SimpleHTTPRequestHandler):
 def do_GET(self):
  if self.path=='/api/grid': self.send_json(200,GRID)
  elif self.path in ('/','/index.html'): self.path='/index.html'; super().do_GET()
  else: self.send_error(404)
 def send_json(self,status,obj):
  b=json.dumps(obj).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def do_POST(self):
  if self.path!='/api/analyze': return self.send_error(404)
  try:
   n=int(self.headers.get('Content-Length','0')); assert 0<n<=10000; report=json.loads(self.rfile.read(n))['report']; assert isinstance(report,str) and 0<len(report.strip())<=2000
   self.send_json(200,analyze(report))
  except Exception as e:
   print("ERROR TYPE:", type(e).__name__)
   print("ERROR MESSAGE:", str(e))

   if isinstance(e, urllib.error.HTTPError):
    print("API ERROR DETAILS:", e.read().decode())

   self.send_json(400, {
       'error': 'Analysis failed. Check the terminal for details.'
   })
if __name__=='__main__':
 print('GridPulse: http://localhost:8000'); ThreadingHTTPServer(('127.0.0.1',8000),Handler).serve_forever()
