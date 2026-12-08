import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import translate_videos as m
with tempfile.TemporaryDirectory() as td:
    folder=Path(td)/'videos';folder.mkdir()
    p=folder/'BXbq2Zp6Cjs.json'
    p.write_text(json.dumps({'id':p.stem,'sentences':[{'text':'Hello.'},{'text':'Hello.'},{'text':'Bye.'}]}))
    with patch.object(m,'ROOT',Path(td)), patch.dict('os.environ',{'GOOGLE_TRANSLATE_API_KEY':'fake'}), patch.object(m,'reserve',return_value=True), patch.object(m,'translate',return_value=['안녕','잘 가']) as call:
        m.run('ko',p.stem,9);call.assert_not_called()
        m.run('ko',p.stem,10,True);call.assert_not_called()
        m.run('ko',p.stem,10);call.assert_called_once_with(['Hello.','Bye.'],'ko','en','fake')
        assert json.loads(p.read_text())['translations']['ko']==['안녕','안녕','잘 가']
        m.run('ko',p.stem,10);assert call.call_count==1
print('OK: budget, dry run, exact duplicate reuse, existing translation skip')

import subprocess
from translation_budget import reserve
with tempfile.TemporaryDirectory() as td:
    root=Path(td); remote=root/'remote.git'; a=root/'a'; b=root/'b'
    def git(*args): subprocess.run(['git',*map(str,args)],check=True,capture_output=True)
    git('init','--bare',remote)
    for repo in (a,b):
        git('init',repo); git('-C',repo,'remote','add','origin',remote)
    assert reserve(a,150000)
    assert reserve(b,150000)
    assert reserve(a,150000,True)
    assert reserve(b,150000)
    assert not reserve(a,1)
    assert not reserve(b,1,True)
print('OK: shared remote ledger, dry run does not reserve, monthly limit')
