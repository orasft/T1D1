"""Regression checks for public docs: relative links, attachments and privacy."""
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
FULL_CHECKOUT = (ROOT / 'AGENTS.md').is_file()
LINK = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
HEADING = re.compile(r'^#{1,6}\s+(.+?)\s*#*\s*$')
ANCHOR = re.compile(r'<a\s+name="([^"]+)"')
PRIVATE_KEY = re.compile(r'-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----')
CREDENTIAL = re.compile(
    r'(?im)^\s*(?:api[_-]?key|secret|token|password|passwd)\s*[:=]\s*\S+')
TEXT_SUFFIXES = {'.md', '.py', '.sh', '.yml', '.yaml', '.txt', '.json', '.sha256',
                 '.mk', '.xml', '.c', '.svg', ''}
HEX64 = re.compile(r'^[0-9a-f]{64}$')


def slug(heading):
    text = re.sub(r'<[^>]+>', '', heading).strip().lower()
    text = re.sub(r'[^\w\- ]+', '', text)
    return text.replace(' ', '-')


def anchors_of(path):
    text = path.read_text(encoding='utf-8')
    found = set(ANCHOR.findall(text))
    for line in text.splitlines():
        match = HEADING.match(line)
        if match:
            found.add(slug(match.group(1)))
    return found


def public_files(root):
    if (root / '.git').exists():
        data = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root)
        names = data.decode('utf-8').split('\0')
    else:
        from tools.release import FILES, WALLPAPERS
        names = [*FILES, *WALLPAPERS]
    paths = {root / name for name in names if name}
    for path in paths:
        if path.resolve() != path or not path.is_relative_to(root) or not path.is_file():
            raise ValueError('Ожидался обычный файл в публичном наборе.')
    return paths


class DocsTests(unittest.TestCase):
    def test_public_files_exclude_local_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            (root / '.git').touch()
            (root / 'local.md').touch()
            (root / 'README.md').touch()
            with patch.object(subprocess, 'check_output', return_value=b'README.md\0') as ls:
                self.assertEqual(public_files(root), {root / 'README.md'})
                ls.assert_called_once_with(['git', 'ls-files', '-z'], cwd=root)
                (root / 'README.md').unlink()
                (root / 'README.md').symlink_to(root / 'local.md')
                with self.assertRaises(ValueError):
                    public_files(root)

    def test_relative_links(self):
        files = public_files(ROOT)
        self.check_links(files)
        if FULL_CHECKOUT:
            from tools.release import FILES, WALLPAPERS
            patch_files = {ROOT / name for name in [*FILES, *WALLPAPERS]}
            self.assertTrue(patch_files <= files)
            self.check_links(patch_files)

    def check_links(self, files):
        checked = 0
        for md in sorted(path for path in files if path.suffix == '.md'):
            for target in LINK.findall(md.read_text(encoding='utf-8')):
                if re.match(r'^[a-z][a-z0-9+.-]*:', target):
                    continue
                rel, _, anchor = target.partition('#')
                if rel:
                    path = (md.parent / rel).resolve()
                    self.assertIn(path, files, f'{md.name}: missing public link target {rel}')
                else:
                    path = md
                if anchor and path.suffix == '.md':
                    self.assertIn(anchor, anchors_of(path),
                                  f'{md}: unknown anchor #{anchor} in {rel or md.name}')
                checked += 1
        self.assertGreater(checked, 3)

    def test_attachments(self):
        lines = (ROOT / 'docs/wallpapers.sha256').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(lines), 10)
        album = ROOT / 'Pictures/T1D1-Cosmos'
        listed = {}
        for line in lines:
            digest, name = line.split()
            self.assertRegex(digest, HEX64)
            listed[name] = digest
        self.assertEqual(sorted(p.name for p in album.iterdir()),
                         sorted(Path(name).name for name in listed))
        for name, digest in listed.items():
            data = (ROOT / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)
            self.assertEqual(data[8:16], b'WEBPVP8 ', name)
        sums = ['docs/working.sha256'] + (['manifest.sha256'] if FULL_CHECKOUT else [])
        for name in sums:
            for line in (ROOT / name).read_text(encoding='utf-8').splitlines():
                digest, path = line.split()
                self.assertRegex(digest, HEX64)
                self.assertNotIn('..', Path(path).parts)

    def test_privacy(self):
        scanned = 0
        for path in sorted(public_files(ROOT)):
            if path.suffix not in TEXT_SUFFIXES:
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
            self.assertIsNone(PRIVATE_KEY.search(text), f'private key marker in {path}')
            self.assertIsNone(CREDENTIAL.search(text), f'credential assignment in {path}')
            scanned += 1
        self.assertGreater(scanned, 10)


if __name__ == '__main__':
    unittest.main()
