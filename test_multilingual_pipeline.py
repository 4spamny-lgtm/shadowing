"""Offline tests: queue routes, caption metadata, isolated paths, translation dispatch."""
import json, os, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch
sys.modules.setdefault('yt_dlp', types.SimpleNamespace(YoutubeDL=object))
import prep, publish_safe, translate_videos

URL = 'https://youtu.be/dkreokWH-04'
VID = 'dkreokWH-04'
class MultilingualTests(unittest.TestCase):
    def test_queue_and_routes(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); q=root/'queue.txt'; q.write_text(f'# queue\n{URL}\nja | {URL}\nzh|{URL}\nes|{URL}\n', encoding='utf-8')
            with patch.object(prep,'QUEUE_FILE',q), patch.object(prep,'OUT_DIR',root/'videos'), patch.object(prep,'load_dotenv'), patch.object(prep,'run_input', side_effect=lambda u,seg,force: seg['lang']!='zh') as f, patch.object(sys,'argv',['prep.py','--queue']):
                seen=[]
                f.side_effect=lambda u,seg,force: (seen.append((u,seg['lang'])) or seg['lang']!='zh')
                self.assertEqual(prep.main(),2)
                self.assertEqual(seen,[(URL,l) for l in ['en','ja','zh','es']])
                self.assertEqual(prep.read_queue(),['zh|'+URL])
                self.assertEqual(publish_safe.qread(q.read_text()),['zh|'+URL])
    def test_isolated_files_and_wrong_language(self):
        with tempfile.TemporaryDirectory() as td, patch.object(prep,'OUT_DIR',Path(td)), patch.dict(os.environ,{'SHADOW_CAPTION_PROVIDER':'supadata'}):
            for lang,text in [('en','Hello.'),('ja','こんにちは。'),('zh','你好。'),('es','Hola.')]:
                seg={'lang':lang,'mode':'rules','client':None,'model':'test','local':None,'local_failed':False}
                with patch.object(prep,'get_supadata_video',return_value=({'title':'Test'},[[text,0,1]],lang)):
                    self.assertTrue(prep.process_video(URL,seg,False))
                folder=Path(td) if lang=='en' else Path(td)/lang
                p=folder/(VID+'.json'); self.assertEqual(json.loads(p.read_text())['subtitle']['lang'],lang)
                publish_safe.rebuild_index(folder); self.assertEqual(json.loads((folder/'index.json').read_text())['videos'][0]['id'],VID)
                rel='videos/'+('' if lang=='en' else lang+'/')+VID+'.json'; self.assertTrue(publish_safe.VIDEO_PATH.fullmatch(rel))
            with patch.object(prep,'get_supadata_video',return_value=({'title':'Wrong'},[['Hello.',0,1]],'en')):
                with self.assertRaises(RuntimeError): prep.process_video(URL,{'lang':'ja','mode':'rules'},True)
            self.assertEqual(json.loads((Path(td)/'ja'/f'{VID}.json').read_text())['subtitle']['lang'],'ja')
    def test_native_track_selection(self):
        self.assertEqual(prep.pick_subtitle({'automatic_captions':{'ja-orig':[]}},'ja'),('ja-orig','auto'))
        self.assertEqual(prep.pick_subtitle({'automatic_captions':{'ja':[{'url':'https://example.org/?tlang=ja'}]}},'ja'),(None,None))
    def test_recursive_translation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for lang,text in [('en','Hello'),('ja','こんにちは'),('zh','你好'),('es','Hola')]:
                folder=root/'videos' if lang=='en' else root/'videos'/lang; folder.mkdir(parents=True,exist_ok=True)
                (folder/(VID+'.json')).write_text(json.dumps({'id':VID,'subtitle':{'lang':lang},'sentences':[{'text':text}]}),encoding='utf-8')
            with patch.object(translate_videos,'ROOT',root), patch.dict(os.environ,{'GOOGLE_TRANSLATE_API_KEY':'mock'}),patch.object(translate_videos,'reserve',return_value=True),patch.object(translate_videos,'translate',return_value=['안녕하세요']) as f:
                translate_videos.run('ko',VID)
                self.assertEqual({c.args[2] for c in f.call_args_list},{'en','ja','zh-CN','es'})
                for p in (root/'videos').rglob('*.json'): self.assertEqual(json.loads(p.read_text())['translations']['ko'],['안녕하세요'])
if __name__=='__main__': unittest.main()
