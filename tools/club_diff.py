"""What changed in the club list since the last commit: new and removed official HYROX Training Clubs.

    python tools/club_diff.py                 # compares site/data/gyms.json with the committed version
    python tools/club_diff.py old.json new.json

Every club must link to its official HYROX Training Club finder listing (finderUrl); any that don't
are reported as "unofficial" so they can be checked before publishing.
"""
import json, subprocess, sys

FINDER = "hyrox-training-finder.hyrox.com"


def load(path):
    if path.startswith("git:"):
        raw = subprocess.run(["git", "show", path[4:]], capture_output=True, text=True, check=True).stdout
        return json.loads(raw)["gyms"]
    return json.load(open(path, encoding="utf-8"))["gyms"]


def main(old_path="git:HEAD:site/data/gyms.json", new_path="site/data/gyms.json"):
    try:
        old = {g["id"]: g for g in load(old_path)}
    except Exception:
        old = {}
    new = {g["id"]: g for g in load(new_path)}
    out = {
        "added": [f'{g["name"]} ({g["city"]})' for i, g in new.items() if i not in old],
        "removed": [f'{g["name"]} ({g["city"]})' for i, g in old.items() if i not in new],
        "unofficial": [g["name"] for g in new.values() if FINDER not in (g.get("finderUrl") or "")],
        "total": len(new),
    }
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    main(*sys.argv[1:3])
