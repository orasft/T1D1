"""Rebuild the tested T1D1 first-stage ramdisk offline. Never flash a device."""
from pathlib import Path
import hashlib
import re
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "stock"))
import t1d1img

FSTAB = "first_stage_ramdisk/fstab.ums9230_1h10"
SOURCE = ROOT / "stock/vendor_boot.img"
DEST = ROOT / "vendor2/vendor_boot.img"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def make_fstab(original):
    out = []
    for line in original.splitlines(keepends=True):
        if line.startswith(("system_ext ", "product ")):
            continue
        if line.startswith("system "):
            line = re.sub(r",avb(?:_keys)?=[^, ]+", "", line)
        out.append(line)
    # FirstStageMount creates the devices early and skips mounting emmc entries.
    for name in ("vbmeta_system", "vbmeta_product"):
        out.append(f"/dev/block/by-name/{name} /{name} emmc defaults wait,slotselect,first_stage_mount\n")
    return "".join(out)


def unpack(image, folder):
    cmd = [sys.executable, ROOT / "stock/unpack_bootimg.py", "--boot_img",
           image, "--out", folder, "--format=mkbootimg"]
    args = shlex.split(subprocess.check_output(cmd, text=True))
    require(Path(args[-1]) == folder / "vendor_ramdisk00", "unexpected ramdisk layout")
    return args, subprocess.check_output(["lz4", "-dc", args[-1]])


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build():
    require(SOURCE.stat().st_size == 104857600, "expected 100 MiB vendor_boot")
    with SOURCE.open("rb") as stream:
        require(stream.read(12) == b"VNDRBOOT\x04\0\0\0", "expected vendor boot v4")
    expected = (ROOT / "vendor2/check.sha256").read_text().split()[0]
    require(digest(SOURCE) == "09e48b5293f8ac43ba9593d1d9e4e6c4d8566dd5c11057631998112d1d194d89",
            "expected T1D1 V1.04 vendor_boot")
    require(not DEST.exists() or digest(DEST) == expected, "different output already exists")
    with tempfile.TemporaryDirectory(dir=DEST.parent) as tmp:
        work = Path(tmp)
        args, original = unpack(SOURCE, work / "factory")
        entries = t1d1img.cpio_read(original)
        (old,) = [e[3] for e in entries if e[2] == FSTAB]
        updated = make_fstab(old.decode()).encode()
        require(updated == (DEST.parent / "fstab").read_bytes(), "fstab differs from tested revision")
        (work / "orig.cpio").write_bytes(original)
        (work / "fstab").write_bytes(updated)
        t1d1img.cpio_patch(work / "orig.cpio", work / "new.cpio", [FSTAB + "=" + str(work / "fstab")])
        subprocess.run(["lz4", "-l", "-12", work / "new.cpio", work / "new.lz4"], check=True)
        subprocess.run(["mkbootimg", *args[:-1], work / "new.lz4", "--vendor_boot", work / "body.img"], check=True)
        candidate = work / "candidate.img"
        t1d1img.refooter(SOURCE, work / "body.img", candidate)
        _, rebuilt = unpack(candidate, work / "check")
        for name in ("dtb", "bootconfig"):
            require((work / "factory" / name).read_bytes() == (work / "check" / name).read_bytes(), name)
        new_entries = t1d1img.cpio_read(rebuilt)
        changed = [a[2] for a, b in zip(entries, new_entries, strict=True) if a != b]
        require(changed == [FSTAB] and rebuilt == (work / "new.cpio").read_bytes(), "unexpected cpio changes")
        require(candidate.stat().st_size == 104857600, "incorrect vendor_boot size")
        require(digest(candidate) == expected, "unexpected final SHA-256")
        if not DEST.exists():
            candidate.rename(DEST)
        print("Verified", expected, DEST.name)


if __name__ == "__main__":
    build()
