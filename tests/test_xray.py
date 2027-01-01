"""Offline checks for the experimental Xray provider, without profiles or Android."""
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
from zipfile import ZipFile

from device.teclast.t1d1.xray import prepare

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "device/teclast/t1d1/xray"
ANDROID = "{http://schemas.android.com/apk/res/android}"


class XrayTests(unittest.TestCase):
    def test_integration(self):
        manifest = ET.parse(MODULE / "AndroidManifest.xml")
        app = manifest.find("application")
        self.assertEqual(app.get(ANDROID + "allowBackup"), "false")
        services = {node.get(ANDROID + "name"): node for node in app.findall("service")}
        for name, binding in ((".Tunnel", "VPN_SERVICE"), (".SwitchTile", "QUICK_SETTINGS_TILE")):
            self.assertEqual(services[name].get(ANDROID + "permission"),
                             "android.permission.BIND_" + binding)
        self.assertEqual(services[".Tunnel"].find("meta-data").get(ANDROID + "value"), "true")
        package = manifest.getroot().get("package")
        fw = (MODULE / "frameworks.patch").read_text()
        self.assertIn(f'custom({package}/.SwitchTile)', fw)
        self.assertIn(f'"{package}"', (MODULE / "settings.patch").read_text())
        self.assertIn("setAlwaysOnPackageInternal(selected, true, Collections.emptyList())", fw)
        self.assertIn("PackageManager.MATCH_SYSTEM_ONLY", fw)
        self.assertIn("setVpnForcedLocked(true)", fw)
        self.assertIn("PRODUCT_PACKAGES += T1D1Xray", (MODULE.parent / "device.mk").read_text())
        service = (MODULE / "Tunnel.java").read_text()
        for token in ('addRoute("0.0.0.0", 0)', 'addRoute("::", 0)',
                      "isAlwaysOn() && isLockdownEnabled()", "registerDialerController"):
            self.assertIn(token, service)
        for token in ("allowBypass(", "addDisallowedApplication(", "addAllowedApplication("):
            self.assertNotIn(token, service)

    def test_pinned_input_and_arm64_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "test.zip"
            out = Path(tmp) / "private"
            aar = io.BytesIO()
            arm = "jni/arm64-v8a/libgojni.so"
            with ZipFile(aar, "w") as z:
                for name in (arm, "jni/x86/libgojni.so", "classes.jar", "AndroidManifest.xml",
                             "proguard.txt", "R.txt", "../unexpected"):
                    z.writestr(name, b"example")
            with ZipFile(archive, "w") as z:
                z.writestr("libxray-android/libXray.aar", aar.getvalue())
            with self.assertRaises(ValueError):
                prepare.prepare(archive, out)
            with patch.object(prepare, "RELEASE_SHA256", hashlib.sha256(archive.read_bytes()).hexdigest()):
                with self.assertRaises(ValueError):
                    prepare.prepare(archive, out)
                self.assertFalse(out.exists())
                with patch.object(prepare, "AAR_SHA256", hashlib.sha256(aar.getvalue()).hexdigest()):
                    prepare.prepare(archive, out)
                    with self.assertRaises(FileExistsError):
                        prepare.prepare(archive, out)
            with ZipFile(out / "libXray.aar") as z:
                self.assertEqual([n for n in z.namelist() if n.startswith("jni/")], [arm])
                self.assertNotIn("../unexpected", z.namelist())

    def test_profile(self):
        if not (shutil.which("javac") and shutil.which("java")):
            self.skipTest("JDK 17 required for native profile checks")
        version = subprocess.check_output(["javac", "-version"], stderr=subprocess.STDOUT, text=True)
        if int(version.split()[-1].split(".")[0]) < 17:
            self.skipTest("JDK 17 required for native profile checks")
        with tempfile.TemporaryDirectory() as tmp:
            probe = Path(tmp) / "Probe.java"
            probe.write_text("""package org.teclast.t1d1.xray;
public class Probe {
    public static void main(String[] args) {
        System.out.println(Profile.config(args[0], 42));
        for (int i = 1; i < args.length; i++) {
            try { Profile.config(args[i], 42); }
            catch (IllegalArgumentException expected) { continue; }
            throw new AssertionError(i);
        }
    }
}""")
            subprocess.run(["javac", "-d", tmp, MODULE / "Profile.java", probe], check=True)
            valid = ("vless://12345678-1234-1234-1234-123456789012@192.0.2.1:443?"
                     "security=reality&sni=example.com&pbk=" + "B" * 42 + "A&sid=1200&flow=xtls-rprx-vision")
            invalid = [valid + tail for tail in ("&security=none", "&type=xhttp", "&fp=%22",
                                                  "&allowInsecure=1", "&routing=direct")]
            invalid.extend(valid.replace(old, new) for old, new in (
                ("reality", "none"), ("192.0.2.1", "example.com"), ("443", "0"),
                ("1200", "abc"), ("pbk=", "pbk=0"), ("vless", "file")))
            config = json.loads(subprocess.check_output(
                ["java", "-cp", tmp, "org.teclast.t1d1.xray.Probe", valid, *invalid]))
            self.assertEqual(config["env"]["xray.tun.fd"], "42")
            self.assertEqual([i["protocol"] for i in config["inbounds"]], ["tun"])
            self.assertEqual([o["protocol"] for o in config["outbounds"]], ["vless"])
            self.assertEqual(config["outbounds"][0]["streamSettings"]["security"], "reality")
            self.assertEqual(config["outbounds"][0]["settings"]["flow"], "xtls-rprx-vision")
