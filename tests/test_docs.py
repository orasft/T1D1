"""Regression checks for public docs: relative links, attachments and privacy."""
import hashlib
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
FULL_CHECKOUT = (ROOT / 'AGENTS.md').is_file()
SKIP_PARTS = {'.git', 'dist', '.deps', '__pycache__'}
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


def markdown_files():
    return sorted(path for path in ROOT.rglob('*.md')
                  if not SKIP_PARTS & set(path.parts))


class DocsTests(unittest.TestCase):
    def test_relative_links(self):
        checked = 0
        for md in markdown_files():
            for target in LINK.findall(md.read_text(encoding='utf-8')):
                if re.match(r'^[a-z][a-z0-9+.-]*:', target) or target.startswith('#'):
                    continue
                rel, _, anchor = target.partition('#')
                if rel:
                    path = (md.parent / rel).resolve()
                    if not path.is_file():
                        if FULL_CHECKOUT:
                            self.fail(f'{md}: missing link target {rel}')
                        continue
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
        for path in sorted(ROOT.rglob('*')):
            if (not path.is_file() or SKIP_PARTS & set(path.parts)
                    or path.suffix not in TEXT_SUFFIXES):
                continue
            text = path.read_text(encoding='utf-8', errors='replace')
            self.assertIsNone(PRIVATE_KEY.search(text), f'private key marker in {path}')
            self.assertIsNone(CREDENTIAL.search(text), f'credential assignment in {path}')
            scanned += 1
        self.assertGreater(scanned, 10)


if __name__ == '__main__':
    unittest.main()
