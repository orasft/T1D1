"""Local workflow policy check. Requires PyYAML and actionlint on PATH."""
from pathlib import Path
import re
import subprocess
import yaml

workflow = Path('.github/workflows/release.yml')
active = list(workflow.parent.glob('*.y*ml'))
if active:
    assert active == [workflow]
else:
    workflow = Path('ci/release.yml')
    print('Template only. GitHub Actions inactive.')
subprocess.run(['actionlint', workflow], check=True)
data = yaml.load(workflow.read_text(), Loader=yaml.BaseLoader)
assert data['on'] == {'push': {'tags': ['**']}}
assert data['permissions'] == {'contents': 'read'}
build = data['jobs']['build']
publish = data['jobs']['publish']
assert build['if'] == "github.event.created && !github.event.deleted && github.ref_type == 'tag'"
assert publish['needs'] == 'build'
assert publish['permissions'] == {'contents': 'write'}
for job in (build, publish):
    for step in job['steps']:
        if 'uses' in step:
            assert re.fullmatch(r'actions/[a-z-]+@[0-9a-f]{40}', step['uses'])
        if 'run' in step:
            subprocess.run(['bash', '-n'], input=step['run'], text=True, check=True)
print('Policy OK: new tags only. No branches, pull requests, manual or scheduled triggers.')
