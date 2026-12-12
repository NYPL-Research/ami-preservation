#!/usr/bin/env python3

import os
import json
import logging
import argparse
from pathlib import Path
from typing import List

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common import bagit

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def fix_sc_json_filename(data_dir: Path) -> List[str]:
    """
    Finds *_sc.json files and appends '_sc' to the technical.filename field if missing.
    
    Args:
        data_dir: Path to the bag's 'data' directory.
        
    Returns:
        List of modified JSON file paths.
    """
    modified_files = []

    for json_file in data_dir.rglob('*_sc.json'):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            technical = data.get("technical", {})
            current_filename = technical.get("filename", "")

            # Check if filename exists and doesn't already have the _sc suffix
            if current_filename and not current_filename.endswith("_sc"):
                technical["filename"] = f"{current_filename}_sc"
                
                # Write updated JSON back to file
                with open(json_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=4, ensure_ascii=False)
                    f.write('\n') # Ensure newline at EOF

                modified_files.append(str(json_file))
                logger.info(f"Fixed filename in: {json_file.name}")

        except Exception as e:
            logger.error(f"Failed to process {json_file}: {e}")
            continue

    return modified_files

def process_bag(bag_path: Path) -> None:
    """Orchestrate the processing of a single BagIt bag."""
    logger.info(f"--- Processing Bag: {bag_path.name} ---")
    data_dir = bag_path / 'data'
    
    if not data_dir.exists():
        logger.warning(f"No 'data' directory found in {bag_path}. Skipping.")
        return

    try:
        # Step 1: Fix the JSON files
        modified_absolute_paths = fix_sc_json_filename(data_dir)

        if not modified_absolute_paths:
            logger.info("No files needed updating.")
            return

        # Step 2: Convert to relative paths for BagIt manifest matching
        rel_modified = [
            os.path.relpath(path, start=bag_path).replace('\\', '/')
            for path in modified_absolute_paths
        ]

        # Step 3: Update all standard BagIt manifests
        bagit.update_bag(bag_path, rel_modified, logger)
        
        logger.info(f"Successfully finished processing {bag_path.name}\n")

    except Exception as e:
        logger.error(f"Failed during bag processing for {bag_path}: {e}")

def main():
    parser = argparse.ArgumentParser(description="Fix missing '_sc' suffix in JSON sidecars and update BagIt manifests.")
    
    # Updated to require the -i / --input flag
    parser.add_argument(
        "-i", "--input", 
        dest="target_path", 
        type=Path, 
        required=True, 
        help="Path to a single BagIt bag or a directory containing multiple bags."
    )
    
    args = parser.parse_args()
    target = args.target_path

    if not target.exists():
        logger.error(f"Input path does not exist: {target}")
        return

    # Check if the target itself is a single bag
    if (target / "bagit.txt").exists():
        process_bag(target)
    else:
        # Assume it's a parent directory containing multiple bags
        logger.info(f"Searching for bags in directory: {target}")
        bags_found = 0
        for sub_dir in target.iterdir():
            if sub_dir.is_dir() and (sub_dir / "bagit.txt").exists():
                bags_found += 1
                process_bag(sub_dir)
        
        if bags_found == 0:
            logger.warning(f"No valid BagIt bags found in {target}. Make sure bags contain a 'bagit.txt' file.")

if __name__ == "__main__":
    main()