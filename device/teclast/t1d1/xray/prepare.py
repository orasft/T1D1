"""Prepare the pinned ARM64 dependency for an isolated LineageOS source tree."""
import argparse
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
RELEASE_SHA256 = "df683072476742bb16b1849dac2134f37ac4ace97fa4d53d18c60577f086bc0d"
AAR_SHA256 = "7a598b78d872576d9ce41cf0e5ec8ed5a7f10084328bef83cd55abe5d8ffc0da"


def prepare(archive, directory):
    data = archive.read_bytes()
    if hashlib.sha256(data).hexdigest() != RELEASE_SHA256:
        raise ValueError("Не совпала сумма выпуска libXray")
    with ZipFile(io.BytesIO(data)) as package:
        aar = package.read("libxray-android/libXray.aar")
    if hashlib.sha256(aar).hexdigest() != AAR_SHA256:
        raise ValueError("Не совпала сумма AAR")
    output = io.BytesIO()
    with ZipFile(io.BytesIO(aar)) as source, ZipFile(output, "w") as target:
        for name in ("AndroidManifest.xml", "classes.jar", "jni/arm64-v8a/libgojni.so",
                     "proguard.txt", "R.txt"):
            target.writestr(source.getinfo(name), source.read(name))
    directory.mkdir(mode=0o700, exist_ok=True)
    with (directory / "libXray.aar").open("xb") as dest:
        dest.write(output.getvalue())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    prepare(parser.parse_args().archive, ROOT / "private")
