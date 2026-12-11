import json
import sys
from pathlib import Path

db = json.loads(Path('security/cve_db.json').read_text())
bad = []
for line in Path('requirements.txt').read_text().splitlines():
    line = line.strip()
    if not line or line.startswith('#'):
        continue
    if '==' not in line:
        continue
    name, version = line.split('==', 1)
    name = name.strip().lower()
    version = version.split(';', 1)[0].strip()
    info = db.get(name, {})
    if version in info.get('bad_versions', []):
        bad.append((name, version, info.get('cve')))
if bad:
    for name, version, cve in bad:
        print('BLOCK', name, version, cve)
    sys.exit(1)
print('OK')