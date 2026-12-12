#!/usr/bin/env python3

import os
import argparse
import subprocess

if __package__ in (None, ""):  # run as a plain file (python3 <script>.py): make ami_scripts importable
    import sys
    from pathlib import Path as _Path
    sys.path.insert(0, str(_Path(__file__).resolve().parents[1]))
from ami_scripts.common import ffmpeg

def convert_audio(file_path, output_format):
    if output_format == "mp3":
        output_file = f"{os.path.splitext(file_path)[0]}.mp3"
        command = [
            "ffmpeg",
            "-i", file_path,
            "-write_id3v1", "1",
            "-id3v2_version", "3",
            "-dither_method", "triangular",
            "-ar", "48000",
            "-qscale:a", "1",
            output_file
        ]
    else:
        output_file = f"{os.path.splitext(file_path)[0]}.mp4"
        command = [
            "ffmpeg",
            "-i", file_path,
            *ffmpeg.aac_service_copy_args(ffmpeg.probe_sample_rate(file_path)),
            output_file
        ]

    subprocess.run(command, check=True)

def process_directory(directory, output_format):
    for root, _, files in os.walk(directory):
        for file in sorted(files):
            if file.endswith((".wav", ".WAV", ".flac", ".WMA")):
                file_path = os.path.join(root, file)
                convert_audio(file_path, output_format)

def main():
    parser = argparse.ArgumentParser(description="Convert .wav or .flac files to .mp4 or .mp3 using ffmpeg.")
    parser.add_argument("-d", "--directory", required=True, help="Directory to process.")
    parser.add_argument("-f", "--format", choices=["mp4", "mp3"], default="mp4", help="Output format: mp4 (default) or mp3.")
    
    args = parser.parse_args()
    
    process_directory(args.directory, args.format)

if __name__ == "__main__":
    main()
