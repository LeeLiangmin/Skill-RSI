import json
import re
import sys
from pathlib import Path

text = Path('pyproject.toml').read_text()
policy = json.loads(Path('security/license_policy.json').read_text())
specs = []
in_prod = False
for line in text.splitlines():
    if line.strip().startswith('dependencies = ['):
        in_prod = True
        continue
    if in_prod:
        if ']' in line:
            break
        spec = line.strip().strip(',').replace(chr(39), '')
        if spec:
            specs.append(spec)
pkgs = policy.get('packages', {})
blocked = set(policy.get('blocked', []))
bad = []
for spec in specs:
    name = re.split(r'[<>=!~ ]', spec, 1)[0].lower()
    lic = pkgs.get(name)
    if lic in blocked:
        bad.append((name, lic))
if bad:
    for name, lic in bad:
        print('BLOCK', name, lic)
    sys.exit(1)
print('OK')