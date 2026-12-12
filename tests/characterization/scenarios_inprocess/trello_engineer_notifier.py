"""trello_engineer_notifier.py: find card by name on NYPL_MPL_BOARD_ID, PUT to engineer's list, POST a
comment mentioning them, POST idMembers. Args are parsed at import time."""
from _common import TRELLO_ENV, http_routes, without

CARDS = {'status': 200, 'json': [{'id': 'c-1', 'name': 'MDR123 Box 4 '}, {'id': 'c-2', 'name': 'Other'}]}


def _routes(move=None, comment=None, member=None):
    return http_routes(
        ('GET', r'/1/boards/board-prod-fake/cards\?', CARDS),
        ('PUT', r'/1/cards/c-1\?', move or {'status': 200, 'json': {'id': 'c-1', 'idList': 'list-smith-fake'}}),
        ('POST', r'/1/cards/c-1/actions/comments\?', comment or {'status': 200, 'json': {'id': 'action-1'}}),
        ('POST', r'/1/cards/c-1/idMembers\?', member or {'status': 200, 'json': ['member-smith-fake']}),
    )


M = 'trello_engineer_notifier'
SCENARIOS = [
    {'name': f'{M}-full', 'module': M, 'env': TRELLO_ENV, 'args': ['-c', 'mdr123 box 4', '-e', 'smith'],
     'services': {'http': _routes()}},
    {'name': f'{M}-assign-member-fails', 'module': M, 'env': TRELLO_ENV, 'args': ['-c', 'MDR123 Box 4', '-e', 'Smith'],
     'services': {'http': _routes(member={'status': 400, 'text': 'member not on board'})}},
    {'name': f'{M}-move-fails', 'module': M, 'env': TRELLO_ENV, 'args': ['-c', 'MDR123 Box 4', '-e', 'smith'],
     'services': {'http': _routes(move={'status': 400, 'text': 'invalid value for idList'})}},
    # Comment POST fails -> assign_member returns None -> `'id' in None` TypeError (current behavior).
    {'name': f'{M}-comment-fails', 'module': M, 'env': TRELLO_ENV, 'args': ['-c', 'MDR123 Box 4', '-e', 'smith'],
     'services': {'http': _routes(comment={'status': 500, 'text': 'server error'})}},
    {'name': f'{M}-no-username-env', 'module': M, 'env': without(TRELLO_ENV, 'TRELLO_SMITH_USERNAME'),
     'args': ['-c', 'MDR123 Box 4', '-e', 'smith'], 'services': {'http': _routes()}},
    {'name': f'{M}-unknown-engineer', 'module': M, 'env': TRELLO_ENV, 'args': ['-c', 'MDR123 Box 4', '-e', 'nobody'],
     'services': {'http': _routes()}},
    {'name': f'{M}-card-not-found', 'module': M, 'env': TRELLO_ENV, 'args': ['-c', 'missing card', '-e', 'smith'],
     'services': {'http': _routes()}},
    {'name': f'{M}-board-fetch-fails', 'module': M, 'env': TRELLO_ENV, 'args': ['-c', 'x', '-e', 'smith'],
     'services': {'http': http_routes(('GET', r'/cards', {'status': 401, 'text': 'invalid key'}))}},
    {'name': f'{M}-no-board-env', 'module': M, 'env': without(TRELLO_ENV, 'NYPL_MPL_BOARD_ID'), 'args': ['-c', 'x', '-e', 'smith']},
    {'name': f'{M}-no-args', 'module': M, 'env': TRELLO_ENV, 'args': []},
]
