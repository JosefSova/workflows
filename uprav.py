#!/usr/bin/env python3
"""Z cz_online.m3u a poradi.txt složí moje_cz.m3u (vlastní pořadí a skupiny)."""
import os
import re

SRC, ORDER, OUT = "cz_online.m3u", "poradi.txt", "moje_cz.m3u"
HIDDEN, NEW = "SKRYTÉ", "Nové"
CZ = {"Undefined": "Ostatní", "Movies": "Filmy", "Documentary": "Dokumenty", "Sports": "Sport",
      "Music": "Hudba", "Kids": "Dětské", "Animation;Kids": "Dětské", "General": "Všeobecné",
      "News": "Zprávy", "Travel": "Cestování", "Lifestyle;Travel": "Cestování",
      "Entertainment": "Zábava", "Comedy": "Zábava", "Series": "Seriály"}


def split_extinf(line):
    quoted = False
    for i, c in enumerate(line):
        if c == '"':
            quoted = not quoted
        elif c == "," and not quoted:
            return line[:i], line[i + 1:].strip()
    return line, ""


def read_channels():
    channels, cur = [], None
    with open(SRC, encoding="utf-8-sig") as f:
        for line in (x.strip() for x in f):
            if line.startswith("#EXTINF:"):
                meta, name = split_extinf(line)
                tid = re.search(r'tvg-id="([^"]*)"', meta)
                group = re.search(r'group-title="([^"]*)"', meta)
                cur = {"meta": meta, "name": name, "id": tid[1] if tid else "",
                       "group": group[1] if group else "Undefined", "extra": []}
            elif cur and line.startswith("#"):
                cur["extra"].append(line)
            elif cur and line:
                cur["url"] = line
                channels.append(cur)
                cur = None
    return channels


def create_order(channels):
    groups = {}
    for c in channels:
        groups.setdefault(CZ.get(c["group"], c["group"]), []).append(c)
    with open(ORDER, "w", encoding="utf-8") as f:
        f.write("# Pořadí řádků = pořadí kanálů v televizi. [Název] začíná skupinu.\n"
                f"# Kanály ve skupině [{HIDDEN}] se nezobrazí. Text za | neměňte na začátku řádku.\n")
        for group, items in groups.items():
            f.write(f"\n[{group}]\n")
            f.writelines(f'{c["id"]} | {c["name"]}\n' for c in items)


def read_order():
    group = NEW
    with open(ORDER, encoding="utf-8-sig") as f:
        for line in (x.strip() for x in f):
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                group = line[1:-1].strip()
            else:
                tid, _, name = line.partition("|")
                yield group, tid.strip(), name.strip()


def with_group(meta, group):
    attr = 'group-title="' + group.replace('"', "'") + '"'
    if "group-title=" in meta:
        return re.sub(r'group-title="[^"]*"', lambda _: attr, meta)
    return meta + " " + attr


def main():
    channels = read_channels()
    if not channels:
        raise SystemExit("Zdrojový playlist je prázdný")
    if not os.path.exists(ORDER):
        create_order(channels)

    left = list(channels)
    result = []
    for group, tid, name in read_order():
        # nejdřív přesná shoda id i názvu, pak jen id, pak jen název
        match = (next((c for c in left if c["id"] == tid and c["name"] == name), None)
                 or next((c for c in left if tid and c["id"] == tid), None)
                 or next((c for c in left if name and c["name"] == name), None))
        if match:
            left.remove(match)
            if group != HIDDEN:
                result.append((group, match))
    result += [(NEW, c) for c in left]

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for group, c in result:
            f.write("\n".join([f'{with_group(c["meta"], group)},{c["name"]}', *c["extra"], c["url"]]) + "\n")
    print(f"{OUT}: {len(result)} kanálů, z toho nových {len(left)}")


if __name__ == "__main__":
    main()
