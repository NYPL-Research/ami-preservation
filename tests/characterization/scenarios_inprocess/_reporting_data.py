"""Deterministic fake FileMaker rows for the reporting scripts (frozen clock: 2025-03-14)."""
import random

DIVISIONS = ['MUS', 'RHA', 'myh', 'SCM', 'scb', 'THE', 'myt', 'DAN', 'MSS', 'mao', 'grd']
COLLECTIONS = ['Alpha Papers, 1950-1980', 'Beta Records', 'Gamma Collection', 'Delta Tapes, part 2',
               'Epsilon Archive', 'Zeta Films', 'Eta Oral Histories', 'Theta Recordings']
OBJECTS = [('video cassette analog', 'VHS'), ('video cassette analog', 'Betacam SP'), ('video cassette digital', 'DVCAM'),
           ('video optical disc', 'DVD'), ('video reel', '1 inch open reel video'), ('film', '16mm film, optical sound'),
           ('audio reel analog', 'quarter-inch open-reel audio'), ('audio cassette analog', 'Audio cassette'),
           ('audio grooved disc', 'Lacquer disc'), ('audio optical disc', 'CD-R'), ('data optical disc', 'CD-ROM')]
PROJECTS = ['Programmatic Digitization', 'Researcher Request', 'Exhibition/Public Program', 'Priority']
OPERATORS = ['Smith', 'Jones', 'Lee', None]
DEVICES = [('Fake Deck 9000', 'SN-1'), ('Fake Deck 9000', 'SN-2'), ('Fake Turntable', 'TT-7'), (None, None)]


def _months():
    # 2023-07 .. 2025-03 inclusive
    y, m = 2023, 7
    while (y, m) <= (2025, 3):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def collection_rows():
    """Rows for ami_collections_digitization_reporter's UNION query (8 aliased columns)."""
    rng = random.Random(1)
    rows, pid = [], 300000
    for y, m in _months():
        for _ in range(rng.randint(3, 9)):
            pid += 1
            otype, fmt = rng.choice(OBJECTS)
            div = rng.choice(DIVISIONS)
            date = f'{y:04d}-{m:02d}-{rng.randint(1, 28):02d}'
            coll = rng.choice(COLLECTIONS)
            for role in ('pm', 'sc'):
                rows.append([f'{div.lower()}_{pid}_v01_{role}.mkv', str(pid), date, coll, div, fmt, otype,
                             rng.choice(PROJECTS)])
    return rows


COLLECTION_COLS = ['referenceFilename', 'primaryID', 'dateCreated', 'cmsCollectionTitle', 'vernacularDivisionCode',
                   'format', 'objectType', 'projectType']

INHOUSE_COLS = ['asset.referenceFilename', 'bibliographic.primaryID', 'technical.dateCreated', 'technical.fileFormat',
                'technical.fileSize.measure', 'technical.durationMilli.measure', 'asset.fileRole',
                'digitizer.operator.lastName', 'digitizationProcess.playbackDevice.model',
                'digitizationProcess.playbackDevice.serialNumber', 'bibliographic.vernacularDivisionCode',
                'source.object.format', 'source.object.type', 'cmsCollectionTitle', 'projectType']
VENDOR_COLS = ['asset.referenceFilename', 'bibliographic.primaryID', 'technical.dateCreated', 'technical.fileFormat',
               'technical.fileSize.measure', 'technical.durationMilli.measure', 'asset.fileRole', 'mediaType',
               'bibliographic.vernacularDivisionCode', 'source.object.format', 'source.object.type', 'cmsCollectionTitle']


def tracker_rows(vendor=False, seed=2):
    rng = random.Random(seed)
    rows, pid = [], 400000 if not vendor else 500000
    for y, m in _months():
        for _ in range(rng.randint(2, 6)):
            pid += 1
            otype, fmt = rng.choice(OBJECTS)
            div = rng.choice(DIVISIONS)
            d = rng.randint(1, 28)
            # FileMaker returns both ISO and US dates depending on field/source
            date = f'{y:04d}-{m:02d}-{d:02d}' if rng.random() < 0.7 else f'{m}/{d}/{y}'
            coll = rng.choice(COLLECTIONS)
            op = rng.choice(OPERATORS)
            model, serial = rng.choice(DEVICES)
            for role, ext in (('pm', 'mkv'), ('sc', 'mp4')):
                size = rng.randint(10_000_000, 90_000_000_000)
                dur = float(rng.randint(60_000, 7_200_000))
                if vendor:
                    rows.append([f'{div.lower()}_{pid}_v01_{role}.{ext}', str(pid), date, ext, str(size), dur, role,
                                 'video' if otype.startswith('video') else 'audio', div, fmt, otype, coll])
                else:
                    rows.append([f'{div.lower()}_{pid}_v01_{role}.{ext}', str(pid), date, ext, str(size), dur, role, op,
                                 model, serial, div, fmt, otype, coll, rng.choice(PROJECTS)])
    return rows
