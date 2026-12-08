"""Shared conservative reservation ledger on a dedicated Git branch.
All callers must use the same origin and branch. Reserve before any API call.
"""
import json
import subprocess
import uuid
from datetime import datetime, timezone

REF = 'refs/heads/translation-budget'
LIMIT = 450000
WARNING = 350000

def git(root, *args, data=None, check=True):
    p = subprocess.run(['git', '-C', str(root), *args], input=data, text=True, capture_output=True, encoding='utf-8')
    if check and p.returncode:
        raise RuntimeError('Shared translation budget unavailable: ' + p.stderr.strip())
    return p

def reserve(root, needed, dry_run=False):
    if needed < 0: raise ValueError('Negative reservation')
    for _ in range(8):
        month = datetime.now(timezone.utc).strftime('%Y-%m')
        remote = git(root, 'ls-remote', 'origin', REF).stdout.strip()
        old = remote.split()[0] if remote else ''
        ledger = {}
        if old:
            git(root, 'fetch', '--no-tags', 'origin', REF)
            ledger = json.loads(git(root, 'show', old + ':usage.json').stdout)
            if not isinstance(ledger, dict) or any(type(v) is not int or v < 0 for v in ledger.values()):
                raise RuntimeError('Invalid shared budget ledger')
        used = ledger.get(month, 0)
        print(f'Monthly budget (UTC {month}): {used:,}/{LIMIT:,}; requested {needed:,}')
        if used + needed > LIMIT: return False
        if used + needed >= WARNING: print('WARNING: monthly translation usage approaching limit')
        if dry_run or not needed: return True
        ledger[month] = used + needed
        blob = git(root, 'hash-object', '-w', '--stdin', data=json.dumps(ledger, sort_keys=True)+'\n').stdout.strip()
        tree = git(root, 'mktree', data=f'100644 blob {blob}\tusage.json\n').stdout.strip()
        args = ['-c','user.name=shadow-budget','-c','user.email=41898282+github-actions[bot]@users.noreply.github.com','commit-tree',tree]
        if old: args += ['-p',old]
        commit = git(root,*args,data='Reserve translation characters '+uuid.uuid4().hex+'\n').stdout.strip()
        result = git(root,'push',f'--force-with-lease={REF}:{old}','origin',f'{commit}:{REF}',check=False)
        if result.returncode == 0: return True
        # Retry only if another writer advanced the ledger; otherwise fail closed.
        latest = git(root,'ls-remote','origin',REF).stdout.strip()
        if latest == remote: raise RuntimeError('Cannot save shared translation budget: '+result.stderr.strip())
    raise RuntimeError('Shared translation budget busy; no translation attempted')
