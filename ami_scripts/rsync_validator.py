#!/usr/bin/env python3

import os
import sys
import argparse
import subprocess
import hashlib
from pathlib import Path
import shutil

def calculate_checksum(file_path):
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(4096), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()

def files_under(root):
    """{relative path: Path} for every file under root."""
    root = Path(root)
    return {f.relative_to(root).as_posix(): f for f in root.rglob('*') if f.is_file()}


def compare_checksums(src_dir, copy_dir):
    """True if every source file has a copy at the same relative path with the same MD5."""
    src_files, copy_files = files_under(src_dir), files_under(copy_dir)
    for rel, src_file in src_files.items():
        copy_file = copy_files.get(rel)
        if copy_file is None or calculate_checksum(src_file) != calculate_checksum(copy_file):
            return False
    return True


def move_files(temp_dest_dir, dest_dir):
    for item in os.listdir(temp_dest_dir):
        source_item = os.path.join(temp_dest_dir, item)
        dest_item = os.path.join(dest_dir, item)
        if os.path.isdir(source_item):
            shutil.move(source_item, dest_item)  # Change from copytree to move
        else:
            shutil.move(source_item, dest_item)  # Change from copy2 to move
    shutil.rmtree(temp_dest_dir)


def main():
    parser = argparse.ArgumentParser(description="Safely copy files using rsync and verify the copied files.")
    parser.add_argument('-i', '--input', required=True, help="Source directory")
    parser.add_argument('-o', '--output', required=True, help="Destination directory")
    parser.add_argument('-c', '--checksum', action='store_true', help="Enable checksum comparison for file content")

    args = parser.parse_args()

    src_dir = args.input
    dest_dir = args.output

    # Create a temporary subdirectory within the destination directory
    temp_dest_dir = os.path.join(dest_dir, "temp_rsync")
    os.makedirs(temp_dest_dir, exist_ok=True)

    # Copy the entire source directory using rsync with -rtv flags
    rsync_command = f'rsync -rtv --recursive --progress "{src_dir}" "{temp_dest_dir}"'
    subprocess.run(rsync_command, shell=True, check=True)

    # Where rsync put the copy: with a trailing slash on the source, rsync copies its contents
    # straight into temp_rsync; without one, it copies the folder itself into temp_rsync/<name>.
    if src_dir.endswith(os.sep):
        copied_src_dir = temp_dest_dir
    else:
        copied_src_dir = os.path.join(temp_dest_dir, os.path.basename(src_dir))

    validation_passed = True

    # Check for differences using the 'diff' command
    print("Comparing source and temporary destination directories using 'diff' command...")
    diff_output = subprocess.run(['diff', '-r', src_dir, copied_src_dir], text=True, capture_output=True)

    if diff_output.returncode == 0:
        print("All files have been copied successfully and are identical.")
    else:
        print("Differences found between source and destination:")
        print(diff_output.stdout + diff_output.stderr)
        validation_passed = False

    src_files = files_under(src_dir)
    copied_files = files_under(copied_src_dir)

    # Check if the sizes of source and destination directories are the same
    src_size = sum(f.stat().st_size for f in src_files.values())
    temp_dest_size = sum(f.stat().st_size for f in copied_files.values())

    if src_size == temp_dest_size:
        print("Source and temporary destination directories are the same size.")
    else:
        print("Source and temporary destination directories have different sizes:")
        print(f"Source: {src_size}")
        print(f"Temporary Destination: {temp_dest_size}")
        validation_passed = False

    # Compare the number of files in source and temporary destination directories
    if len(src_files) == len(copied_files):
        print("Source and temporary destination directories have the same number of files.")
    else:
        print("Source and temporary destination directories have different number of files:")
        print(f"Source: {len(src_files)}")
        print(f"Temporary Destination: {len(copied_files)}")
        validation_passed = False

    # Compare checksums of files in source and temporary destination directories, if checksum comparison is enabled
    if args.checksum:
        if compare_checksums(src_dir, copied_src_dir):
            print("Checksum comparison: All files have matching checksums.")
        else:
            print("Checksum comparison: Some files have different checksums.")
            validation_passed = False

    # Only if every check passed, move the files from the temporary subdirectory to the destination
    if validation_passed:
        move_files(temp_dest_dir, dest_dir)
    else:
        print("Validation failed. Files will not be moved to the destination directory.")
        print(f"The copy has been left in {temp_dest_dir} for inspection.")
        sys.exit(1)


if __name__ == "__main__":
    main()
