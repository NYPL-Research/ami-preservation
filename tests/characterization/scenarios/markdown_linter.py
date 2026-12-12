"""Scenarios for markdown_linter.py (report formatting issues; -o writes a cleaned copy)."""
from pathlib import Path

import fixtures_bags_extra as fb

M = 'markdown_linter'

MESSY = '''# Specs
## Contents
- [Video](#video_specs)
- [Audio](#audio)
<a name="video_specs"></a>
#### Video


Filenames look like division_123456_v01_pm.mkv or division_abc_pm.mkv.
\t- tabbed item
* starred item

| Role | Codec |
| --- | --- |
| pm | FFV1 | extra |
<a name="video_specs"></a>
## Audio   
    division_bad_example stays (code block)

'''

CLEAN = '''# Specs

* [Video](#video)

<a name="video"></a>

## Video

Example: division_123456_v01_pm.mkv
'''


SCENARIOS = [
    {'name': f'{M}-issues-and-fix', 'module': M, 'setup': lambda sb: fb.write_text(sb / 'spec.md', MESSY),
     'args': lambda sb: ['-i', str(sb / 'spec.md'), '-o', str(sb / 'spec_clean.md')]},
    {'name': f'{M}-clean', 'module': M, 'setup': lambda sb: fb.write_text(sb / 'spec.md', CLEAN),
     'args': lambda sb: ['-i', str(sb / 'spec.md')]},
]
