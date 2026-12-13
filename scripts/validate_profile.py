#!/usr/bin/env python3
'''Validate the profile's local references and XML assets without network access.'''
from pathlib import Path
import re
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
readme = (root / "README.md").read_text(encoding="utf-8")
references = set(re.findall(r'(?:src|srcset)="(assets/[^"]+\.svg)"', readme))
assert len(references) == 16, f"Expected 16 theme-aware SVG assets, got {len(references)}"
badges = set(re.findall(r"\]\((assets/badges/[^)]+\.svg)\)", readme))
assert len(badges) == 33, f"Expected 33 technology badges, got {len(badges)}"
references |= badges
assert readme.count("<!-- profile:generated:start -->") == 1
assert readme.count("<!-- profile:generated:end -->") == 1
assert "https://pederklockmann.com/" in readme
for path in sorted(references):
    tree = ET.parse(root / path)
    assert tree.getroot().tag == "{http://www.w3.org/2000/svg}svg", path
    for element in tree.iter():
        assert element.tag.split("}")[-1] not in {"script", "foreignObject"}, path
        for key, value in element.attrib.items():
            assert not key.lower().startswith("on"), path
            if key.split("}")[-1] == "href":
                assert value.startswith("#"), path
print(f"Validated {len(references)} SVG assets and README references.")
