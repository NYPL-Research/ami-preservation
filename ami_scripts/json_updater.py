#!/usr/bin/env python3

import argparse
import json
import logging
from pathlib import Path
import re
from pymediainfo import MediaInfo
import os

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common import bagit
from ami_scripts.common import log

def get_args():
    parser = argparse.ArgumentParser(description='Update JSON files in a directory')
    parser.add_argument('-s', '--source', help='Path to the source directory of JSON files', required=True)
    parser.add_argument('-m', '--mediainfo', help='Update MediaInfo information in JSON files', action='store_true')
    parser.add_argument('-k', '--key', help='Key to update in JSON files')
    parser.add_argument('-c', '--checksum', action='store_true', help='Update checksums and payload oxum for BagIt bag')
    args = parser.parse_args()
    return args


def remove_unwanted_files(source_directory):
    unwanted_files = list(source_directory.rglob('.DS_Store')) + list(source_directory.rglob('._*'))
    for file in unwanted_files:
        try:
            file.unlink()
            logging.info(f"Removed unwanted file: {file}")
        except Exception as e:
            logging.error(f"Failed to remove {file}: {e}")


def get_media_files(source_directory):
    media_files = []
    json_files = []
    
    for item in source_directory.glob('**/*'):
        if item.is_file() and item.suffix in ('.flac', '.mp4', '.mkv', '.wav', '.iso', '.mov'):
            media_files.append(item)
        elif item.is_file() and item.suffix == '.json':
            json_files.append(item)
    
    return media_files, json_files


def process_media_files(source_directory):
    file_list, json_list = get_media_files(source_directory)
    media_info_dict = {}

    for media_file in file_list:
        media_info_dict[media_file.stem] = media_file

    for json_file in json_list:
        media_file = media_info_dict.get(json_file.stem)

        if media_file is None:
            logging.warning(f"No media file found for JSON file {json_file}")
            continue

        media_info = MediaInfo.parse(media_file)
        general_tracks = [t for t in media_info.tracks if t.track_type == "General"]
        if general_tracks:
            general_data = general_tracks[0].to_data()
        else:
            logging.warning(f"No general track found for media file {media_file}")
            continue

        with open(json_file, "r", encoding="utf-8-sig") as jsonFile:
            data = json.load(jsonFile)

        data['asset']['referenceFilename'] = media_file.name
        data['technical']['filename'] = media_file.stem
        data['technical']['extension'] = media_file.suffix[1:]

        file_role = extract_file_role(media_file.stem)
        if file_role:
            data['asset']['fileRole'] = file_role

        date_created = general_data.get('file_last_modification_date', '')
        date_pattern = re.compile(r'\d{4}-\d{2}-\d{2}')
        match = date_pattern.search(date_created)
        data['technical']['dateCreated'] = match.group(0) if match else ''
        
        data['technical']['fileSize']['measure'] = int(general_data.get('file_size', 0))
        data['technical']['fileFormat'] = general_data.get('format', '')
        
        # Handling the duration data
        duration = general_data.get('duration')
        if duration is not None:
            data['technical']['durationMilli'] = {'measure': int(duration), 'unit': 'ms'}

        # Simplify audio codec information
        audio_codec = general_data.get('audio_codecs', '')
        if audio_codec:
            # Split on '/' and strip whitespace, then take the unique set to avoid duplicates
            unique_codecs = set(code.strip() for code in audio_codec.split('/'))
            simplified_codec = ' / '.join(unique_codecs)  # Join unique codec names with '/'
            data['technical']['audioCodec'] = simplified_codec

        # Video codec and duration in human-readable form
        video_codec = general_data.get('codecs_video', '')
        if video_codec:
            data['technical']['videoCodec'] = video_codec

        other_duration = general_data.get('other_duration', [])
        if len(other_duration) > 3:
            data['technical']['durationHuman'] = other_duration[3]

        with open(json_file, "w", encoding="utf-8-sig") as jsonFile:
            json.dump(data, jsonFile, indent=4)

    logging.info("Media information updated in all JSON files")


def get_nested_values(data, path):
    """Retrieve value from a nested dictionary using a path (dot-separated keys)."""
    keys = path.split('.')
    for key in keys[:-1]:
        data = data.get(key, {})
    return data.get(keys[-1], None), data, keys[-1]  # Return the value, parent dict, and last key


def update_nested_key(parent_data, last_key, new_value):
    """Update a value in a nested dictionary based on the last key in the path."""
    parent_data[last_key] = new_value


def update_key_in_json_files(source_directory, path):
    _, json_files = get_media_files(source_directory)

    if not json_files:
        logging.info("No JSON files found in the source directory")
        return

    new_value = input(f"Enter the new value for the key '{path}': ")

    for json_file in json_files:
        with open(json_file, "r", encoding="utf-8-sig") as jsonFile:
            data = json.load(jsonFile)

        old_value, parent_data, last_key = get_nested_values(data, path)
        if old_value is None:
            logging.warning(f"Key '{path}' not found in JSON file {json_file}")
            continue

        update_nested_key(parent_data, last_key, new_value)

        with open(json_file, "w", encoding="utf-8-sig") as jsonFile:
            json.dump(data, jsonFile, indent=4)

    logging.info(f"Key '{path}' updated in selected JSON files")


def extract_file_role(filename):
    # Extracting the part after the last underscore and before the extension
    parts = filename.rsplit('_', 1)
    if len(parts) > 1:
        role_with_extension = parts[-1]
        role = role_with_extension.split('.')[0]
        return role
    return ''


def update_json_checksums(source_directory):
    """Re-hash every JSON sidecar under data/ in manifest-md5.txt."""
    json_files = sorted(source_directory.glob('data/**/*.json'))
    changed = [json_file.relative_to(source_directory).as_posix() for json_file in json_files]
    if not bagit.update_manifest(source_directory, changed, logging.getLogger()):
        logging.error("Manifest file not found.")
        return
    logging.info("Updated JSON checksums in manifest-md5.txt")



def update_payload_oxum(source_directory):
    if not (source_directory / 'data').exists():
        logging.error("Data directory does not exist in the bag.")
        return
    if not bagit.update_payload_oxum(source_directory, logging.getLogger()):
        logging.error("bag-info.txt not found.")


def update_tagmanifest_checksums(source_directory):
    """Update checksums in tagmanifest-md5.txt for bag-info.txt and manifest-md5.txt."""
    if not bagit.update_tagmanifest(source_directory, logging.getLogger()):
        logging.error("Tagmanifest file not found.")


def main():
    log.setup()
    arguments = get_args()
    source_directory = Path(arguments.source)

    # Remove unwanted hidden files first
    remove_unwanted_files(source_directory)

    if arguments.mediainfo:
        process_media_files(source_directory)

    if arguments.key:
        update_key_in_json_files(source_directory, arguments.key)

    if arguments.checksum:
        update_json_checksums(source_directory)
        update_payload_oxum(source_directory)
        update_tagmanifest_checksums(source_directory) 
        

if __name__ == '__main__':
    main()
