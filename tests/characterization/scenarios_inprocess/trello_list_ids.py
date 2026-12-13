"""trello_list_ids.py: prompts for a board ID, GET board lists and members. (No main(); pyproject
declares trello_list_ids:main.)"""
from _common import TRELLO_ENV, http_routes, without

OK = http_routes(
    ('GET', r'/1/boards/board-x/lists\?', {'status': 200, 'json': [{'id': 'l1', 'name': 'Inbox'}, {'id': 'l2', 'name': 'Done'}]}),
    ('GET', r'/1/boards/board-x/members\?', {'status': 200, 'json': [{'id': 'm1', 'fullName': 'Fake Person', 'username': 'fakeperson'}]}),
)
M = 'trello_list_ids'
SCENARIOS = [
    {'name': f'{M}-ok', 'module': M, 'env': TRELLO_ENV, 'stdin': 'board-x\n', 'services': {'http': OK}},
    {'name': f'{M}-not-found', 'module': M, 'env': TRELLO_ENV, 'stdin': 'board-404\n',
     'services': {'http': http_routes(('GET', r'/lists', {'status': 404, 'text': 'not found'}),
                                      ('GET', r'/members', {'status': 401, 'text': 'unauthorized'}))}},
    {'name': f'{M}-missing-env', 'module': M, 'env': without(TRELLO_ENV, 'TRELLO_TOKEN'), 'stdin': 'board-x\n'},
]

# Board ID as an option (no prompt)
SCENARIOS.append({'name': f'{M}-board-option', 'module': M, 'env': TRELLO_ENV, 'args': ['--board', 'board-x'],
                  'services': {'http': OK}})
