"""Scenarios for json_validator.py (type counts + ajv validation against the ami-metadata schemas).

ajv is not one of the harness's recorded tools, so its calls do not appear under "commands";
its validation output does appear in stdout/stderr (before the script's own buffered prints).
Each invalid file is kept to a single schema error: ajv (node) writes to a pipe asynchronously
and exits, so a report longer than ~512 bytes is truncated at a random point.
"""
import json
from pathlib import Path

import fixtures as fx
import fixtures_bags_extra as fb

M = 'json_validator'


def _jsons(sb: Path):
    fb.copy_schemas(sb / 'ami-metadata')
    d = sb / 'jsons'
    fb.video_object(d, '123456', sc=False)                        # valid video cassette analog
    fb.audio_object(d, '234567', em=False)                        # audio reel analog: one schema error
    bad = d / 'PreservationMasters/myd_234567_v01_pm.json'
    ours = json.loads(bad.read_text())
    data = json.loads((fb.DATA / 'ami-metadata/versions/2.0/sample/sample_digitized_audioreelanalog.json').read_text())
    data.update({k: ours[k] for k in ('asset', 'bibliographic', 'technical')})
    data['source']['audioRecording']['audioSoundField'] = 'stereo'   # sample spells it 'quadrophonic'
    del data['technical']['durationHuman']
    bad.write_text(json.dumps(data, indent=4) + '\n')
    digital = sb / 'stage' / 'myd_345678_v01_pm.mkv'
    fx.video(digital, seconds=1)
    fb.fix_mtimes(digital)
    fx.write_json(d / 'Digital' / 'myd_345678_v01_pm.json',
                  fb.sidecar(digital, 'video cassette digital', 'Digital Betacam'))
    fx.write_json(d / 'premis-events.json', {'events': []})      # skipped by name
    fb.write_text(d / '.hidden.json', '{')                         # skipped (hidden)


def _unhandled(sb: Path):
    fb.copy_schemas(sb / 'ami-metadata')
    fx.write_json(sb / 'jsons' / 'myd_456789_v01_pm.json',
                  {'source': {'object': {'type': 'film', 'format': '70mm film'}}})


SCENARIOS = [
    {'name': f'{M}-mixed', 'module': M, 'setup': _jsons,
     'args': lambda sb: ['-m', str(sb / 'ami-metadata'), '-i', str(sb / 'jsons')]},
    {'name': f'{M}-unhandled-type', 'module': M, 'setup': _unhandled,
     'args': lambda sb: ['-m', str(sb / 'ami-metadata'), '-i', str(sb / 'jsons')]},
    {'name': f'{M}-bad-directory', 'module': M, 'setup': lambda sb: fb.copy_schemas(sb / 'ami-metadata'),
     'args': lambda sb: ['-m', str(sb / 'ami-metadata'), '-i', str(sb / 'nope')]},
]

# Relative paths (the harness runs scripts from the sandbox folder).
SCENARIOS.append({'name': f'{M}-relative-paths', 'module': M, 'setup': _jsons,
                  'args': lambda sb: ['-m', 'ami-metadata', '-i', 'jsons']})
