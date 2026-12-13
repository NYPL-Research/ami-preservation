#!/usr/bin/env python3

import argparse
import os
import requests

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common import trello

def fetch_trello_lists_and_members(board_id):
    # Fetch API key and token from environment variables
    api_key, token = trello.credentials()

    if not api_key or not token:
        print("API key or token is not set.")
        return

    # URL to fetch all lists on a board
    list_url = f"{trello.API_ROOT}/boards/{board_id}/lists"
    member_url = f"{trello.API_ROOT}/boards/{board_id}/members"

    # Parameters including the API key and token
    params = {
        'key': api_key,
        'token': token
    }

    # Make the HTTP request for lists
    list_response = requests.get(list_url, params=params)
    if list_response.status_code == 200:
        lists = list_response.json()
        # Print each list ID and name
        print("Lists on the Board:")
        for list in lists:
            print(f"List Name: {list['name']}, List ID: {list['id']}")
    else:
        print("Failed to fetch lists:", list_response.status_code)

    # Make the HTTP request for members
    member_response = requests.get(member_url, params=params)
    if member_response.status_code == 200:
        members = member_response.json()
        # Print each member ID and username
        print("\nMembers on the Board:")
        for member in members:
            print(f"Member Name: {member['fullName']}, Member Username: {member['username']}, Member ID: {member['id']}")
    else:
        print("Failed to fetch members:", member_response.status_code)

def main():
    parser = argparse.ArgumentParser(
        description="Print the lists and members (names and IDs) of a Trello board. Read-only.")
    parser.add_argument('--board', help='Trello board ID (prompted for if not given)')
    args = parser.parse_args()
    board_id = args.board if args.board else input("Enter the Trello board ID: ")
    fetch_trello_lists_and_members(board_id)


if __name__ == "__main__":
    main()
