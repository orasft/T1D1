from pathlib import Path
import sys
import re
import zipfile


def assemble(apk, resources, output, dex):
    with zipfile.ZipFile(apk) as src, zipfile.ZipFile(output, 'x') as out:
        for i in src.infolist():
            if i.filename in ('AndroidManifest.xml', 'classes.dex', 'resources.arsc') or i.filename.startswith('res/'):
                continue
            if re.fullmatch(r'META-INF/(?:[^/]+\.(?:RSA|DSA|EC|SF)|MANIFEST.MF)',i.filename,flags=re.IGNORECASE):
                continue
            out.writestr(i.filename, src.read(i),compress_type=i.compress_type)
        out.write(dex, 'classes.dex')
        for path in sorted([resources/'AndroidManifest.xml',resources/'resources.arsc',*(resources/'res').rglob('*')]):
            if not path.is_file():
                continue
            mode = zipfile.ZIP_STORED if path.suffix in ('.arsc','.png') else zipfile.ZIP_DEFLATED
            out.write(path,path.relative_to(resources),compress_type=mode)


if __name__ == '__main__':
    assemble(*map(Path,sys.argv[1:]))
