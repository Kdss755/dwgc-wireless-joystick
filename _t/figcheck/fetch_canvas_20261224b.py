import subprocess, json, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
TOKEN='uZ2eOUk4bFeFNQLvbuC0QB8cXlW'
out=Path(r'D:\DWGC\_t\figcheck\canvas_fetch_check_tables.json')
p=subprocess.run(['lark-cli','docs','+ooxml-fetch','--doc',TOKEN], capture_output=True, text=True, encoding='utf-8', errors='strict', timeout=120)
print('returncode', p.returncode)
if p.stderr: print('stderr', p.stderr[:500])
try:
    data=json.loads(p.stdout)
except Exception as e:
    print('json err', e); print(p.stdout[:1000]); raise
out.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
print('ok', data.get('ok'), 'content', data.get('data',{}).get('document',{}).get('content'))
print('result', data.get('data',{}).get('command_result',{}))