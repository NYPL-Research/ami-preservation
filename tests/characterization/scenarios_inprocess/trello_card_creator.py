"""trello_card_creator.py: prompts (input) for name/description, POST /1/cards."""
from _common import TRELLO_ENV, http_routes, without

OK = http_routes(('POST', r'^https://api\.trello\.com/1/cards\?', {'status': 200, 'json': {'id': 'card-new'}}))
M = 'trello_card_creator'
SCENARIOS = [
    {'name': f'{M}-create', 'module': M, 'env': TRELLO_ENV, 'stdin': '  Fix deck 3 & clean heads \nAudio rm / 2nd\n',
     'services': {'http': OK}},
    {'name': f'{M}-api-error', 'module': M, 'env': TRELLO_ENV, 'stdin': 'Card\n\n',
     'services': {'http': http_routes(('POST', r'/1/cards', {'status': 401, 'text': 'invalid token'}))}},
    {'name': f'{M}-empty-name', 'module': M, 'env': TRELLO_ENV, 'stdin': '   \n'},
    {'name': f'{M}-missing-env', 'module': M, 'env': without(TRELLO_ENV, 'TRELLO_BENJAMIN_LIST_ID')},
    {'name': f'{M}-eof-on-prompt', 'module': M, 'env': TRELLO_ENV, 'stdin': ''},
]

# Non-interactive: name and description as options (no prompts)
SCENARIOS += [
    {'name': f'{M}-options', 'module': M, 'env': TRELLO_ENV, 'services': {'http': OK},
     'args': ['--name', 'Fix deck 3', '--description', 'Audio rm 2']},
    {'name': f'{M}-dry-run', 'module': M, 'env': TRELLO_ENV, 'services': {'http': OK},
     'args': ['--name', 'Fix deck 3', '--dry-run']},
]
