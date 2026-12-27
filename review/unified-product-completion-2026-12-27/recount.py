from pathlib import Path
import json, re, xml.etree.ElementTree as ET
from collections import defaultdict
root=Path(__file__).resolve().parent
seen=defaultdict(list); extra=0
for name in ('regression','additional','mi-final'):
    meta=json.loads((root/(name+'.meta')).read_bytes()); assert meta['exit']==0
    log=(root/(name+'.log')).read_text(encoding='utf8')
    suite=ET.parse(root/(name+'.xml')).find('testsuite'); cases=list(suite.iter('testcase'))
    assert all(int(suite.get(k))==0 for k in ('skipped','errors','failures'))
    assert int(re.search(r'(\d+) passed',log)[1])==len(cases)
    subs=sum(map(int,re.findall(r'(\d+) subtests passed',log)))
    assert int(suite.get('tests'))==len(cases)+subs
    extra+=subs
    for t in cases:
        assert not any(t.find(k) is not None for k in ('skipped','error','failure'))
        seen[t.get('classname'),t.get('name')].append(name)
    print(name,len(cases),subs)
for key,runs in sorted(seen.items()):
    if len(runs)>1:print('repeat', *key, ','.join(runs))
print('unique',len(seen),'subtests',extra)
assert (len(seen),extra)==(881,3)
