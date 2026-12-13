"""Verify the exact alpha3 inputs without copying game or dialogue files."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

REVISIONS = {
    "zelda": "5020bfa67c2f1ca2cadce2943e6ca8aa4fecd617",
    "ootfa-translation": "bad2c83e0cd1699e5a65916bea12538435e13ca6",
    "ootfa-helper": "cb61ded3cafe9784c5122bc0a3f21c37a42ecf88",
}


def read(root, project, name):
    return subprocess.check_output(
        ["git", "-C", root / project, "show", REVISIONS[project] + ":" + name]
    )


def verify(root):
    def source(name):
        return read(root, "zelda", name)

    read(root, "ootfa-helper", "README.md")
    pins = json.loads(source("native/oot_v10_v07_font/fit-pins.json"))
    bank = {}
    for i, (name, digest) in enumerate(pins["translations"].items()):
        data = source(name)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(name)
        if not i and data != read(root, "ootfa-translation", "exports/dialogue-fa-drafts.json"):
            raise ValueError("draft bank mismatch")
        seen = set()
        for row in json.loads(data)["entries"]:
            key = row["id"]
            if key in seen or (i and key not in bank):
                raise ValueError((name, key))
            seen.add(key)
            if i and (row["source_sha256"] != bank[key]["source_sha256"]
                      or len(row["texts"]) != len(bank[key]["texts"])):
                raise ValueError((name, key, "segment binding"))
            bank[key] = row
        if not i:
            original = bank.copy()
    if len(bank) != 2114 or len(pins["translations"]) != 6:
        raise ValueError("incomplete inputs")
    path = "patches/ootfa-cluster-v0.8-alpha3/"
    manifest = json.loads(source(path + "manifest.json"))
    if hashlib.sha256(source(path + "sample.bps")).hexdigest() != manifest["patch_sha256"]:
        raise ValueError("alpha3 patch mismatch")
    print(len(bank), "IDs,", sum(bank[k]["texts"] != v["texts"] for k, v in original.items()),
          "changed vs drafts")
    payload = {k: v["texts"] for k, v in bank.items()}
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode()
    print("alpha3 texts SHA256", hashlib.sha256(encoded).hexdigest())


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
