"""Trello helpers shared by the trello_* scripts and clean_spec_csv_to_excel.

Each script still builds its own requests (parameter order and whether credentials go in the
URL or in `params` are unchanged); this module only holds what they all repeated.
"""
from __future__ import annotations

import os

import requests

API_ROOT = 'https://api.trello.com/1'


def credentials() -> tuple[str | None, str | None]:
    """(TRELLO_API_KEY, TRELLO_TOKEN) from the environment; None for any that is unset."""
    return os.getenv('TRELLO_API_KEY'), os.getenv('TRELLO_TOKEN')


def create_card(api_key, token, list_id, card_name, card_desc=""):
    """Create a card in a specified Trello list"""
    url = f"{API_ROOT}/cards"
    query = {
        'key': api_key,
        'token': token,
        'idList': list_id,
        'name': card_name,
        'desc': card_desc
    }
    response = requests.post(url, params=query)
    if response.status_code == 200:
        print(f"Card '{card_name}' created successfully!")
    else:
        print(f"Failed to create card. Status code: {response.status_code}, Response: {response.text}")
