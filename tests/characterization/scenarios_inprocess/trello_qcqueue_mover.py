"""trello_qcqueue_mover.py: GET target list (for idBoard), GET source list cards, PUT each card."""
from _common import TRELLO_ENV, http_routes, without


def _routes(move_status=200, cards_status=200, list_status=200):
    def move(method, url, body):
        if 'card-2' in url and move_status != 200:
            return {'status': move_status, 'text': 'invalid value for idList'}
        return {'status': 200, 'json': {'id': 'moved'}}
    return http_routes(
        ('GET', r'/1/lists/list-qcinbox-fake\?', {'status': list_status, 'json': {'id': 'list-qcinbox-fake', 'idBoard': 'board-qc-fake', 'name': 'Inbox'}}
         if list_status == 200 else {'status': list_status, 'text': 'list not found'}),
        ('GET', r'/1/lists/list-qcqueue-fake/cards\?', {'status': cards_status, 'json': [{'id': 'card-1'}, {'id': 'card-2'}, {'id': 'card-3'}]}
         if cards_status == 200 else {'status': cards_status, 'text': 'nope'}),
        ('PUT', r'/1/cards/card-\d\?', move),
    )


M = 'trello_qcqueue_mover'
SCENARIOS = [
    {'name': f'{M}-move-all', 'module': M, 'env': TRELLO_ENV, 'services': {'http': _routes()}},
    {'name': f'{M}-one-move-fails', 'module': M, 'env': TRELLO_ENV, 'services': {'http': _routes(move_status=400)}},
    {'name': f'{M}-target-list-fails', 'module': M, 'env': TRELLO_ENV, 'services': {'http': _routes(list_status=404)}},
    {'name': f'{M}-cards-fail', 'module': M, 'env': TRELLO_ENV, 'services': {'http': _routes(cards_status=500)}},
    {'name': f'{M}-missing-env', 'module': M, 'env': without(TRELLO_ENV, 'IN_HOUSE_QC_INBOX_LIST_ID')},
]

# --dry-run: reads the lists and cards, lists what would move, and makes no PUT
SCENARIOS.append({'name': f'{M}-dry-run', 'module': M, 'env': TRELLO_ENV, 'args': ['--dry-run'],
                  'services': {'http': _routes()}})
