"""Local workflow policy check. Requires PyYAML and actionlint on PATH."""
from pathlib import Path
import re
import subprocess
import yaml

directory = Path('.github/workflows')
release = directory / 'release.yml'
syntax = directory / 'syntax.yml'
assert set(directory.glob('*.y*ml')) == {release, syntax}
subprocess.run(['actionlint', release, syntax], check=True)

checks = yaml.load(syntax.read_text(), Loader=yaml.BaseLoader)
assert checks['on'] == {'push': {'branches': ['**']}}
assert checks['permissions'] == {'contents': 'read'}
assert set(checks['jobs']) == {'syntax'}
syntax_job = checks['jobs']['syntax']
assert syntax_job['if'] == '!github.event.deleted'
assert 'permissions' not in syntax_job
checkout, check = syntax_job['steps']
assert checkout['uses'].startswith('actions/checkout@')
assert checkout['with'] == {'persist-credentials': 'false'}
assert check['shell'] == 'bash'
assert check['run'].splitlines() == [
    "git ls-files -z -- '*.py' | xargs -0 -r python3 -m py_compile --",
    "git ls-files -z -- '*.sh' | xargs -0 -r -n 1 bash -n --",
    "git ls-files -z -- '*.c' | xargs -0 -r -n 1 cc -fsyntax-only",
]

data = yaml.load(release.read_text(), Loader=yaml.BaseLoader)
assert set(data['jobs']) == {'build', 'publish'}
assert data['on'] == {'push': {'tags': ['**']}}
assert data['permissions'] == {'contents': 'read'}
build = data['jobs']['build']
publish = data['jobs']['publish']
assert build['if'] == "github.event.created && !github.event.deleted && github.ref_type == 'tag'"
assert publish['needs'] == 'build'
assert publish['permissions'] == {'contents': 'write'}
for job in (syntax_job, build, publish):
    for step in job['steps']:
        if 'uses' in step:
            assert re.fullmatch(r'actions/[a-z-]+@[0-9a-f]{40}', step['uses'])
        if 'run' in step:
            subprocess.run(['bash', '-n'], input=step['run'], text=True, check=True)
print('Policy OK: branch syntax checks and new-tag releases only.')
