#!/usr/bin/env python3

import argparse
import os
import requests

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common import trello


def parse_args():
    parser = argparse.ArgumentParser(
        description="Create a Trello card in the list named by TRELLO_BENJAMIN_LIST_ID. "
                    "Prompts for the card name and description unless given as options.")
    parser.add_argument('--name', help='Card name (prompted for if not given)')
    parser.add_argument('--description', help='Card description (prompted for only when --name is not given)')
    parser.add_argument('--dry-run', action='store_true', help='Show the card that would be created, without creating it')
    return parser.parse_args()


def main():
    args = parse_args()  # first, so -h never creates anything
    # Load API credentials and list ID from environment variables
    api_key, token = trello.credentials()
    list_id = os.getenv('TRELLO_BENJAMIN_LIST_ID')

    if not api_key or not token or not list_id:
        print("Error: Missing Trello API credentials or list ID in environment variables.")
        return

    # Prompt user for card details
    card_name = (args.name if args.name is not None else input("What would you like to name the card? ")).strip()
    if not card_name:
        print("Error: Card name cannot be empty.")
        return
    
    if args.description is not None:
        card_desc = args.description.strip()
    elif args.name is not None:
        card_desc = ""  # --name given: non-interactive, no description unless --description is given
    else:
        card_desc = input("Any description for the card? (Press Enter to skip): ").strip()

    if args.dry_run:
        print(f"[DRY RUN] Would create card {card_name!r} in list {list_id}"
              + (f" with description {card_desc!r}" if card_desc else ""))
        return

    # Create a new Trello card in the specified list
    trello.create_card(api_key, token, list_id, card_name, card_desc)

if __name__ == "__main__":
    main()
