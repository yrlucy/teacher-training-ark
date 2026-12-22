import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
data={key:json.loads((root/'data'/f'{key}.json').read_text()) for key in ['topics','sources','courses','status']}
(root/'data'/'bundle.js').write_text('window.ARK_DATA = '+json.dumps(data,ensure_ascii=False).replace('</','<\\/')+';\n',encoding='utf-8')
