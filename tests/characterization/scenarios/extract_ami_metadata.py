"""Scenarios for extract_ami_metadata.py (schema digitized_*.json -> type/format Excel workbook).

The .xlsx output is binary, so the snapshot records its size; stdout records counts.
"""
import json
from pathlib import Path
import fixtures_disc_extra as fd

# openpyxl stamps the current time into the workbook; freeze it so the .xlsx size is stable
ENVS = [fd.SandboxEnv(freeze_openpyxl=True) for _ in range(3)]


def _schema_tree(sb: Path):
    for env in ENVS:
        env.prepare(sb)
    root = sb / 'ami-metadata' / 'versions'
    s2 = root / '2.0' / 'schema'
    s2.mkdir(parents=True)
    # JSON-Schema style nesting with enum values
    (s2 / 'digitized_video.json').write_text(json.dumps({
        'properties': {'source': {'properties': {'object': {'properties': {
            'type': {'enum': ['video cassette analog', 'video cassette digital']},
            'format': {'enum': ['VHS', 'Betacam SP', 'MiniDV', None]}}}}}}}))
    # const / default values, wrapped in an outer object (fallback recursion)
    (s2 / 'digitized_audio.json').write_text(json.dumps({
        'wrapper': {'source': {'object': {'type': {'const': 'audio cassette analog'},
                                          'format': {'default': 'Compact cassette'}}}}}))
    # flattened dot keys and plain values
    (s2 / 'digitized_film.json').write_text(json.dumps({
        'source.object.type': 'film', 'source.object.format': ['16mm film, optical track', '35mm film']}))
    # no source.object fields at all -> [Not Found]
    (s2 / 'digitized_misc.json').write_text(json.dumps({'title': 'nothing here'}))
    # unparseable file -> warning
    (s2 / 'digitized_broken.json').write_text('{ not json')
    # not matching the glob
    (s2 / 'born_digital.json').write_text(json.dumps({'source.object.type': 'ignored'}))
    s1 = root / '1.0' / 'schema'
    s1.mkdir(parents=True)
    (s1 / 'other.json').write_text('{}')


SCENARIOS = [
    {'name': 'extract_ami_metadata-v2', 'module': 'extract_ami_metadata', 'setup': _schema_tree, 'env': ENVS[0],
     'args': lambda sb: ['-i', str(sb / 'ami-metadata'), '-o', str(sb / 'out' / 'summary.xlsx')]},
    {'name': 'extract_ami_metadata-version-without-digitized', 'module': 'extract_ami_metadata',
     'setup': _schema_tree, 'env': ENVS[1],
     'args': lambda sb: ['-i', str(sb / 'ami-metadata'), '-o', str(sb / 'summary.xlsx'), '-v', '1.0']},
    {'name': 'extract_ami_metadata-missing-version', 'module': 'extract_ami_metadata', 'setup': _schema_tree, 'env': ENVS[2],
     'args': lambda sb: ['-i', str(sb / 'ami-metadata'), '-o', str(sb / 'summary.xlsx'), '-v', '9.9']},
    {'name': 'extract_ami_metdata-old-name', 'module': 'extract_ami_metdata', 'setup': _schema_tree, 'env': ENVS[0],
     'args': lambda sb: ['-i', str(sb / 'ami-metadata'), '-o', str(sb / 'out' / 'summary.xlsx')]},
]
