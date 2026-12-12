import base64
import hashlib
import json
import unittest
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from gc_ui_verify import audit, MODULE, TARGETS, pin_from

A, B, C, D = (x*40 for x in 'abcd')


def fixture(target='launcher', **flags):
    repo,prefix,prov,lic,token=TARGETS[target]
    counter=0
    data=(json.dumps({'repository':'GoreeCloud/gc-ui','commit':D if flags.get('stale') else A}) if prov.endswith('.json') else f'Source: https://github.com/GoreeCloud/gc-ui\nPinned upstream commit: `{D if flags.get("stale") else A}`\n').encode()
    if flags.get('ambiguous'):
        data=(f'{{"repository":"GoreeCloud/gc-ui","commit":"{A}","commit":"{D}"}}' if prov.endswith('.json') else f'Source: https://github.com/GoreeCloud/gc-ui\nPinned upstream commit: `{A}`\nPinned upstream commit: `{D}`\n').encode()
    digest=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    def item(path,sha=C,mode='100644',typ='blob'):
        return dict(path=path,sha=sha,mode=mode,type=typ)
    def fetch(path):
        nonlocal counter
        if path.endswith('/branches/main'):
            counter+=1
            return dict(name='main',protected=not flags.get('unprotected'),commit={'sha':D if counter>1 and flags.get('moving') else A})
        if '/git/blobs/' in path:
            return dict(encoding='base64',size=len(data),content=base64.b64encode(b'X'*len(data) if flags.get('tampered') else data).decode())
        is_source='/gc-ui/' in path
        if is_source:
            items=[item(MODULE+'a.kt'),item(MODULE+'b.kt'),item('LICENSE'),item('tokens/gc.tokens.json')]
            if flags.get('new_upstream'): items.append(item(MODULE+'new.kt'))
            if flags.get('upstream_symlink'): items[0]['mode']='120000'
            if flags.get('empty'): items=items[2:]
        else:
            items=[item(prefix+'a.kt'),item(prefix+'b.kt'),item(lic),item(prov,digest)]
            if token: items.append(item(token))
            if flags.get('missing'): items.pop(0)
            if flags.get('different'): items[0]['sha']=D
            if flags.get('mode'): items[0]['mode']='100755'
            if flags.get('symlink'): items[0]['mode']='120000'
            if flags.get('extra'): items.append(item(prefix+'unknown.kt'))
            if flags.get('submodule'): items.append(item(prefix+'unknown',D,'160000','commit'))
            if flags.get('license'): next(i for i in items if i['path']==lic)['sha']=D
            if flags.get('token'): items.pop()
            if flags.get('missing_pin'): items=[i for i in items if i['path']!=prov]
            if flags.get('duplicate'): items.append(items[0])
        return dict(truncated=bool(flags.get('truncated')),tree=items)
    return fetch

class Tests(unittest.TestCase):
    def run_gate(self,target='launcher',**flags): return audit(target,B,fixture(target,**flags))
    def test_valid_launcher(self): self.assertTrue(self.run_gate()['source_gate_passed'])
    def test_valid_apk(self): self.assertTrue(self.run_gate('apk-installer')['source_gate_passed'])
    def test_valid_dialer(self): self.assertTrue(self.run_gate('dialer')['source_gate_passed'])
    def test_failures(self):
        for flag in ('stale','moving','missing','different','mode','symlink','extra','submodule','license','token','missing_pin','new_upstream'):
            with self.subTest(flag=flag): self.assertFalse(self.run_gate(**{flag:True})['source_gate_passed'])
    def test_invalid_inputs(self):
        for flag in ('unprotected','ambiguous','tampered','truncated','duplicate','upstream_symlink','empty'):
            with self.subTest(flag=flag),self.assertRaises(ValueError): self.run_gate(**{flag:True})
    def test_ambiguous_markdown(self):
        with self.assertRaises(ValueError): self.run_gate('dialer',ambiguous=True)
    def test_bad_ref(self):
        with self.assertRaises(ValueError): audit('launcher','main',fixture())
    def test_wrong_repo(self):
        with self.assertRaises(ValueError): pin_from(json.dumps({'repository':'other/gc-ui','commit':A}),'x.json')
    def test_malformed_extra_pin(self):
        with self.assertRaises(ValueError): pin_from(f'Source: https://github.com/GoreeCloud/gc-ui\nPinned upstream commit: `{A}`\nPinned upstream commit: invalid','UPSTREAM.md')

if __name__=='__main__': unittest.main()
