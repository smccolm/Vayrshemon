"""Download only the four data filesets needed for local inference. No audio is sent."""
from pathlib import Path
import hashlib,requests,json
cache=Path(__file__).resolve().parents[3]/'.local'/'palila-score'
for name in ('dettato','dettato-evidence','dettato-grouper','dettato-drums'):
    d=cache/'weights'/name
    d.mkdir(parents=True,exist_ok=True)
    for file in ('config.json','model.safetensors'):
        path=d/file
        if not path.exists():
            r=requests.get(f'https://huggingface.co/kobimusic/{name}/resolve/main/{file}',timeout=75)
            print(name,file,r.status_code,len(r.content),flush=True)
            if r.status_code!=200:
                print(r.text[:150]);continue
            if file.endswith('.json'):r.json()
            else:
                length=int.from_bytes(r.content[:8],'little')
                hdr=json.loads(r.content[8:8+length])
                assert max(v['data_offsets'][1] for k,v in hdr.items() if k!='__metadata__')+8+length==len(r.content)
            path.write_bytes(r.content)
        print(name,file,hashlib.sha256(path.read_bytes()).hexdigest(),flush=True)
