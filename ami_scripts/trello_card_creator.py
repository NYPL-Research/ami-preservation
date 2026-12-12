#!/usr/bin/env python3

import os
import requests

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common import trello


def main():
    # Load API credentials and list ID from environment variables
    api_key, token = trello.credentials()
    list_id = os.getenv('TRELLO_BENJAMIN_LIST_ID')

    if not api_key or not token or not list_id:
        print("Error: Missing Trello API credentials or list ID in environment variables.")
        return

    # Prompt user for card details
    card_name = input("What would you like to name the card? ").strip()
    if not card_name:
        print("Error: Card name cannot be empty.")
        return
    
    card_desc = input("Any description for the card? (Press Enter to skip): ").strip()

    # Create a new Trello card in the specified list
    trello.create_card(api_key, token, list_id, card_name, card_desc)

if __name__ == "__main__":
    main()
