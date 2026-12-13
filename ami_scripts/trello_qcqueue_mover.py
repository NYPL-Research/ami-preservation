#!/usr/bin/env python3

import argparse
import os
import requests

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common import trello


def move_cards(source_list_id, target_list_id, dry_run=False):
    api_key, token = trello.credentials()
    
    # Get the correct target board ID from the target list
    url_get_list = f"{trello.API_ROOT}/lists/{target_list_id}?key={api_key}&token={token}"
    list_response = requests.get(url_get_list)
    if list_response.status_code == 200:
        list_details = list_response.json()
        target_board_id = list_details['idBoard']  # This ensures you are using the correct board ID
        print(f"Target list details: {list_details}")
    else:
        print(f"Failed to fetch target list details: {list_response.text}")
        return

    url_get_cards = f"{trello.API_ROOT}/lists/{source_list_id}/cards?key={api_key}&token={token}"
    cards_response = requests.get(url_get_cards)
    if cards_response.status_code != 200:
        print("Failed to fetch cards:", cards_response.status_code, cards_response.text)
        return

    cards = cards_response.json()
    if dry_run:
        print(f"[DRY RUN] Would move {len(cards)} cards from the source list to the target list:")
        for card in cards:
            print(f"  {card['id']}  {card.get('name', '')}")
        return

    print(f"Moving {len(cards)} cards from the source list to the target list.")

    for card in cards:
        url_move_card = f"{trello.API_ROOT}/cards/{card['id']}"
        params = {
            'key': api_key,
            'token': token,
            'idList': target_list_id,
            'idBoard': target_board_id  # Use the correct board ID obtained from the list details
        }
        move_response = requests.put(url_move_card, params=params)
        if move_response.status_code != 200:
            print(f"Failed to move card {card['id']} to list {target_list_id} on board {target_board_id}: {move_response.text}")
        else:
            print(f"Card {card['id']} moved successfully to list {target_list_id} on board {target_board_id}.")

def parse_args():
    parser = argparse.ArgumentParser(
        description="Move every card in the QC queue list (TRELLO_QCQUEUE_LIST_ID) to the in-house QC "
                    "inbox list (IN_HOUSE_QC_INBOX_LIST_ID). Moves cards as soon as it runs; use "
                    "--dry-run to see which cards would move.")
    parser.add_argument('--dry-run', action='store_true', help='List the cards that would be moved, without moving them')
    return parser.parse_args()


def main():
    args = parse_args()  # first, so -h never moves anything
    source_list_id = os.getenv('TRELLO_QCQUEUE_LIST_ID')
    target_list_id = os.getenv('IN_HOUSE_QC_INBOX_LIST_ID')

    if not source_list_id or not target_list_id:
        print("Source or target list ID not set. Check environment variables.")
        return

    move_cards(source_list_id, target_list_id, dry_run=args.dry_run)

if __name__ == "__main__":
    main()
