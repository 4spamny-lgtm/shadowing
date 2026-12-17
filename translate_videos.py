"""Generate cached translations for existing shadowing videos via Google Cloud Translation Basic v2.
Requires GOOGLE_TRANSLATE_API_KEY; never put the key in HTML or the repository.
"""
import argparse
import html
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from translation_budget import reserve

ROOT = Path(__file__).resolve().parent
LANGS = ['ko', 'en', 'ja', 'zh-CN', 'es', 'fr', 'de']

def translate(batch, target, source, key):
    body = urllib.parse.urlencode([('q', s) for s in batch] + [('target',target), ('source',source), ('format','text'), ('key',key)]).encode('utf-8')
    req=urllib.request.Request('https://translation.googleapis.com/language/translate/v2',data=body,headers={'Content-Type':'application/x-www-form-urlencoded; charset=utf-8'})
    for attempt in range(1):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                obj=json.load(response)
            texts=obj['data']['translations']
            if len(texts)!=len(batch): raise RuntimeError('Translation response count mismatch')
            return [html.unescape(x['translatedText']) for x in texts]
        except (urllib.error.URLError, RuntimeError, KeyError, ValueError) as exc:
            if attempt==0: raise RuntimeError(f'Google translation failed: {exc}') from exc
            time.sleep(2**attempt)

def run(target, video_id, max_chars=150000, dry_run=False):
    key=os.environ.get('GOOGLE_TRANSLATE_API_KEY','').strip()
    if not key and not dry_run: raise RuntimeError('GOOGLE_TRANSLATE_API_KEY is missing. Configure it as a GitHub Actions secret.')
    folder=ROOT/'videos'
    paths=sorted(p for p in folder.rglob('*.json') if p.name != 'index.json' and (not video_id or p.stem == video_id))
    count=0
    used=0
    max_chars=min(max_chars,150000)
    if max_chars < 0: raise ValueError("max_chars must be non-negative")
    for path in paths:
        if path.name=='index.json' or not path.is_file(): continue
        doc=json.loads(path.read_text(encoding='utf-8-sig'))
        if not isinstance(doc.get('sentences'),list) or not doc['sentences'] or not doc.get('id'): continue
        raw_source=(doc.get('subtitle') or {}).get('lang','en').lower()
        source=raw_source.split('-')[0]
        if source == 'zh': source = 'zh-TW' if any(x in raw_source for x in ('-tw','-hant','-hk')) else 'zh-CN'
        if source==target: continue
        texts=[s.get('text','').strip() for s in doc['sentences']]
        if not all(texts): continue
        translations=doc.setdefault('translations',{})
        if isinstance(translations.get(target),list) and len(translations[target])==len(texts):
            print(f'Skip {doc["id"]}: {target} already exists');continue
        # Reuse exact duplicate sentences; estimate before making any request.
        unique=list(dict.fromkeys(texts))
        needed=sum(len(t) for t in unique)
        print(f'{doc["id"]}: {needed} new translation characters; {max_chars-used} remaining this run')
        if needed > max_chars-used:
            print('Skipped: per-run translation budget exceeded'); continue
        if not reserve(ROOT, needed + (used if dry_run else 0), dry_run=dry_run):
            print("Skipped: monthly translation budget exceeded; English subtitles retained"); continue
        used+=needed
        if dry_run: continue
        result=[]
        for start in range(0,len(unique),60):
            batch=unique[start:start+60]
            result+=translate(batch,target,source,key)
            print(f'{doc["id"]}: {min(start+60,len(unique))}/{len(unique)} translated',flush=True)
        mapping=dict(zip(unique,result))
        translations[target]=[mapping[t] for t in texts]
        temp=path.with_suffix('.json.tmp')
        temp.write_text(json.dumps(doc,ensure_ascii=False,indent=1),encoding='utf-8')
        temp.replace(path)
        count+=1
    print(f'Updated {count} videos')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--target', choices=LANGS, default='ko')
    parser.add_argument('--video-id', default='',help='Optional 11-character YouTube video ID (empty = all videos)')
    parser.add_argument('--max-chars', type=int, default=int(os.environ.get('SHADOW_TRANSLATE_MAX_CHARS','150000')))
    parser.add_argument('--dry-run', action='store_true', help='Estimate usage without API requests')
    args=parser.parse_args()
    try: run(args.target,args.video_id,args.max_chars,args.dry_run)
    except Exception as exc:
        print(f'ERROR: {exc}',file=sys.stderr);sys.exit(1)
