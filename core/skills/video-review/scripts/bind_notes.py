"""Binds the notes exported from the review page to the clips of the reviewed cut, before re-editing.

Usage: python bind_notes.py NOTES.json TIMELINE.json OUTPUT.json --version "<Episode> <Version>" --fps 30
  NOTES.json     the file saved with "Esporta note" on the review page
  TIMELINE.json  the same timeline the page was generated from
  OUTPUT.json    a new file (an existing one is never overwritten)
--version and --fps must be those of the reviewed page (the export carries both and they are checked).

For every note the output keeps the original note and adds, per clip it touches, the clip number, its "k" and "file"
keys from the timeline, and the note's span in frames local to that clip (localFrom/localTo, ends included).
Notes are in frames of the reviewed cut; after internal cuts or speed changes check the reference against the source.
"""
from pathlib import Path
from fractions import Fraction
import argparse, json


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8-sig"))


def bind(doc, timeline, version, fps):
    if doc["version"] != version or abs(doc["fps"] - float(fps)) > 1e-5:
        raise ValueError(f"notes are for {doc['version']!r} at {doc['fps']} fps, not {version!r} at {float(fps)}")
    end = 0
    for c in timeline:
        if c["at"] != end or c["f"] < 1:
            raise ValueError(f"timeline is not contiguous at frame {end}")
        end += c["f"]
    results = []
    for note in doc["notes"]:
        f, a, b = (note[x] for x in ("frame", "from", "to"))
        j = note["clip"] - 1
        if not (0 <= a <= b < end and 0 <= j < len(timeline) and timeline[j]["at"] <= f < timeline[j]["at"] + timeline[j]["f"]):
            raise ValueError(f"note outside the timeline at frame {f}")
        spans = []
        for i, c in enumerate(timeline, 1):
            lo = max(0, a - c["at"])
            hi = min(c["f"] - 1, b - c["at"])
            if lo <= hi:
                spans.append(dict(clip=i, key=c.get("k"), media=c.get("file"), localFrom=lo, localTo=hi))
        results.append(dict(note=note, localFrame=f - timeline[j]["at"], segments=spans))
    return dict(version=version, fps=str(fps), frames=end, items=results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for arg in ["notes", "timeline", "output"]:
        p.add_argument(arg, type=Path)
    p.add_argument("--version", required=True)
    p.add_argument("--fps", required=True, type=Fraction)
    a = p.parse_args()
    data = bind(load(a.notes), load(a.timeline), a.version, a.fps)
    with a.output.open("x", encoding="utf8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(len(data["items"]), "notes,", data["frames"], "frames ->", a.output)
