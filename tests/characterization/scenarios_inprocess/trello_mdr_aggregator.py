"""trello_mdr_aggregator.py: GET lists+cards for production and QC boards, print MDR report,
write ~/Desktop/MDR_Active_Report_<date>_<time>.csv."""
from _common import TRELLO_ENV, http_routes, without

PROD_LISTS = [{'id': 'p1', 'name': 'To Do'}, {'id': 'p2', 'name': 'ON HOLD - vendor'}, {'id': 'p3', 'name': 'Capture'}]
QC_LISTS = [{'id': 'q1', 'name': 'QC Inbox'}, {'id': 'q2', 'name': 'QC Done'}]
PROD_CARDS = [
    {'name': 'MDR100 Box 1', 'idList': 'p1'}, {'name': 'MDR100 Box 2', 'idList': 'p2'}, {'name': 'MDR100 Box 3', 'idList': 'p3'},
    {'name': 'MDR200 single', 'idList': 'p3'}, {'name': 'MDR300 Box 1', 'idList': 'p1'}, {'name': 'MDR300 Box 2', 'idList': 'zz'},
    {'name': 'MDR400 only', 'idList': 'p1'}, {'name': 'Not an MDR card', 'idList': 'p1'}, {'name': 'mdr500 lower', 'idList': 'p1'},
]
QC_CARDS = [
    {'name': 'MDR100 Box 4', 'idList': 'q1'}, {'name': 'MDR300 Box 3', 'idList': 'q2'}, {'name': 'MDR300 Box 4', 'idList': 'q2'},
    {'name': 'MDR300 Box 5', 'idList': 'q1'}, {'name': 'MDR300 Box 6', 'idList': 'q1'}, {'name': 'MDR300 Box 7', 'idList': 'q1'},
    {'name': 'MDR300 Box 8', 'idList': 'q1'}, {'name': 'MDR300 Box 9', 'idList': 'q1'},
    {'name': 'MDR999 orphan', 'idList': 'q1'},
]


def _routes(qc_cards_status=200):
    return http_routes(
        ('GET', r'/1/boards/board-prod-fake/lists\?', {'status': 200, 'json': PROD_LISTS}),
        ('GET', r'/1/boards/board-qc-fake/lists\?', {'status': 200, 'json': QC_LISTS}),
        ('GET', r'/1/boards/board-prod-fake/cards\?', {'status': 200, 'json': PROD_CARDS}),
        ('GET', r'/1/boards/board-qc-fake/cards\?', {'status': 200, 'json': QC_CARDS} if qc_cards_status == 200
         else {'status': qc_cards_status, 'text': 'rate limited'}),
    )


M = 'trello_mdr_aggregator'
SCENARIOS = [
    {'name': f'{M}-report', 'module': M, 'env': TRELLO_ENV, 'services': {'http': _routes()}},
    # QC cards fetch fails -> get_trello_data returns None -> iterating None raises TypeError.
    {'name': f'{M}-qc-cards-fail', 'module': M, 'env': TRELLO_ENV, 'services': {'http': _routes(qc_cards_status=429)}},
    {'name': f'{M}-missing-env', 'module': M, 'env': without(TRELLO_ENV, 'MPS_QUALITY_CONTROL_BOARD_ID')},
]
