"""Install two Ozzy preview DMGs in one temporary location and check native windows."""

import argparse
import ctypes as ct
import hashlib
import json
import os
import plistlib
import re
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def window_probe():
    graphics = ct.CDLL("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics")
    graphics.CGWindowListCopyWindowInfo.argtypes = (ct.c_uint32, ct.c_uint32)
    graphics.CGWindowListCopyWindowInfo.restype = ct.c_void_p
    core = ct.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    core.CFArrayGetCount.argtypes = (ct.c_void_p,)
    core.CFArrayGetCount.restype = ct.c_long
    core.CFArrayGetValueAtIndex.argtypes = (ct.c_void_p, ct.c_long)
    core.CFArrayGetValueAtIndex.restype = ct.c_void_p
    core.CFDictionaryGetValue.argtypes = (ct.c_void_p, ct.c_void_p)
    core.CFDictionaryGetValue.restype = ct.c_void_p
    core.CFNumberGetValue.argtypes = (ct.c_void_p, ct.c_int, ct.c_void_p)
    core.CFNumberGetValue.restype = ct.c_bool
    core.CFRelease.argtypes = (ct.c_void_p,)
    core.CFRelease.restype = None
    exclude_desktop_elements = 16
    cf_number_int = 9
    owner_key = ct.c_void_p.in_dll(graphics, "kCGWindowOwnerPID")
    layer_key = ct.c_void_p.in_dll(graphics, "kCGWindowLayer")

    def window_is_open(pid):
        # Include windows on inactive spaces and exclude desktop elements.
        windows = graphics.CGWindowListCopyWindowInfo(exclude_desktop_elements, 0)
        if not windows:
            return False
        try:
            for index in range(core.CFArrayGetCount(windows)):
                window = core.CFArrayGetValueAtIndex(windows, index)
                owner = core.CFDictionaryGetValue(window, owner_key)
                layer = core.CFDictionaryGetValue(window, layer_key)
                if owner and layer:
                    owner_pid, layer_number = ct.c_int(), ct.c_int()
                    core.CFNumberGetValue(owner, cf_number_int, ct.byref(owner_pid))
                    core.CFNumberGetValue(layer, cf_number_int, ct.byref(layer_number))
                    if owner_pid.value == pid and layer_number.value == 0:
                        return True
            return False
        finally:
            core.CFRelease(windows)

    return window_is_open


def launch(app, executable, version, window_is_open):
    path = app / "Contents/MacOS" / executable
    process_line = re.compile(r"\s*(\d+)\s+" + re.escape(str(path)))
    subprocess.run(["open", "-n", "-a", str(app)], check=True)
    deadline = time.monotonic() + 60
    pid = None
    try:
        while time.monotonic() < deadline:
            processes = subprocess.check_output(["ps", "-axww", "-o", "pid=,command="], text=True)
            for line in processes.splitlines():
                match = process_line.fullmatch(line)
                if match:
                    pid = int(match[1])
                    if window_is_open(pid):
                        return
                    break
            time.sleep(0.5)
        raise RuntimeError(f"Installed preview {version} did not open a native window")
    finally:
        if pid:
            try:
                os.kill(pid, signal.SIGTERM)
            except ProcessLookupError:
                pass


def install(dmg, installed, mount, staged):
    subprocess.run(["hdiutil", "verify", str(dmg)], check=True)
    subprocess.run(
        ["hdiutil", "attach", str(dmg), "-nobrowse", "-readonly", "-mountpoint", str(mount)],
        check=True,
    )
    try:
        subprocess.run(["ditto", str(mount / installed.name), str(staged)], check=True)
    finally:
        subprocess.run(["hdiutil", "detach", str(mount)], check=True)
    if installed.exists():
        installed.rename(installed.with_name("Previous Preview.app"))
    staged.rename(installed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--baseline-version", required=True)
    parser.add_argument("--upgrade", required=True, type=Path)
    parser.add_argument("--upgrade-version", required=True)
    parser.add_argument("--bundle-id", default="studio.voicestudio.preview.readiness")
    parser.add_argument("--report", required=True, type=Path)
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.error("The native DMG rehearsal requires macOS with a logged-in GUI session")
    window_is_open = window_probe()
    results = []
    with tempfile.TemporaryDirectory(prefix="ozzy-macos-preview-") as temporary:
        target = Path(temporary).resolve()
        installed = target / "Voice Studio Preview.app"
        mount = target / "mount"
        mount.mkdir()
        for dmg, version in (
            (args.baseline.resolve(), args.baseline_version),
            (args.upgrade.resolve(), args.upgrade_version),
        ):
            install(dmg, installed, mount, target / "staged.app")
            metadata = plistlib.loads((installed / "Contents/Info.plist").read_bytes())
            if (
                metadata["CFBundleShortVersionString"] != version
                or metadata["CFBundleIdentifier"] != args.bundle_id
            ):
                raise RuntimeError(f"Installed app identity or version does not match {version}")
            launch(installed, metadata["CFBundleExecutable"], version, window_is_open)
            with dmg.open("rb") as stream:
                checksum = hashlib.file_digest(stream, "sha256").hexdigest()
            results.append({"version": version, "sha256": checksum, "native_window": True})
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
