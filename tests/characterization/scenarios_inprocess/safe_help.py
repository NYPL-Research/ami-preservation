"""-h on the scripts that used to act as soon as they started (no argparse).

These run here, not in the real-environment help snapshots (run.py's NO_HELP), so that a mistake
could never reach Trello or the disc drive: credentials are fake, the network is blocked and
subprocess calls are only recorded. Each must print help and exit 0 with no service calls.
"""
SCENARIOS = [
    {'name': f'{m}-help', 'module': m, 'args': ['-h']}
    for m in ['dvd_iso_rip', 'trello_card_creator', 'trello_list_ids', 'trello_mdr_aggregator',
              'trello_qcqueue_mover']
]
