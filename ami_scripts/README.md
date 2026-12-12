# AMI Production Scripts

Scripts NYPL's Audio and Moving Image (AMI) preservation team uses to process, package, check,
and report on digitized audio, video, and film. They turn preservation masters into service copies,
build and validate BagIt packages and JSON metadata, talk to our FileMaker databases, move files
to and from AWS, and keep Trello boards and reports up to date.

> This README was drafted with AI assistance and reviewed by Digital Imaging staff. If you find
> something that does not match how a script behaves, please open an issue or fix it here.

## Contents

- [Getting started](#getting-started)
- [Conventions](#conventions)
- [Shared settings and recipes (`common/`)](#shared-settings-and-recipes-common)
- [Testing changes](#testing-changes)
- [Video](#video)
  - [video_processing.py](#video_processingpy)
  - [film_processing.py](#film_processingpy)
  - [remake_servicecopy_bags.py](#remake_servicecopy_bagspy)
  - [hflip_film_packages.py](#hflip_film_packagespy)
  - [cover_video_lines.py](#cover_video_linespy)
  - [make_anamorphic_scs.py](#make_anamorphic_scspy)
  - [prepend_title_cards.py](#prepend_title_cardspy)
  - [trim_and_transcode.py](#trim_and_transcodepy)
  - [trim_colorbars.py](#trim_colorbarspy)
  - [transcode_prores.py](#transcode_prorespy)
  - [mkv_concatenator.py](#mkv_concatenatorpy)
  - [mkv_conformance_checker.py](#mkv_conformance_checkerpy)
  - [rawcooked_check_mkv.py](#rawcooked_check_mkvpy)
  - [qc_scope_visualizer.py](#qc_scope_visualizerpy)
  - [generate_test_media.py](#generate_test_mediapy)
- [Optical discs and ISO images](#optical-discs-and-iso-images)
  - [dvd_iso_rip.py](#dvd_iso_rippy)
  - [iso_checker.py](#iso_checkerpy)
  - [iso_scanner.py](#iso_scannerpy)
  - [iso_transcoder_cat_mkvmerge.py](#iso_transcoder_cat_mkvmergepy)
  - [iso_transcoder_makemkv.py](#iso_transcoder_makemkvpy)
  - [ocr_subs.py](#ocr_subspy)
  - [video_to_dvd_iso.py](#video_to_dvd_isopy)
- [Audio](#audio)
  - [audio_processing.py](#audio_processingpy)
  - [audio_processing_parallel.py](#audio_processing_parallelpy)
  - [audio_concat_and_bag.py](#audio_concat_and_bagpy)
  - [audio_to_mp4_converter.py](#audio_to_mp4_converterpy)
  - [audio_duration_diff.py](#audio_duration_diffpy)
  - [classify_audio.py](#classify_audiopy)
  - [librosa_trim_loudnorm.py](#librosa_trim_loudnormpy)
  - [sox_trim_loudnorm.py](#sox_trim_loudnormpy)
  - [qc_audio.py](#qc_audiopy)
  - [cd_processing.py](#cd_processingpy)
- [Bags, JSON metadata, and quality control](#bags-json-metadata-and-quality-control)
  - [create_object_bags.py](#create_object_bagspy)
  - [unbag_objects.py](#unbag_objectspy)
  - [validate_ami_bags.py](#validate_ami_bagspy)
  - [json_validator.py](#json_validatorpy)
  - [json_updater.py](#json_updaterpy)
  - [json_to_csv.py](#json_to_csvpy)
  - [fix_sc_sidecars.py](#fix_sc_sidecarspy)
  - [create_media_json.py](#create_media_jsonpy)
  - [mediainfo_extractor.py](#mediainfo_extractorpy)
  - [mediaconch_checker.py](#mediaconch_checkerpy)
  - [mediaconch_policy_comparison.py](#mediaconch_policy_comparisonpy)
  - [mediaconch_policy_rule_updater.py](#mediaconch_policy_rule_updaterpy)
  - [rsync_and_organize_json.py](#rsync_and_organize_jsonpy)
  - [rsync_validator.py](#rsync_validatorpy)
- [FileMaker and SPEC](#filemaker-and-spec)
  - [check_fm_media_records.py](#check_fm_media_recordspy)
  - [duplicate_filemaker_records.py](#duplicate_filemaker_recordspy)
  - [filemaker_to_json_validator.py](#filemaker_to_json_validatorpy)
  - [fetch_and_export_fm_data.py](#fetch_and_export_fm_datapy)
  - [fetch_spec_data.py](#fetch_spec_datapy)
  - [ami_record_exporter_and_analyzer.py](#ami_record_exporter_and_analyzerpy)
  - [ami_single_collection_processor.py](#ami_single_collection_processorpy)
  - [clean_spec_csv_to_excel.py](#clean_spec_csv_to_excelpy)
  - [spec_csv_summary_to_excel.py](#spec_csv_summary_to_excelpy)
  - [extract_ami_metadata.py](#extract_ami_metadatapy)
  - [update_vendor_collection_titles.py](#update_vendor_collection_titlespy)
  - [scsb_batch_availability.py](#scsb_batch_availabilitypy)
  - [test_jdbc.py](#test_jdbcpy)
- [Storage and transfer (AWS, Preservica, repository)](#storage-and-transfer-aws-preservica-repository)
  - [copy_to_s3.py](#copy_to_s3py)
  - [copy_from_s3.py](#copy_from_s3py)
  - [export_s3_to_csv.py](#export_s3_to_csvpy)
  - [compare_aws_eavie.py](#compare_aws_eaviepy)
  - [aws_auth.py](#aws_authpy)
  - [prsv_download.py](#prsv_downloadpy)
  - [prsv_list_ids.py](#prsv_list_idspy)
  - [copy_repo_file.py](#copy_repo_filepy)
  - [ami_file_sync.py](#ami_file_syncpy)
  - [migrated_media_file_checker.py](#migrated_media_file_checkerpy)
  - [analyze_files.py](#analyze_filespy)
- [Trello](#trello)
  - [trello_card_creator.py](#trello_card_creatorpy)
  - [trello_engineer_notifier.py](#trello_engineer_notifierpy)
  - [trello_list_ids.py](#trello_list_idspy)
  - [trello_mdr_aggregator.py](#trello_mdr_aggregatorpy)
  - [trello_qcqueue_mover.py](#trello_qcqueue_moverpy)
- [Reports](#reports)
  - [ami_collections_digitization_reporter.py](#ami_collections_digitization_reporterpy)
  - [digitization_performance_tracker.py](#digitization_performance_trackerpy)
  - [append_eoy_report_intro.py](#append_eoy_report_intropy)
  - [media_metrics_aggregator.py](#media_metrics_aggregatorpy)
  - [migration_status_reporter.py](#migration_status_reporterpy)
  - [markdown_linter.py](#markdown_linterpy)

## Getting started

### Install

Install the system tools first (see the [repository README](../README.md) and
[`install_amip.sh`](install_amip.sh)), then install the scripts:

```bash
python3 -m pip install -v git+https://github.com/NYPL-Research/ami-preservation
pyenv rehash        # if you use pyenv; otherwise open a new terminal window
```

This installs every script as a command with the same name, so you can run it from any folder:

```bash
video_processing -i /Volumes/DRIVE/batch
validate_ami_bags --help
```

A few utilities are not installed as commands (`audio_processing_parallel`, `aws_auth`,
`copy_repo_file`, `test_jdbc`). Run those, or any script from a checkout of this repository,
with `python3 ami_scripts/<script>.py`.

After pulling new changes, run the `pip install` line again to update the installed commands.

### Settings (environment variables)

Scripts that use FileMaker, Trello, SCSB, or the NYPL Platform read their server names and
credentials from environment variables in your `~/.zshrc`. The full list, and how to set them,
is in [Configuring Environmental Variables](../docs/pages/resources/computer-setup/configuring-env-variables.md).
In short:

| Variables | Used for |
|---|---|
| `FM_SERVER`, `FM_DEV_SERVER` | The FileMaker servers (scripts with `--dev-server` use the dev server) |
| `AMI_DATABASE`, `AMI_DATABASE_USERNAME`, `AMI_DATABASE_PASSWORD` | The AMI production database |
| `SPEC_DATABASE`, `SPEC_LAYOUT`, `SPEC_DATABASE_USERNAME`, `SPEC_DATABASE_PASSWORD` | SPEC, the collection management system (the older `FM_DATABASE`, `FM_LAYOUT`, `FM_DATABASE_USERNAME`, `FM_DATABASE_PASSWORD` names still work) |
| `TRELLO_API_KEY`, `TRELLO_TOKEN`, and list IDs | Trello scripts |

AWS scripts use your AWS SSO profile (`aws sso login --profile <name>`).

## Conventions

* **`-i` / `--input`** is what a script reads: a file, a folder, or (where noted) either.
* **`-o` / `--output`** is where it writes: a file or a folder.
* Scripts that take two different inputs name them instead (for example
  `migrated_media_file_checker --files … --spec …`).
* **`--dev-server`** points FileMaker scripts at `FM_DEV_SERVER` instead of `FM_SERVER`.
* Every script has `-h` / `--help`, which lists its options. If this README and `--help`
  disagree, `--help` is right.
* Log lines look like `2026-12-12 10:15:02 - INFO - message`.

## Shared settings and recipes (`common/`)

Recipes and settings that several scripts share live in one place, so a change there applies
everywhere:

| File | What it holds |
|---|---|
| [`common/ffmpeg.py`](common/ffmpeg.py) | The service-copy recipe: H.264 (CRF 21, yuv420p, faststart), deinterlacing (`idet,bwdif=1`), AAC 320 kb/s audio, and the audio-only service-copy rule (48 kHz if the source is 96 kHz or higher, otherwise the source rate). |
| [`common/bagit.py`](common/bagit.py) | Updating an existing bag after files change: manifest, Payload-Oxum, tagmanifest. |
| [`common/filemaker.py`](common/filemaker.py) | FileMaker connections, the AMI and SPEC environment variables, and `--dev-server`. |
| [`common/colorbars.py`](common/colorbars.py) | Color-bar detection used by `video_processing --trim-colorbars` and `trim_colorbars`. |
| [`common/log.py`](common/log.py) | The log line format. |
| [`common/trello.py`](common/trello.py), [`common/aws.py`](common/aws.py) | Trello credentials and card creation; the AWS SSO check and service-copy bucket name. |

For example, to change how every MP4 service copy is encoded, edit `common/ffmpeg.py` only.

## Testing changes

`tests/characterization/` records exactly what every script does (commands it runs, files it
writes, messages it prints) using small generated test media and fake versions of FileMaker,
AWS, Trello, and the other services. After changing a script, run:

```bash
python3 tests/characterization/run.py check
python3 tests/characterization/run_inprocess.py check
```

Any difference is listed; re-record a snapshot only after confirming the change is intended.
See [tests/characterization/README.md](../tests/characterization/README.md).

> **Do not test scripts against live systems.** Some scripts act as soon as they start, with
> no prompt: the Trello scripts move or create cards, `dvd_iso_rip` operates the disc drive,
> and the FileMaker and AWS scripts read and write real records and buckets. Use the test
> harness instead.

## Video

### video_processing.py

Command: `video_processing` · Needs: ffmpeg, mediainfo (pymediainfo, for `-o`), dvpackager from dvrescue (for DV), ltcdump (for `-p auto`), openai-whisper (for `-t`), numpy · Settings: none

Processes a folder of newly digitized video into the standard package layout. It rewraps DV (with dvpackager) and HDV `.m2t` files to MKV, makes an FFV1/FLAC Preservation Master MKV from each `.mov` (v210) file, makes an H.264/AAC MP4 Service Copy from each MKV, DV and MOV, writes a `.framemd5` for each MKV, removes `_ffv1` from file names, and sorts files into `PreservationMasters` (MKV, framemd5, VTT), `ServiceCopies` (MP4) and `V210` (the source MOV). Multi-part MKVs named `*_partN.mkv` are renamed (a single part loses `_partN`; several parts become `...f01r01_pm.mkv`, `...f01r02_pm.mkv`, and so on). Standard-definition Service Copies are deinterlaced; 720x486 sources are cropped to 720x480.

The script changes the input folder in place: it deletes every hidden (dot) file anywhere under it, deletes `.log` and `.xml` files at the top level, moves `.xml.gz` files into `PreservationMasters`, and moves original `.dv` and `.m2t` files into `ProcessedDV` and `ProcessedHDV`. Optionally it transcribes the Preservation Masters with Whisper and writes a MediaInfo CSV of the finished folder.

```bash
video_processing -i /path/to/batch -o /path/to/mediainfo.csv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder of video files to process. |
| `-t`, `--transcribe` | Transcribe the audio of the MKV files with Whisper. Subtitle files are written next to each MKV. |
| `-o`, `--output` | Path for a MediaInfo CSV of the processed files. If omitted, no CSV is made. |
| `-m`, `--model` | Whisper model: `tiny`, `base`, `small`, `medium` or `large`. Default: `medium`. |
| `-f`, `--format` | Transcript format: `vtt`, `srt`, `txt` or `json`. Default: `vtt`. |
| `-p`, `--audio-pan` | Service Copy audio panning: `left` or `right` (copy that channel to both sides), `center` (mix both channels to both sides), `auto` (detect silent channels and LTC timecode, and pan or drop accordingly), or `none`. Default: `none`. |
| `--force-16x9` | For SD sources (720x486 or 720x576), set the Service Copy display aspect ratio to 16:9 (anamorphic). |
| `--trim-colorbars` | Detect color bars and tone at the head of each file and leave them out of the Service Copy. The Preservation Master is not trimmed. |

Notes:
- The MediaInfo CSV takes the drive ID from the third part of each file path (for example `/Volumes/<drive>/...`), so run it on files on a mounted drive.

### film_processing.py

Command: `film_processing` · Needs: rawcooked, ffmpeg, flac, mediainfo (pymediainfo, for `-o`) · Settings: none

Processes motion picture film digitization output. The input is a folder of object folders, each with a `PreservationMasters` folder (and usually a `Mezzanines` folder). For each object folder it does one of the following:

- **DPX scan:** packs the DPX sequence in `PreservationMasters` into an FFV1 MKV with RAWcooked. On success, the MKV is moved into `PreservationMasters`, the DPX files are moved to a `TO_DELETE/<object folder>` folder next to the object folder, and **everything else left in `PreservationMasters` is deleted**. An H.264 MP4 Service Copy is then made from the Mezzanine MOV.
- **Full coat mag audio (WAV):** converts the WAV to FLAC (verified), **deletes the WAV**, copies the FLAC to `EditMasters` with `_pm` changed to `_em`, and makes an AAC MP4 Service Copy.
- **Direct-scanned FLAC:** copies it to `EditMasters` and makes an AAC MP4 Service Copy.
- **Direct-scanned MKV:** makes an MP4 Service Copy from the Mezzanine MOV.

It also deletes hidden (dot) files in each object folder. With `-o`, it writes a MediaInfo CSV of all media files under the input folder.

```bash
film_processing -i /path/to/film_batch -o /path/to/mediainfo.csv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing the object folders. |
| `-o`, `--output` | Path for a MediaInfo CSV of the media files. If omitted, no CSV is made. |

Notes:
- Review and empty the `TO_DELETE` folder yourself once the RAWcooked MKVs are confirmed.
- The MediaInfo CSV takes the drive ID from the third part of each file path (for example `/Volumes/<drive>/...`).

### remake_servicecopy_bags.py

Command: `remake_servicecopy_bags` · Needs: ffmpeg, mediainfo (pymediainfo), ltcdump (for `-p auto`) · Settings: none

Remakes the MP4 Service Copies inside existing BagIt bags. For every bag directly inside the input folder, each `*_sc.mp4` in `data/ServiceCopies` is re-encoded, either from its matching `_pm.mkv` Preservation Master (default) or from the existing Service Copy itself. With `--source sc`, the new Service Copy is set to a 16:9 display aspect ratio, which is used to fix anamorphic material. The script then updates `dateCreated` and `fileSize` in the `_sc.json` sidecars and updates the bag's manifests and `bag-info.txt` for the changed files.

The existing Service Copy files are **overwritten** (a new file is written to a temporary name, the old one is deleted and the new one renamed into its place).

```bash
remake_servicecopy_bags -i /path/to/bags --source pm -p auto
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing the BagIt bags. |
| `--source` | Source for re-encoding: `pm` (Preservation Master) or `sc` (existing Service Copy, set to 16:9). Default: `pm`. |
| `-p`, `--audio-pan` | Audio panning: `none`, `left`, `right`, `center` or `auto` (also detects LTC timecode and drops or replaces that channel). Default: `none`. |
| `-v`, `--verbose` | Show detailed debug logging, including the ffmpeg commands. |

Notes:
- Known issue: `-p auto` can hang.
- In the current code, `left`, `right` and `center` all behave the same way: each channel's volume is measured and a silent channel is replaced with the other one. Only `auto` adds LTC detection.

### hflip_film_packages.py

Command: `hflip_film_packages` · Needs: ffmpeg, mediainfo (pymediainfo), bagit.py · Settings: none

Fixes film bags that were scanned with the wrong horizontal orientation. For every BagIt bag directly inside the input folder, it horizontally flips the Mezzanine (`*mz.mov`, re-encoded to ProRes HQ) and Service Copy (`*sc.mp4`, re-encoded to H.264) files, replacing the originals. Preservation Master files are not touched. It then updates every JSON file in the bag: `dateCreated` and `fileSize` are refreshed, and a note about the flip is added to `source.notes.physicalConditionDigitizationNotes`.

Finally the bag is taken apart and remade: the BagIt tag files are deleted, the payload folders are moved out of `data`, and `bagit.py --md5` re-bags the whole folder (every file is re-hashed, which can take a long time for large bags).

```bash
hflip_film_packages -i /path/to/bags
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing the BagIt bags. |

Notes:
- Flipped copies are written to temporary files first. Only if every flip in a bag succeeds are the originals replaced, the JSON updated and the bag remade. If any flip fails, the bag is left exactly as it was, the error is shown, and the script exits with status 1.
- The flip note is added to every JSON in the bag, including the Preservation Master JSON.

### cover_video_lines.py

Command: `cover_video_lines` · Needs: ffmpeg (ffplay for `-p`) · Settings: none

Covers a number of lines at the top and/or bottom of the picture with black, for example to hide head-switching noise. You can preview the result in ffplay or save a new H.264/AAC MP4 (deinterlaced, standard Service Copy settings). Saved files are written next to the source as `<name>_processed.mp4`; the source is not changed. A folder input processes all `.mp4`, `.mov`, `.avi` and `.mkv` files in it.

```bash
cover_video_lines -i /path/to/video.mkv -b 8 -p
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** A video file, or a folder of video files. |
| `-t`, `--top` | Number of lines to cover at the top. Default: 0. |
| `-b`, `--bottom` | Number of lines to cover at the bottom. Default: 0. |
| `-p`, `--preview` | Preview the result in ffplay without saving. |
| `-s`, `--save` | Save the processed video. |

Notes:
- You must give either `-p` or `-s`; otherwise the script stops without doing anything.
- Saving requires the source to have an audio stream.

### make_anamorphic_scs.py

Command: `make_anamorphic_scs` · Needs: ffmpeg · Settings: none

Makes 16:9 (anamorphic) H.264/AAC MP4 Service Copies from MKV files, using the standard Service Copy settings (deinterlaced, display aspect ratio set to 16:9). Input can be one MKV or a folder of MKVs. Output files are named `<input name>_sc.mp4` and written to the output folder, or next to the source if no output folder is given.

```bash
make_anamorphic_scs -i /path/to/PreservationMasters -o /path/to/ServiceCopies
```

| Option | What it does |
|---|---|
| `-i`, `--input` | An MKV file, or a folder of MKV files. |
| `-o`, `--output` | Folder for the new MP4 files. If omitted, they are written next to the sources. |

Notes:
- The output name keeps the full input name, so `myd_123456_v01_pm.mkv` becomes `myd_123456_v01_pm_sc.mp4`. Rename as needed.
- Sources must have an audio stream.

### prepend_title_cards.py

Command: `prepend_title_cards` · Needs: ffmpeg · Settings: none

Adds NYPL title cards to the start of a video, with fades, for access or exhibition copies. The cards are chosen from the file name prefix: `scb`/`scd` get the NYPL and Schomburg cards, `myd`/`myt`/`mym`/`myh` get the NYPL and LPA cards, and all others get the NYPL card only. Each card is shown for 5.5 seconds with silent audio. The cards are scaled or pillarboxed to match 1920x1080, NTSC widescreen and PAL widescreen sources.

The result is written next to the source as `<name>_with_title.mp4` (H.264/AAC) or `<name>_with_title.mov` (ProRes HQ with 24-bit PCM audio), matching the source extension. An existing output file of the same name is overwritten. A folder input processes all `.mp4` and `.mov` files in it.

```bash
prepend_title_cards -i /path/to/myd_123456_v01_sc.mp4 -a
```

| Option | What it does |
|---|---|
| `-i`, `--input` | A video file, or a folder of MP4/MOV files. |
| `-a`, `--asset` | Burn in the asset ID (the six-digit number from the file name) at top left and a running timecode at the bottom. |

Notes:
- The title card images are read from the `title_cards` folder at the top of the repository.
- `-a` uses the macOS Helvetica system font.

### trim_and_transcode.py

Command: `trim_and_transcode` · Needs: ffmpeg · Settings: none

Cuts a clip from a media file between two timestamps and transcodes it, adding a 2-second fade in and fade out to picture and sound. Output is either ProRes HQ MOV with 24-bit PCM audio or an H.264/AAC MP4 using the standard Service Copy settings (deinterlaced). With `--HD`, SD video is converted to HD color, scaled to 1440x1080 and pillarboxed to 1920x1080. The output is named `<name>_trim.mov` or `<name>_trim.mp4` in the output folder, overwriting any existing file of that name.

```bash
trim_and_transcode -i /path/to/myd_123456_v01_pm.mkv -o /path/to/clips -t 00:01:30 00:03:00 --mp4
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Input media file. |
| `-o`, `--output` | **Required.** Output folder (created if needed). |
| `-t`, `--timestamp` | **Required.** Start and end times, as two values in HH:MM:SS. |
| `--HD` | Up-res and pillarbox to 1080p (scale to 1440x1080, pad to 1920x1080). |
| `--prores` | Produce a ProRes HQ `.mov` with PCM 24-bit audio. Use this or `--mp4` (one is required). |
| `--mp4` | Produce an H.264 MP4 with AAC audio at 320 kb/s. Use this or `--prores` (one is required). |

Notes:
- The source must have an audio stream.

### trim_colorbars.py

Command: `trim_colorbars` · Needs: ffmpeg, ffprobe, numpy · Settings: none

Detects color bars (and 1 kHz tone) at the head of video files and writes a trimmed copy that starts where the program content begins. Supported inputs include MKV, MOV, MP4, MXF, AVI and M4V; a folder input processes every supported file in it. The source file is never changed: the trimmed copy is named `<name>_trimmed.<ext>` and written to the output folder, or next to the source. Files with no detected bars are skipped.

By default the trim is a fast stream copy; for H.264 and other long-GOP codecs the cut is moved to the first keyframe after the end of the bars. `--exact-trim` re-encodes the video for a frame-accurate cut (FFV1 stays FFV1, ProRes stays ProRes, H.264 is re-encoded to H.264). Timecode tracks and data streams are dropped from the trimmed file.

```bash
trim_colorbars -i /path/to/files -o /path/to/trimmed --dry-run
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** A video file, or a folder of video files. |
| `--output`, `-o` | Folder for the trimmed files. If omitted, they are written next to the sources. |
| `--exact-trim` | Re-encode the video for an exact cut instead of stream-copying. |
| `--dry-run`, `-n` | Detect bars and report the trims without writing any files. |
| `--verbose`, `-v` | Show detailed debug logging. |
| `--max-head-scan` | Maximum seconds to search for the end of head bars. Default: 300.0. |
| `--min-bar-duration` | Minimum seconds of bars needed before trimming. Default: 1.0. |
| `--trim-padding` | Extra seconds to trim after the detected end of bars. Default: 0.0. |

Notes:
- Known issue: `--max-head-scan` currently has no effect.
- Use `--dry-run` first to check the detected trim points.

### transcode_prores.py

Command: `transcode_prores` · Needs: ffmpeg · Settings: none

Transcodes MKV, MOV and MP4 files to ProRes HQ MOV with 24-bit, 48 kHz PCM audio, for example for editing or exhibition. A folder input is searched recursively (files with `_prores` in the name are skipped). Outputs go to the output folder as `<name>_prores.mov`, or `<name>_HD_prores.mov` with `--hd`; a trailing `_pm` is removed from the name. Existing output files are not overwritten (that file is reported as failed and skipped).

```bash
transcode_prores -i /path/to/PreservationMasters -o /path/to/prores --hd
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Input file or folder. |
| `-o`, `--output` | **Required.** Folder for the ProRes files (created if needed). |
| `--hd` | Upscale SD to 1080p HD: deinterlace, convert to HD color, scale to 1440x1080 and pillarbox to 1920x1080. |

### mkv_concatenator.py

Command: `mkv_concatenator` · Needs: ffmpeg · Settings: none

Joins all MKV files in a folder, in file name order, into one MKV using ffmpeg's concat demuxer. Streams are copied, not re-encoded, so the files must share the same codecs and settings.

```bash
mkv_concatenator -i /path/to/parts -o /path/to/joined.mkv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing the source MKV files. |
| `-o`, `--output` | **Required.** Path of the output file, including the file name (should end in `.mkv`). Its folder must already exist. |

### mkv_conformance_checker.py

Command: `mkv_conformance_checker` · Needs: mediaconch · Settings: none

Checks every MKV under one or more folders (recursively) with MediaConch's default conformance checks and prints a pass/fail line per file, labeled with the six-digit ID from the file name. It ends with a summary: passing IDs, failing files with their errors (largest file first), and size totals for the failed files. It does not change any files or write a report file.

```bash
mkv_conformance_checker -i /Volumes/drive1/batch /Volumes/drive2/batch
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** One or more folders to check. |

### rawcooked_check_mkv.py

Command: `rawcooked_check_mkv` · Needs: rawcooked · Settings: none

Spot-checks RAWcooked MKVs (for example film scans) by running `rawcooked --check` on a random sample of the MKV files found under a folder. It prints RAWcooked's output for each file and a count of files with and without issues. Files are not changed.

```bash
rawcooked_check_mkv -i /path/to/batch -p 25
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder to search (recursively) for MKV files. |
| `-p`, `--percentage` | Percentage of MKV files to check (at least one file is always checked). Default: 10. |

### qc_scope_visualizer.py

Command: `qc_scope_visualizer` · Needs: mpv, ffprobe · Settings: none

Plays a media file in mpv with QC scopes for visual review. For video with audio it shows the picture (with out-of-range pixels highlighted), a waveform monitor, and an audio vectorscope and level meter for each audio stream. For video without audio it shows the picture and waveform. For audio-only files (or with `--treat-video-as-audio`) it shows a vectorscope, an EBU R128 loudness meter, a spectrogram and a level meter. Files are not changed.

```bash
qc_scope_visualizer -i /path/to/myd_123456_v01_pm.mkv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Path to the media file. |
| `--showspectrum-stop` | Upper frequency limit, in Hz, for the spectrogram. Default: 20000. |
| `--treat-video-as-audio` | Show a video file that has audio with the audio-only scopes. |

### generate_test_media.py

Command: `generate_test_media` · Needs: ffmpeg, rawcooked · Settings: none

Creates a set of short synthetic test files for trying out workflows and scripts. It makes a `test_media` folder inside the destination and fills it with test-pattern video and tone audio in the formats the department handles, including v210 MOV, FFV1/PCM MKV (one and two stereo tracks), DV, ProRes HQ, H.264/AAC MP4, 96 kHz WAV and FLAC, and 2K and 4K DPX sequences packed into MKV with RAWcooked (with silent or sine audio). With `-r pal`, video files are PAL and named with a `pal_` prefix.

```bash
generate_test_media -o /path/to/destination -r ntsc
```

| Option | What it does |
|---|---|
| `-o`, `--output` | **Required.** Destination folder; files are written to a `test_media` folder inside it. |
| `-r`, `--region` | Video standard: `ntsc` or `pal`. Default: `ntsc`. |

## Optical discs and ISO images

### dvd_iso_rip.py

Command: `dvd_iso_rip` · Needs: ddrescue, macOS (drutil, diskutil), colorama · Settings: none

Interactive tool for making ISO images of DVDs with ddrescue on a Mac with an external disc drive. It takes no options. It opens the drive tray, asks for a destination folder, then loops: you insert a disc and press Enter, the script closes the tray, quits DVD Player if it opened, finds the drive, unmounts it, asks for a file name, and runs ddrescue (2048-byte blocks, up to 4 retry passes). It writes `<name>.iso` and a ddrescue map file `<name>.log` to the destination, then remounts and ejects the disc. At the end it prints how many discs succeeded and failed.

```bash
dvd_iso_rip
```

This script has no options.

Notes:
- The drive is found by looking for the first "external, physical" disk in `diskutil list`. Disconnect other external drives first so the wrong disk is not picked.
- If unmounting the disc fails, the script exits.

### iso_checker.py

Command: `iso_checker` · Needs: isolyzer (Python package), colorama · Settings: none

Checks ISO disc images with Isolyzer. It finds every `.iso` under a folder (recursively), lists the file systems found in each (for example ISO 9660, UDF), and checks whether the image is smaller than the size its file system declares (a sign of an incomplete rip). It prints a summary of images with expected and unexpected sizes, the files that failed, and a count of file system types. Files are not changed.

```bash
iso_checker -i /path/to/isos
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing `.iso` files. |

### iso_scanner.py

Command: `iso_scanner` · Needs: 7z (p7zip), pycdlib · Settings: none

A more detailed QC and identification tool for ISO disc images. For each image it checks the file size against the expected size (including sector alignment and tail padding), reads file system metadata (title, creating software, volume IDs), lists the contents, guesses the disc type (for example DVD-Video), checks the DVD-Video structure (VIDEO_TS files and IFO/BUP pairs), flags images that need manual review, and estimates how likely MakeMKV is to fail, with a suggested access route. Results are printed to the screen and, optionally, written to a CSV. Files are not changed.

```bash
iso_scanner -i /path/to/isos --csv /path/to/iso_report.csv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** A single `.iso` file, or a folder searched recursively for `.iso` files. |
| `--csv` | Path for a CSV report. |

### iso_transcoder_cat_mkvmerge.py

Command: `iso_transcoder_cat_mkvmerge` · Needs: ffmpeg, mkvmerge, macOS (hdiutil), colorama · Settings: none

Makes H.264/AAC MP4 Service Copies from DVD ISO images by mounting each image and joining its VOB files directly (an alternative to `iso_transcoder_makemkv`). For each `.iso` in the input folder it mounts the image with `hdiutil`, joins the VOBs of each title set with `cat` (falling back to `mkvmerge` if that fails), and transcodes the result with the standard Service Copy settings (deinterlaced). One title set gives `<name>_sc.mp4`; several give `<name>f01r01_sc.mp4`, `<name>f01r02_sc.mp4`, and so on (`_pm` is removed from the ISO name). At the end it reports which ISOs produced MP4s. The ISO files are not changed.

```bash
iso_transcoder_cat_mkvmerge -i /path/to/isos -o /path/to/ServiceCopies
```

| Option | What it does |
|---|---|
| `-i`, `--input` | Folder containing the `.iso` files. Not marked required in the help, but the script does not work without it. |
| `-o`, `--output` | Folder for the MP4 files (created if needed). Default: the input folder. |
| `-s`, `--split` | Make a separate MP4 for each VOB instead of joining them. |
| `-f`, `--force-concat` | Join all VOBs from all title sets into a single MP4. |

Notes:
- Known issue: `-s`/`--split` does not work currently.
- Images are mounted under `~/iso_mounts`, and that folder is deleted after each image is unmounted.
- If mounting fails, the summary suggests running with sudo.

### iso_transcoder_makemkv.py

Command: `iso_transcoder_makemkv` · Needs: makemkvcon, ffmpeg, mkvmerge, mkvextract, vobsub-to-srt, subtile-ocr (with Tesseract), mediainfo (pymediainfo), colorama · Settings: none

The main DVD ISO workflow. For each `.iso` in the input folder, MakeMKV extracts the titles to temporary MKV files. For each MKV, bitmap (VobSub) subtitle tracks are extracted and converted to `.srt` text by OCR (vobsub-to-srt, with subtile-ocr as fallback and for non-Latin languages), and the video is transcoded to an H.264/AAC MP4 Service Copy (deinterlaced, keeping the disc's display aspect ratio). One title gives `<name>_sc.mp4`; several give `<name>f01r01_sc.mp4`, `<name>f01r02_sc.mp4`, and so on (`_pm` is removed from the ISO name). Subtitle files are named after the MP4 with a language code (for example `<name>_sc_eng.srt`). If OCR output looks unreliable, it is kept as `..._und_ocr_failed.srt` together with the extracted `.idx`/`.sub` files.

Afterward it reports which ISOs produced MP4s and classifies the MP4s by resolution, aspect ratio and frame rate, listing any outliers. Finally it organizes the output folder: **the source ISO files are moved from the input folder** into `<output>/PreservationMasters`, and all `*_sc*` files in the output folder are moved into `<output>/ServiceCopies`.

```bash
iso_transcoder_makemkv -i /path/to/isos -o /path/to/output
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing the `.iso` files (not a single file). |
| `-o`, `--output` | **Required.** Output folder for the MP4 and subtitle files (created if needed). |
| `-f`, `--force` | Join all MKVs from a disc into one before transcoding. |
| `--extract-subs-only` | Extract the bitmap subtitle tracks only (`.idx`/`.sub`); no OCR and no MP4. |
| `--srt-only` | Extract and OCR the subtitle tracks only; no MP4. |

Notes:
- Known issue: `-f`/`--force` crashes currently.
- `--extract-subs-only` and `--srt-only` cannot be used together.
- The ISOs are moved into `PreservationMasters` in every mode, including the subtitle-only modes.
- The `.srt` files are separate sidecar files; subtitles are not embedded in the MP4.

### ocr_subs.py

Command: `ocr_subs` · Needs: mkvmerge, mkvextract, vobsub-to-srt · Settings: none

Converts bitmap (VobSub) DVD subtitle tracks in MKV files to `.srt` text files by OCR, using vobsub-to-srt, which uses Apple's Vision text recognition on macOS. Each subtitle track becomes `<name>_<language>.srt` next to the MKV (`_pm` is removed from the name; a number is added if the file already exists). MKVs with no VobSub tracks are skipped. The MKV files are not changed.

```bash
ocr_subs -i /path/to/PreservationMasters
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** An MKV file, or a folder of MKV files. |

### video_to_dvd_iso.py

Command: `video_to_dvd_iso` · Needs: ffmpeg, dvdauthor, mkisofs · Settings: none

Makes a playable DVD-Video ISO image from a video file, for example to supply a disc copy. It detects NTSC or PAL from the frame height and frame rate, transcodes to DVD-compliant MPEG-2 video with AC-3 audio at a bitrate calculated to fit a single-layer 4.7 GB disc, authors a DVD structure with chapters every 5 minutes, and writes `<name>.iso` next to the input file. The temporary `dvd_compliant.mpg` file and `dvd_structure` folder are created in the same folder and removed at the end.

```bash
video_to_dvd_iso -i /path/to/myd_123456_v01_sc.mp4 -t MY_TITLE
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Path to the input video file. |
| `-t`, `--title` | DVD volume title for the ISO image. Default: `MyDVDTitle`. |

Notes:
- Use a full (absolute) path for `-i`, or run the command from the file's own folder: the script changes into the file's folder before reading it, so other relative paths fail.
- Very long videos get a low video bitrate; the script warns when it falls below 1000 kb/s.

## Audio

### audio_processing.py

Command: `audio_processing` · Needs: flac, ffmpeg, ffprobe, mediainfo; whisper (Python package `openai-whisper`, only with `-t`) · Settings: none

Turns a folder of digitized audio into a package layout. It reads the source folder and creates a folder with the same name inside the output folder, containing `PreservationMasters`, `EditMasters` and `ServiceCopies`. WAV files are converted to FLAC (`flac --best --verify`, keeping modification times); if `flac` fails on a 32-bit float WAV, ffmpeg makes a 24-bit FLAC instead and the file is listed at the end. Existing `_pm`/`_em` FLAC files, `.cue`, `.csv` and `.iso` files are copied into place. An AAC `.mp4` service copy (`_sc`) is made from every Edit Master FLAC. MiniDisc packages (any `*_pm.aea` file) use a separate path: AEA, PM FLAC and CSV files are copied to PreservationMasters and only `_em` WAVs are converted. The source files are not changed.

At the end the script checks that every PM FLAC has a matching EM FLAC and stops with an error if not. It also lists any output folder that holds an ISO but no EditMasters folder (likely data-disc migrations). It does not write JSON metadata or make bags.

```bash
audio_processing -i /path/to/source_batch -o /path/to/output
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Source folder of audio files. Must already exist. |
| `-o`, `--output` | **Required.** Output folder. Must already exist. |
| `-m`, `--model` | Whisper model for transcription: `tiny`, `base`, `small`, `medium`, `large`. Default `medium`. |
| `-f`, `--format` | Transcript format: `vtt`, `srt`, `txt`, `json`. Default `vtt`. |
| `-t`, `--transcribe` | Transcribe the Edit Masters with Whisper and save the transcripts next to them. |

Notes:
- A WAV is skipped (not converted) if a FLAC with the same name already sits next to it in the source folder.
- Service copies are overwritten if they already exist.

### audio_processing_parallel.py

Command: `python3 ami_scripts/audio_processing_parallel.py` · Needs: flac, ffmpeg, ffprobe, mediainfo; whisper (only with `-t`) · Settings: none

A variant of `audio_processing` that makes the MP4 service copies several at a time, and writes an ffmpeg log for each one (`ServiceCopies/*.ffmpeg.log`). Otherwise it creates the same PreservationMasters / EditMasters / ServiceCopies layout from a source folder.

```bash
python3 ami_scripts/audio_processing_parallel.py -i /path/to/source_batch -o /path/to/output --sc-workers 3
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Source folder of audio files. Must already exist. |
| `-o`, `--output` | **Required.** Output folder. Must already exist. |
| `-m`, `--model` | Whisper model for transcription: `tiny`, `base`, `small`, `medium`, `large`. Default `medium`. |
| `-f`, `--format` | Transcript format: `vtt`, `srt`, `txt`, `json`. Default `vtt`. |
| `-t`, `--transcribe` | Transcribe the Edit Masters with Whisper. |
| `--sc-workers` | Number of service copies made at once. Default 2; capped at 4 and at the number of CPUs. |

Notes:
- Known issue: this script behaves slightly differently from `audio_processing`; prefer `audio_processing` until they are reconciled (that is why it has no installed command). For example, it converts every WAV even when a FLAC already exists, and it does not copy existing `_pm`/`_em` FLAC files from the source.

### audio_concat_and_bag.py

Command: `audio_concat_and_bag` · Needs: ffmpeg, MediaInfo (Python packages `pymediainfo`, `bagit`) · Settings: none

Rejoins audio that was delivered in parts (for example, split because of file-size limits) and rebags it. For each input bag it concatenates the part FLACs in each `PreservationMasters` and `EditMasters` folder into a single FLAC named without the part number (for example `..._v01f01r01_pm.flac` parts become `..._v01_pm.flac`). It copies the first JSON in that folder alongside the new FLAC and updates its filename, file size, duration and date fields, and rewrites the "Program Split Due to File Size Limitation" signal note. `.JPG` files from `Images` are copied. Each result is made into a new BagIt bag (MD5) in the output folder. The input bags are not changed.

```bash
audio_concat_and_bag -b /path/to/bag -o /path/to/output
audio_concat_and_bag -i /path/to/folder_of_bags -o /path/to/output
```

| Option | What it does |
|---|---|
| `-b`, `--bag` | A single bag to process. Use this or `-i`. |
| `-i`, `--input` | A folder containing several bags to process. Use this or `-b`. |
| `-o`, `--output` | **Required.** Folder for the concatenated, rebagged packages (created if missing). |

Notes:
- The script prints a warning if the joined file's duration differs from the sum of the parts by more than one second.

### audio_to_mp4_converter.py

Command: `audio_to_mp4_converter` · Needs: ffmpeg · Settings: none

Makes access copies of every `.wav`, `.WAV`, `.flac` or `.WMA` file in a folder and its subfolders. Each output is written next to its source with the same name and a new extension. MP4 uses the standard AAC service-copy settings (320 kb/s; 48 kHz for 96 kHz-and-up sources, otherwise the source rate). MP3 is written at 48 kHz, highest VBR quality, with ID3 tags.

```bash
audio_to_mp4_converter -i /path/to/folder -f mp3
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder to process. |
| `-f`, `--format` | Output format: `mp4` or `mp3`. Default `mp4`. |

Notes:
- If an output file already exists, ffmpeg stops to ask whether to overwrite it.
- The script stops at the first file ffmpeg fails on.

### audio_duration_diff.py

Command: `audio_duration_diff` · Needs: ffprobe · Settings: none

A read-only check that PM and EM files agree in length. It searches a folder tree for `*_pm.wav`, `*_pm.flac`, `*_em.wav` and `*_em.flac`, pairs them by name, and writes a CSV with each pair's paths, durations in seconds, and the difference (EM minus PM). Files without a partner are ignored; the script exits with an error if no pairs are found.

```bash
audio_duration_diff -i /path/to/batch -o /path/to/durations.csv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Root folder to search. |
| `-o`, `--output` | CSV file to write. Default `durations.csv` in the current folder. |
| `--log-file` | Write log messages to this file instead of the screen. |
| `--log-level` | Logging detail: `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`. Default `INFO`. |

### classify_audio.py

Command: `classify_audio` · Needs: ffmpeg, ffprobe, ltcdump (ltc-tools), Java + FileMaker JDBC driver · Settings: `FM_SERVER` (or `FM_DEV_SERVER`), `AMI_DATABASE`, `AMI_DATABASE_USERNAME`, `AMI_DATABASE_PASSWORD`

Works out the audio channel configuration of media files by listening to them. For each file (or each `.mov`, `.mkv`, `.mp4`, `.mxf`, `.avi`, `.wav`, `.flac` in a folder tree) it labels every channel as None, Mono, Timecode (LTC), Stereo Left or Stereo Right, counts the audio tracks, and reports whether the result is a known configuration. It looks past silent openings to find program audio, and checks dual-mono in two separate windows before calling it.

The script connects to the AMI database if the settings are present and, by default, only reports what it would change. With `--update` it writes `source.audioRecording.audioSoundField` and `source.audioRecording.numberOfAudioTracks` into the matching `tbl_metadata` record (matched by filename) on the live database. If it cannot connect, it carries on with analysis only.

```bash
classify_audio -i /path/to/PreservationMasters
classify_audio -i /path/to/PreservationMasters --update
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** A media file or a folder. |
| `-d`, `--duration` | Seconds of audio to scan for LTC timecode; also the default for `--max-offset-seconds`. Default 240. |
| `--analysis-seconds` | Seconds of audio decoded for channel analysis. Default 300. |
| `--pair-seconds` | Seconds used to compare a channel pair (stereo vs. dual-mono). Default 60. |
| `--window-step-seconds` | How far to step forward when looking for non-silent audio. Default 180. |
| `--max-windows` | How many windows to try when looking for non-silent audio. Default 4. |
| `--max-offset-seconds` | Latest start point to search for audio. Default: the `-d` value. |
| `--debug` | Show detailed debug logging. |
| `--show-stats` | Show RMS and peak values per channel. |
| `--no-ltc` | Skip timecode detection. |
| `--update` | Write the results to the database (otherwise a dry run). |
| `--dev-server` | Use the development server (`FM_DEV_SERVER`) instead of production (`FM_SERVER`). |

Notes:
- Known issue: `--show-stats` crashes currently.
- `--update` changes live database records.

### librosa_trim_loudnorm.py

Command: `librosa_trim_loudnorm` · Needs: ffmpeg, ffprobe; Python packages librosa, numpy, scipy, soundfile · Settings: none

Makes Edit Masters from Preservation Masters automatically: it trims leading and trailing silence (tape hiss and room tone are detected with several spectral measures, not just level), then applies two-pass loudness normalization (default -20 LUFS integrated, 7 LU range, -2 dBTP). It reads every WAV/FLAC under the input folder and writes to a sibling `EditMasters` folder (the input path with `PreservationMasters` replaced by `EditMasters`). The finished file is named `_em`; intermediate `_temp` files are deleted after normalization. The source files are not changed.

Safety checks skip a file if more than half of it would be trimmed, the content is too short, or the signal is too weak; `--force` overrides them. With `--sum-mono`, files judged to be dual-mono are summed to a single mono channel.

```bash
librosa_trim_loudnorm -i /path/to/PreservationMasters --preview
librosa_trim_loudnorm -i /path/to/PreservationMasters
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder of Preservation Masters. |
| `--trim-only` | Trim only; save `_trim` files for review and skip normalization. |
| `--show-stats` | Show detailed analysis figures during detection. |
| `--dry-run` | Analyze and report what would be created, without writing audio. |
| `--preview` | Analyze and print cut points only. |
| `--force` | Bypass the safety checks. |
| `--sum-mono` | Sum files judged dual-mono to a single mono channel. |
| `--dm-corr-min` | Minimum correlation to count as dual-mono. Default 0.97. |
| `--dm-resid-max` | Maximum residual ratio to count as dual-mono. Default 0.15. |
| `--dm-lag-max` | Maximum sample lag to count as dual-mono. Default 8. |
| `--noise-scan-duration` | Seconds scanned to measure the noise floor. Default 20.0. |
| `--headroom` | dB above the noise floor treated as silence. Default 10.0. |
| `--min-silence-duration` | Minimum silence length in seconds. Default 0.3. |
| `--padding` | Seconds of silence kept at each end. Default 2.5. |
| `--adaptive-padding` | Use less padding on cleaner recordings (based on signal-to-noise). |
| `--min-padding` | Smallest padding used with `--adaptive-padding`. Default 0.5 seconds. |
| `--max-trim-percent` | Skip the file if more than this percent would be trimmed. Default 50.0. |
| `--min-content-duration` | Warn if the detected content is shorter than this. Default 10.0 seconds. |
| `--min-snr` | Warn if the content's signal-to-noise ratio is below this. Default 8.0 dB. |
| `--flux-sensitivity` | Spectral flux threshold in standard deviations; lower is more sensitive. Default 1.5. |
| `--centroid-threshold` | Spectral centroid variation threshold in Hz. Default 200. |
| `--content-score-min` | Minimum feature score (0-4) to count as content. Default 2. |
| `--use-multiband` | Measure the noise floor in several frequency bands (experimental). |
| `--adaptive-threshold` | Let the silence threshold follow local noise changes. |
| `--target-I` | Target integrated loudness in LUFS. Default -20.0. |
| `--target-LRA` | Target loudness range. Default 7.0. |
| `--target-TP` | Target true peak in dBTP. Default -2.0. |
| `--min-flux-avg` | Skip the file if average spectral flux is below this. Default -1.0. |

Notes:
- The `EditMasters` folder is created even with `--preview` or `--dry-run`.
- If the input path does not contain `PreservationMasters`, output is written into the input folder itself.
- Normalization picks up any `_temp` or `_trim` file already in the `EditMasters` folder, including leftovers from an earlier `--trim-only` run.

### sox_trim_loudnorm.py

Command: `sox_trim_loudnorm` · Needs: sox, ffmpeg, ffprobe · Settings: none

An older, simpler way to make Edit Masters: SoX trims leading and trailing silence (threshold set from the noise floor measured at the start of each file), pads both ends, then ffmpeg applies two-pass loudness normalization. It reads every WAV/FLAC under the input folder and writes `_em` files to a sibling `EditMasters` folder (the input path with `PreservationMasters` replaced by `EditMasters`). Intermediate `_temp` files are deleted after normalization. The source files are not changed.

```bash
sox_trim_loudnorm -i /path/to/PreservationMasters --dry-run
sox_trim_loudnorm -i /path/to/PreservationMasters
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder of Preservation Master audio files. |
| `--denoise` | After normalization, apply ffmpeg's `arnndn` denoise filter. |
| `--noise-scan-duration` | Seconds scanned to measure the noise floor. Default 30.0. |
| `--silence-duration` | Minimum silence length in seconds. Default 0.1. |
| `--headroom` | dB above the noise floor treated as silence. Default 3.0. |
| `--padding` | Seconds of silence added at each end after trimming. Default 2.0. |
| `--dry-run` | Show the commands without running them. |
| `--verbose` | Show debug logging. |
| `--target-I` | Target integrated loudness in LUFS. Default -20.0. |
| `--target-LRA` | Target loudness range. Default 7.0. |
| `--target-TP` | Target true peak in dBTP. Default -2.0. |

Notes:
- Output is always written at 96 kHz (24-bit for WAV), whatever the source rate.
- `--denoise` needs the model file `arnndn-models/bd.rnnn` in the folder you run the command from. It replaces each `_em` file with a `_denoise` file (the `_em` file is deleted).

### qc_audio.py

Command: `qc_audio` · Needs: ffmpeg, ffprobe; Python package numpy · Settings: none

A read-only quality-control report for audio files. For each WAV, FLAC or AIFF given (files, or folders searched recursively) it measures peak and RMS level, loudness (LUFS and range), true peak, DC offset, stereo phase correlation, spectral content and silences, and flags values outside the thresholds. Results go to a CSV named `audioqc_report_<date_time>.csv`. With `--compare-pairs`, matching `_pm`/`_em` files are compared for duration, loudness and spectral differences.

```bash
qc_audio /path/to/PreservationMasters /path/to/EditMasters --compare-pairs -o /path/to/reports
```

| Option | What it does |
|---|---|
| `inputs` | **Required.** One or more audio files or folders. |
| `-o`, `--output` | Folder for the CSV report. Default: your Desktop. |
| `-c`, `--config` | JSON file that overrides thresholds (for example `peak_threshold_db`, `min_lufs`, `max_lufs`, `phase_correlation_min`). |
| `-v`, `--visualize` | Also save a PNG per file (waveform, spectrum and vectorscope) in a `<date_time>_visualizations` folder next to the report. |
| `--compare-pairs` | Compare PM/EM file pairs. |

Notes:
- Known issue: file paths containing an apostrophe fail.

### cd_processing.py

Command: `cd_processing` · Needs: shntool (join and split), ffmpeg, ffprobe · Settings: none

Prepares CD (and MiniDisc) transfers. In the default join mode, the input is a folder of disc folders named by six-digit ID. For each disc it reads the CUE sheet, orders the track WAVs to match it (falling back to alphabetical order), and joins them with `shntool` into one Preservation Master named `<prefix>_<ID>_v01f01_pm.wav` with a matching `.cue`. A single-track disc is copied instead. With `-e`, it also makes Edit Masters: two-pass loudness normalization to -23 LUFS, or an unchanged copy if the file is already within 1 LU.

MiniDisc folders (containing `.aea` files) are handled first in either mode: each AEA is copied to `PreservationMasters` as `<prefix>_<ID>_v01f01rNN_pm.aea`, and its CSV is copied and renamed.

Split mode (`-s`) does the reverse: it takes a `PreservationMasters` folder and splits each master back into `Track01`, `Track02`, ... using its CUE sheet, in a `Processed_Split` folder next to it.

```bash
cd_processing -i /path/to/cd_batch -p mym -e
cd_processing -i /path/to/PreservationMasters -s
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder of disc folders (join mode), or a PreservationMasters folder (split mode). |
| `-p`, `--prefix` | Three-letter division prefix for file names (join mode). Default `xxx`. |
| `-s`, `--split` | Split mode instead of join mode. |
| `-e`, `--editmasters` | After joining, create loudness-checked Edit Masters. |

Notes:
- After a disc is processed, its original folder is moved into a `Processed` folder inside the input folder.
- Folders whose names are not six-digit IDs are skipped.
- `PreservationMasters` and `Processed` folders are created inside the input folder in both modes, including split mode.

## Bags, JSON metadata, and quality control

### create_object_bags.py

Command: `create_object_bags` · Needs: bagit.py (Python package) · Settings: none

Sorts a folder of loose AMI files into one BagIt bag per object. Every file whose name contains a six-digit AMI ID (for example `myd_123456_v01_pm.mkv`) is moved into `<MediaType>/<AMI ID>/<RoleFolder>/` inside the input folder. The media type (Video, Film, Audio, Data, or Unknown) comes from `source.object.type` in the object's JSON sidecar, or is guessed from file extensions and roles when there is no usable JSON. Role folders are PreservationMasters (`_pm`), EditMasters (`_em`), Mezzanines (`_mz`) and ServiceCopies (`_sc`); role-less images go to `Images` and `.srt`/`.scc`/`.vtt` files go to `TimedText`.

Each object folder is then bagged (MD5). Remaining files with an AMI ID but not a recognized media/data extension (for example `.framemd5`, `.gz`, `.txt`) are moved into the bag's `tags/` folder and the bag manifests are updated. Finally, empty folders left inside the input folder are deleted. The script works in place: files are moved, not copied.

```bash
create_object_bags -i /path/to/batch
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder of object files to sort and bag (searched recursively). |

Notes:
- Files without an AMI ID in their name, and data files with no role suffix that are not images or timed text, are left where they are and listed at the end of the run.
- If a file of the same name already exists at the destination, the file is not moved and an error is logged.

### unbag_objects.py

Command: `unbag_objects` · Needs: none · Settings: none

Reverses object-level packaging. Searches the input folder (recursively) and moves files up into flat role folders at the top of the input folder: PreservationMasters (`.mkv`, `.dv`, `.iso`, `.framemd5`, `.gz`, `.scc`, `pm.json`, `pm.wav`, `pm.flac`, `pm.cue`, `graphs.jpeg`, `timecodes.txt`), ServiceCopies (`.mp4`, `sc.json`), Mezzanines (`.mov`, `mz.json`), EditMasters (`em.wav`, `em.flac`, `em.json`), and Images (`.jpg`, `.tif`).

It then **deletes** BagIt files (`bagit.txt`, `bag-info.txt`, `fetch.txt`, `manifest-*`, `tagmanifest-*`) and macOS/Windows residue files (`.DS_Store`, `._*`, `Thumbs.db`) anywhere under the input folder, and removes any empty folders. The bags no longer exist after this runs.

```bash
unbag_objects -i /path/to/object/bags
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder of object bags to unpack. |

Notes:
- Files that do not match any of the patterns above stay where they are, so their folders are not removed.

### validate_ami_bags.py

Command: `validate_ami_bags` · Needs: mediainfo, ffprobe (for `.aea` files), bagit.py (Python package) · Settings: none

Checks whether AMI bags meet NYPL specifications before ingest. For each bag it checks the BagIt Payload-Oxum and completeness (and, with `--slow`, recalculates every checksum), determines the bag type and subtype from its JSON, and checks folder structure, file names, file extensions and role folders. With `--metadata` it also validates each JSON sidecar and compares its technical fields against the media file. At the end it prints a summary listing bags that are not ready, ready with possible issues, and fully ready, with counts of each error and warning message.

Given a folder with `-i`, it checks every subfolder (at any depth) whose name is a six-digit AMI ID. Log levels mean: WARNING, the bag is valid but has questionable features; ERROR, the bag is out of spec and cannot be ingested; CRITICAL, the script itself failed.

```bash
validate_ami_bags -i /path/to/batch --metadata
validate_ami_bags -b /path/to/batch/123456 --slow
```

| Option | What it does |
|---|---|
| `-i`, `--input` | Folder (or several folders) containing bags. |
| `-b`, `--bagpath` | Path to a single bag (or several bags). |
| `--slow` | Recalculate all checksums (very slow). Without it, only the Payload-Oxum and file list are checked. |
| `--metadata` | Validate the JSON metadata files in each bag against their media files. |
| `--log` | Write the log to this file instead of the screen. |
| `-q`, `--quiet` | Show only errors while checking (the summary is still shown). |

Notes:
- Give at least one of `-i` or `-b`.
- This script changes bags in one case: hidden macOS files (`.DS_Store`, `._*`) that are not listed in the bag manifest are deleted. Hidden files that are listed in the manifest are reported as errors.
- Known issue: `--metadata` crashes if a media file listed in a bag is missing.

### json_validator.py

Command: `json_validator` · Needs: ajv (ajv-cli) · Settings: none

Validates a folder of AMI JSON files against the NYPL JSON schemas from a local copy of the ami-metadata repository (schemas are read from `versions/2.0/schema` inside the `-m` folder). It first prints a count of JSON files by `source.object.type`, then runs `ajv` on each file with the schema that matches its object type or film format, printing ajv's result (valid, or a list of errors) for each file. JSON files are found recursively; files starting with `premis-events` or `.` are skipped. Nothing is changed.

```bash
json_validator -m /path/to/ami-metadata -i /path/to/json/folder
```

| Option | What it does |
|---|---|
| `-m`, `--metadata` | **Required.** Folder of the ami-metadata repository (the folder containing `versions/`). |
| `-i`, `--input` | **Required.** Folder of JSON files to validate. |

Notes:
- Use full (absolute) paths for `-i`: the script switches into the schema folder before validating, so relative JSON paths are not found.
- Only the object types and film formats the script knows about are matched to a schema; a JSON with any other type is not validated correctly.

### json_updater.py

Command: `json_updater` · Needs: mediainfo · Settings: none

Edits AMI JSON sidecars in place. It always starts by **deleting** `.DS_Store` and `._*` files anywhere under the input folder. Then, depending on the options:

- `-m` re-reads each media file (`.flac`, `.mp4`, `.mkv`, `.wav`, `.iso`, `.mov`) with MediaInfo and overwrites the technical fields in the JSON of the same name (reference filename, filename, extension, file role, date created, file size, file format, duration, audio and video codecs).
- `-k` asks you (at the prompt) for a new value and writes it to that key in every JSON file that has the key. The key is given as a dot-separated path, for example `digitizationProcess.playbackDevice.speed.unit`.
- `-c` treats the input folder as a single bag: it re-hashes the JSON files under `data/` in `manifest-md5.txt`, recalculates the Payload-Oxum in `bag-info.txt`, and updates `tagmanifest-md5.txt`. Use it after `-m` or `-k` so the bag stays valid.

```bash
json_updater -i /path/to/bag -m -c
json_updater -i /path/to/bag -k digitizationProcess.playbackDevice.speed.unit -c
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder of JSON files (searched recursively). For `-c`, this must be a single bag folder. |
| `-m`, `--mediainfo` | Update technical fields in each JSON from its matching media file. |
| `-k`, `--key` | Dot-separated key to change in every JSON; you are prompted for the new value. |
| `-c`, `--checksum` | Update the bag's manifest checksums for JSON files, Payload-Oxum, and tag manifest. |

Notes:
- `-k` stores the value you type as text (for example `48` is saved as `"48"`, not a number).
- With `-k`, files that do not already contain the key are skipped with a warning.

### json_to_csv.py

Command: `json_to_csv` · Needs: none · Settings: none

Collects every `.json` file in a folder (recursively), flattens each one so nested fields become columns with dotted names (for example `technical.fileSize.measure`), and writes them all as rows of a single CSV file. Files that are not valid JSON are skipped with a message. The source JSON files are not changed.

```bash
json_to_csv -i /path/to/json/folder -o /path/to/output.csv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing JSON files. |
| `-o`, `--output` | **Required.** CSV file to create (overwritten if it exists). |

### fix_sc_sidecars.py

Command: `fix_sc_sidecars` · Needs: none · Settings: none

Fixes service copy JSON sidecars whose `technical.filename` is missing the `_sc` suffix. In each bag it finds every `*_sc.json` under `data/`, appends `_sc` to `technical.filename` where it is missing, rewrites the file, and then updates `manifest-md5.txt`, the Payload-Oxum in `bag-info.txt`, and `tagmanifest-md5.txt` for the changed files only. Bags with nothing to fix are left untouched.

```bash
fix_sc_sidecars -i /path/to/bags
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** A single bag, or a folder whose immediate subfolders are bags (folders containing `bagit.txt`). |

### create_media_json.py

Command: `create_media_json` · Needs: mediainfo, fmrest (Python package) · Settings: `FM_SERVER`, `SPEC_DATABASE`, `SPEC_LAYOUT`, `SPEC_DATABASE_USERNAME`, `SPEC_DATABASE_PASSWORD`

Creates a new NYPL JSON sidecar for each media file in a folder (`.mov`, `.wav`, `.flac`, `.mkv`, `.dv`, `.mp4`, `.iso`; the folder itself only, not subfolders). For each file it looks up the AMI ID in the SPEC FileMaker database (read only) for bibliographic data (barcode, title, division, collection ID, classmark, format), reads technical data with MediaInfo, and writes `<filename>.json` to the output folder. The object type is set from the database format using the `format_fixes` list in the config file; with `-d`, a `digitizer` block from the config file is added.

File names must follow the `division_AMIID_volume_role` pattern (for example `myd_123456_v01_pm.mkv`). Files whose AMI ID is not found in SPEC are skipped with a warning.

```bash
create_media_json -i /path/to/media -o /path/to/json/output -c ami_scripts/config.json -d NYPL
```

| Option | What it does |
|---|---|
| `-u`, `--username` | FileMaker username (default: `$SPEC_DATABASE_USERNAME`). |
| `-p`, `--password` | FileMaker password (default: `$SPEC_DATABASE_PASSWORD`). |
| `-i`, `--input` | **Required.** Folder of media files. |
| `-d`, `--digitizer` | Name of the digitizer: `Media Preserve`, `NYPL`, `Memnon` or `DCVideo`. Optional. |
| `-o`, `--output` | **Required.** Folder to write the JSON files to (must already exist). |
| `-c`, `--config` | **Required.** Config file with `format_fixes` and `digitizers` (the repository's `ami_scripts/config.json`). |

Notes:
- The older variable names `FM_DATABASE`, `FM_LAYOUT`, `FM_DATABASE_USERNAME` and `FM_DATABASE_PASSWORD` still work as a fallback.
- Existing JSON files of the same name in the output folder are overwritten.
- New JSONs have `schemaVersion` set to `x.0`; check and complete them before use.

### mediainfo_extractor.py

Command: `mediainfo_extractor` · Needs: mediainfo, ffprobe (for `.aea` files), isolyzer (for some `.iso` files), Java and the FileMaker JDBC driver (database mode only) · Settings: `FM_SERVER`, `AMI_DATABASE`, `AMI_DATABASE_USERNAME`, `AMI_DATABASE_PASSWORD` (database mode only)

Reads technical metadata (file name, size, date created, format, codecs, duration, media type) from every video and audio file in a folder (`.mkv`, `.mov`, `.mp4`, `.dv`, `.iso`, `.wav`, `.flac`, `.aea`; recursively, skipping `._*` files). A batch ID is taken from any folder in the path whose name starts with `MDR`.

It has two output modes:

- **With `-o`:** writes the results to a CSV file. Nothing is sent to the database.
- **Without `-o`:** **inserts the records into the live AMI FileMaker database**: table `tbl_techinfo`, or `tbl_vendor_mediainfo` with `-v`. In in-house mode it first reports how many files already have a matching record in `tbl_metadata`. Use `--dry-run` first to check what would be inserted.

With `-v`, the script looks for BagIt bags under the input folder, reads media files from each bag's `data/` folder, and adds collection ID, object type and object format from each file's JSON sidecar.

```bash
mediainfo_extractor -i /path/to/batch -o /path/to/mediainfo.csv
mediainfo_extractor -i /path/to/vendor/bags -v --dry-run
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing media files (or bags, with `-v`). |
| `-o`, `--output` | CSV file to write. If omitted, records are inserted into the AMI database instead. |
| `-v`, `--vendor` | Process as BagIt bags with sidecar JSON metadata (vendor deliveries); database inserts go to `tbl_vendor_mediainfo`. |
| `--dry-run` | Do not write the CSV or insert database records. In database mode it still connects and checks for matching records. |

Notes:
- The JDBC driver is expected at `~/Desktop/ami-preservation/ami_scripts/jdbc/fmjdbc.jar`.

### mediaconch_checker.py

Command: `mediaconch_checker` · Needs: mediaconch · Settings: none

Maintained separately; its options do not follow the -i/-o convention used elsewhere.

Checks every media file in the `data/` folder of one bag or a folder of bags against the matching NYPL MediaConch policy. For each file it reads the JSON sidecar of the same name (`source.object.type`, `source.object.format`, `asset.fileRole`) to choose a policy (for example `2024_video_PM.xml` or `2024_film16_PM_silent.xml`), runs MediaConch, and prints the results grouped as requested, followed by a summary of pass, info, warn and fail counts. Files without a JSON, or with a type/format/role combination that has no policy, are reported and skipped. Nothing is changed.

The policies are kept in `ami_scripts/MediaconchPolicies/` in this repository.

```bash
mediaconch_checker -a /path/to/bags -p /path/to/ami-preservation/ami_scripts/MediaconchPolicies
mediaconch_checker -a /path/to/bags -p /path/to/ami-preservation/ami_scripts/MediaconchPolicies -v3 -go
```

| Option | What it does |
|---|---|
| `-a` | **Required.** Folder of AMI bags, or a single bag. |
| `-p` | **Required.** Folder of MediaConch policies. |
| `-v` | Verbosity of results, `1` to `5` (default `2`). `-v1` expands results only for errors; `-v2` expands fail and error; `-v3` adds warn; `-v4` adds info; `-v5` expands everything, including pass. |
| `-g` | Grouping of results: `d` by description, meaning source/role/policy (default); `n` no grouping; `o` by outcome; `p` by policy. |
| `-f` | Formatting of results: `s` simple MediaConch text; `x` enhanced text (default). |
| `--pcm` | Use the analog audio policy for F1 PCM (otherwise the digital policy). |
| `--flex` | Relax the film policies' audio rules (otherwise strict silent or sound policies). |

Notes:
- Each MediaConch check stops after 300 seconds and is reported as an error.
- If the enhanced output cannot be read, the script suggests rerunning with `-fs`.

### mediaconch_policy_comparison.py

Command: `mediaconch_policy_comparison` · Needs: none · Settings: none

Builds a side-by-side comparison of MediaConch policy files. It reads every `.xml` policy in a folder and writes a table with one row per policy and one column per rule, showing each rule's value (or `exists`, `must not exist`, or `Rule not in policy`). It also opens an interactive heatmap in your web browser showing which rules appear in which policies. The policy files are not changed.

```bash
mediaconch_policy_comparison -i /path/to/ami-preservation/ami_scripts/MediaconchPolicies -o /path/to/policy_comparison.xlsx
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing MediaConch policy XML files. |
| `-o`, `--output` | **Required.** Output file; the name must end in `.csv` or `.xlsx`. |

Notes:
- Characters other than letters, numbers and underscores in rule names are replaced with `_` in the column headings.
- With any other output extension, no file is written (the heatmap still opens).

### mediaconch_policy_rule_updater.py

Command: `mediaconch_policy_rule_updater` · Needs: none · Settings: none

Changes one rule across many MediaConch policies at once. In every `.xml` file in the input folder, it finds rules whose name exactly matches `-r` and changes the rule's name, operator and/or value to the ones given. Matching policy files are **overwritten in place**; files without the rule are left alone. A summary lists which policies were updated and which were not.

```bash
mediaconch_policy_rule_updater -i /path/to/policies \
  -r "Video/extra[1]/MaxSlicesCount is 24 or greater" \
  -n "Video/extra[1]/MaxSlicesCount is 48 or greater" \
  --operator "=" -v "48"
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing MediaConch policy XML files. |
| `-r`, `--rule` | **Required.** Exact name of the rule to update. |
| `-n`, `--name` | New rule name. Optional. |
| `--operator` | New operator (for example `=` or `>=`). Optional. |
| `-v`, `--value` | New value. Optional. |

Notes:
- Put names, operators and values in quotes when they contain spaces or special characters.
- Rewritten files lose the `<?xml version="1.0"?>` first line; work on a copy or under version control so changes can be reviewed.

### rsync_and_organize_json.py

Command: `rsync_and_organize_json` · Needs: rsync · Settings: none

Copies every `.json` file found (recursively) in the source folder into subfolders of the destination, grouped by the first three digits of the AMI ID. For example, `myd_123456_v01_pm.json` is copied to `<output>/123/`. The destination folder is created if needed. The source files are not changed.

```bash
rsync_and_organize_json -i /path/to/json/source -o /path/to/json/destination
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Source folder containing JSON files. |
| `-o`, `--output` | **Required.** Destination folder. |

Notes:
- The subfolder comes from the second underscore-separated part of the file name; files with no underscore are skipped.

### rsync_validator.py

Command: `rsync_validator` · Needs: rsync · Settings: none

Copies a folder with rsync into a temporary `temp_rsync` folder inside the destination, then compares the copy with the source (with `diff`, total size, and file count, and optionally MD5 checksums) and prints the results. If the checks pass, the copy is moved from `temp_rsync` into the destination and `temp_rsync` is removed. The source is not changed.

```bash
rsync_validator -i /path/to/source/folder -o /path/to/destination
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Source folder. |
| `-o`, `--output` | **Required.** Destination folder. |
| `-c`, `--checksum` | Also compare MD5 checksums of the files. |

Notes:
- Give the source path without a trailing slash: the source folder itself is then copied into the destination (for example `/path/to/destination/folder`).
- Only the checksum comparison can stop the final move. Differences found by `diff`, size or file count are printed, but the files are still moved; read the output before relying on the copy.
- Known issue: `-c/--checksum` reports failure even when files match. The copy is then left in `temp_rsync` inside the destination.

## FileMaker and SPEC

### check_fm_media_records.py

Command: `check_fm_media_records` · Needs: Java, FileMaker JDBC driver · Settings: `FM_SERVER` (or `FM_DEV_SERVER`), `AMI_DATABASE*`

Checks whether every media file in a folder has a record in the AMI database. It searches the folder and all subfolders for `.mkv`, `.mov`, `.mp4`, `.dv`, `.iso`, `.wav` and `.flac` files, looks up each filename in `asset.referenceFilename`, and prints a summary with the list of filenames that have no record. Read-only: nothing is written to disk or to the database.

```bash
check_fm_media_records -i /path/to/batch
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder to search (including subfolders) for media files. |
| `--dev-server` | Use the development server (`FM_DEV_SERVER`) instead of production (`FM_SERVER`). |

Notes:
- The JDBC driver is expected at `~/Desktop/ami-preservation/ami_scripts/jdbc/fmjdbc.jar`.

### duplicate_filemaker_records.py

Command: `duplicate_filemaker_records` · Needs: Java, FileMaker JDBC driver · Settings: `FM_SERVER` (or `FM_DEV_SERVER`), `AMI_DATABASE*`

Creates AMI database records for files that do not have one yet, by copying an existing preservation master record. It searches the folder and subfolders for media files, groups them by object ID, and finds the primary preservation master (PM) record in the database (for audio, the `f01`/`t01` file where present). It then adds a new record for each additional PM and each derivative (edit master, service copy, mezzanine) that has no record. Each new record copies the bibliographic, source, digitizer and digitization process fields from the closest matching PM (same face, region, stream and take where possible) and sets the file role, extension, face, region, stream and take from the new filename. Files that already have a record are skipped. A summary of inserted, skipped and failed records is printed at the end.

This **writes new records to the live database** (production unless `--dev-server` is given). Existing records are not changed.

```bash
duplicate_filemaker_records -i /path/to/batch --dev-server
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Folder containing the media files (PreservationMasters, EditMasters, ServiceCopies and so on). |
| `--dev-server` | Use the development server (`FM_DEV_SERVER`) instead of production (`FM_SERVER`). |

Notes:
- The primary PM must already have a record in the database; groups without one are skipped with an error.
- Recognized extensions: `.mkv`, `.mov`, `.mp4`, `.dv`, `.iso`, `.m4v`, `.wav`, `.flac`, `.aea`, `.mp3`.

### filemaker_to_json_validator.py

Command: `filemaker_to_json_validator` · Needs: Java, FileMaker JDBC driver, ajv · Settings: `FM_SERVER` (or `FM_DEV_SERVER`), `AMI_DATABASE*`

Builds the JSON metadata sidecars for a batch from the AMI database. For every media file under the input folder it looks up the record by filename, turns the flat database fields into nested AMI JSON, and writes `<filename>.json` into the output folder, keeping the same subfolder layout as the input. If caption files (`.srt`, `.scc`, `.vtt`) sit next to a media file with the same name stem, their names are added to `technical.timedTextFiles`, and the script also tries to write that list back to the database record.

By default the JSON files are then validated against the AMI schemas with `ajv`. If any file fails validation, **all** JSON files in the output folder are moved into an `InvalidJSON` subfolder.

```bash
filemaker_to_json_validator -i /path/to/batch -o /path/to/json_output -m /path/to/ami-metadata
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Root folder containing the PM/EM/SC/MZ subfolders. |
| `-o`, `--output` | **Required.** Folder where the JSON files are written. |
| `--dev-server` | Use the development server (`FM_DEV_SERVER`) instead of production (`FM_SERVER`). |
| `--verbose`, `-v` | Show detailed (debug) logging. |
| `--skip-json-validation` | Do not run the `ajv` schema validation (validation is on by default). |
| `--metadata-dir`, `-m` | Path to the `ami-metadata` repository. Required unless `--skip-json-validation` is given. |

Notes:
- The script reads schemas from `<metadata-dir>/versions/2.0/schema`, so `-m` should point to the root of the `ami-metadata` repository.
- Known issue: the caption file names written to the database are not saved (the change is never committed), so only the JSON files get them.
- Known issue: when one JSON file is invalid, all JSON files are moved to `InvalidJSON`, including the valid ones.

### fetch_and_export_fm_data.py

Command: `fetch_and_export_fm_data` · Needs: Java, FileMaker JDBC driver · Settings: `FM_SERVER` (or `FM_DEV_SERVER`), `SPEC_DATABASE*`

Exports the object ID and first-level format (`object_id`, `format_1`) of every object in SPEC to a CSV file. The query covers the whole OBJECTS table and takes about 10 minutes. The output is always written to `~/Desktop/fetched_data.csv`; an existing file with that name is overwritten. Read-only on the database.

```bash
fetch_and_export_fm_data
```

| Option | What it does |
|---|---|
| `--dev-server` | Use the development server (`FM_DEV_SERVER`) instead of production (`FM_SERVER`). |

Notes:
- The output location cannot be changed from the command line.

### fetch_spec_data.py

Command: `fetch_spec_data` · Needs: fmrest · Settings: `FM_SERVER`, `SPEC_DATABASE`, `SPEC_LAYOUT`, `SPEC_DATABASE_USERNAME`, `SPEC_DATABASE_PASSWORD`

Looks up a list of SPEC AMI IDs in SPEC and reports their formats. The input is a CSV (IDs in a `SPEC_AMI_ID` column, or in the first column; only six-digit values are used) or an Excel file with a `SPEC_AMI_ID` column. The output is an Excel workbook with a "Formats" sheet (`format_1` to `format_3` for each ID found) and a "Not Found IDs" sheet. Read-only on the database.

```bash
fetch_spec_data -i /path/to/ami_ids.csv -o /path/to/formats.xlsx
```

| Option | What it does |
|---|---|
| `-u`, `--username` | SPEC username (default: `$SPEC_DATABASE_USERNAME`). |
| `-p`, `--password` | SPEC password (default: `$SPEC_DATABASE_PASSWORD`). |
| `-i`, `--input` | **Required.** CSV or Excel file of SPEC AMI IDs. |
| `-o`, `--output` | **Required.** Excel file to write. |

Notes:
- Connects to the production server (`FM_SERVER`) through the FileMaker Data API; there is no `--dev-server` option.

### ami_record_exporter_and_analyzer.py

Command: `ami_record_exporter_and_analyzer` · Needs: fmrest · Settings: `FM_SERVER`, `SPEC_DATABASE`, `SPEC_LAYOUT`, `SPEC_DATABASE_USERNAME`, `SPEC_DATABASE_PASSWORD`, `OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `OAUTH_SERVER`, `SCSB_API_KEY`, `SCSB_API_URL`

Produces a location and availability report for a list of SPEC AMI IDs, for planning retrievals. For each ID it looks up the SPEC record (barcode, format, migration status, item location, box name, box barcode). For boxed items it also counts every item in the box and their migration statuses, then asks the Sierra (Platform) API for the box's location and SCSB for its availability; for unboxed items it checks the item barcode in SCSB. The output Excel workbook has three sheets: "AMI ID Details", "Box Summary" and "Format Counts". Read-only on all systems.

```bash
ami_record_exporter_and_analyzer -i /path/to/ami_ids.xlsx -o /path/to/report.xlsx
```

| Option | What it does |
|---|---|
| `-u`, `--username` | SPEC username (default: `$SPEC_DATABASE_USERNAME`). |
| `-p`, `--password` | SPEC password (default: `$SPEC_DATABASE_PASSWORD`). |
| `-i`, `--input` | **Required.** CSV or Excel file containing a `SPEC_AMI_ID` column. |
| `-o`, `--output` | **Required.** Excel (`.xlsx`) file to write. |

Notes:
- The script stops at startup if any of the environment variables listed above is missing.

### ami_single_collection_processor.py

Command: `ami_single_collection_processor` · Needs: fmrest, matplotlib; boto3 for `--check-aws` · Settings: `FM_SERVER`, `SPEC_DATABASE`, `SPEC_LAYOUT`, `SPEC_DATABASE_USERNAME`, `SPEC_DATABASE_PASSWORD`; an AWS SSO profile for `--check-aws`

Reports the digitization status of one collection. It pulls every SPEC object with the given collection ID, sets aside inactive records and non-media formats (boxes, digital files and similar), separates digital carriers, and writes an Excel workbook with sheets for all records, digital carriers, inactive records, and one sheet per migration status. Any object issues recorded in SPEC are added as columns. With `--pdf` it also produces a PDF summary with charts. With `--check-aws` it lists the service copy bucket (`ami-carnegie-servicecopies`) and adds the number and names of S3 files for each migrated item. Read-only on all systems.

```bash
ami_single_collection_processor -c COLLECTION_ID --pdf --check-aws --aws-profile my-profile
```

| Option | What it does |
|---|---|
| `-u`, `--username` | SPEC username (default: `$SPEC_DATABASE_USERNAME`). |
| `-p`, `--password` | SPEC password (default: `$SPEC_DATABASE_PASSWORD`). |
| `-c`, `--collection-id` | **Required.** Collection ID to report on. |
| `-o`, `--output` | Excel file to write (default: `~/Desktop/<collection ID>_Migration_Status.xlsx`). |
| `--pdf` | Also create a PDF report. |
| `-v`, `--verbose` | Show detailed (debug) logging. |
| `--check-aws` | Check the S3 service copy bucket for files belonging to migrated items (needs AWS credentials). |
| `--aws-profile` | AWS profile to use with `--check-aws`. |

Notes:
- The PDF is always written to `~/Desktop/<collection ID>_Migration_Status.pdf`, even when `-o` points somewhere else.
- If you are not logged in to AWS, run `aws sso login --profile <profile>` (or `aws_auth.py`) first.

### clean_spec_csv_to_excel.py

Command: `clean_spec_csv_to_excel` · Needs: none · Settings: none; `TRELLO_API_KEY`, `TRELLO_TOKEN`, `TRELLO_AUDIO_LIST_ID`, `TRELLO_VIDEO_LIST_ID`, `TRELLO_FILM_LIST_ID` with `-t`

Prepares a SPEC CSV export for import into the AMI database. It maps the SPEC columns to AMI database field names, derives object type and format, applies the text replacements and format fixes from the config file, adds the project code, and optionally the work order ID and project type. It writes `<input name>_CLEAN.xlsx` into the output folder. Vendor mode (`-v`) skips some cleanup, makes the project type optional, and adds a "Filename (reference)" column for vendors.

With `-t`, the script also **creates Trello cards** right away: one per archival box barcode (named `<work order>_<barcode>`), or a single card for the whole batch with `--single-card`. Cards go to the Audio, Video or Film list based on the format.

```bash
clean_spec_csv_to_excel -i /path/to/spec_export.csv -w WORKORDER_ID -p PROJECT_CODE -pt programmatic -o /path/to/output_folder -c /path/to/config.json
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** SPEC export to clean (a CSV file, despite the help text saying XLSX). |
| `-w`, `--workorder` | Work order ID to add to every row. |
| `-p`, `--projectcode` | **Required.** Project code to add to every row. |
| `-o`, `--output` | Folder for the cleaned Excel file. |
| `-c`, `--config` | Config file with replacements and format fixes (default: `config.json` in the current folder). |
| `-v`, `--vendor` | Vendor mode: skips certain cleanup steps and uses the default Excel writer. |
| `-pt`, `--project-type` | Project type, one of `exhibition`, `programmatic`, `priority`, `public`, `researcher`. Required unless `-v` is given. |
| `-t`, `--trello` | Create a Trello card for each unique archival box barcode. |
| `--single-card` | With `-t`, create one Trello card for the whole batch instead. Needs `-w`; without it, one card per box is created. |

Notes:
- If `-o` is not given, or the folder does not exist, no Excel file is written (Trello cards are still created with `-t`).
- The config file normally used is `ami_scripts/config.json`; pass it with `-c` unless you run the command from the `ami_scripts` folder.

### spec_csv_summary_to_excel.py

Command: `spec_csv_summary_to_excel` · Needs: none · Settings: none

Turns a SPEC CSV export into an Excel workbook for review. The first sheet, "Original CSV", holds the export as is. The "Summary" sheet shows the number of objects and boxes, a count of objects by format (`format_3`), and a list of boxes with their barcode and location.

```bash
spec_csv_summary_to_excel -i /path/to/spec_export.csv -o /path/to/summary.xlsx
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** SPEC CSV export. |
| `-o`, `--output` | **Required.** Excel file to write. |

Notes:
- The CSV must contain the columns `ref_ami_id`, `format_3`, `name_d_calc`, `id_barcode.1` and `ux_loc_active_d`.

### extract_ami_metadata.py

Command: `extract_ami_metadata` · Needs: none · Settings: none

Lists the object types and formats allowed by the AMI metadata schemas. It reads the `digitized_*.json` schema files in `<ami-metadata>/versions/<version>/schema` and writes an Excel workbook with three sheets: "Type-Format Mapping", "Unique Lists" and "Schema Data Audit".

```bash
extract_ami_metadata -i /path/to/ami-metadata -o ami_metadata_2.0_summary.xlsx
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Root folder of the `ami-metadata` repository. |
| `-o`, `--output` | **Required.** Excel (`.xlsx`) file to write. |
| `-v`, `--version` | Schema version folder to read (default: `2.0`). |

Notes:
- The old, misspelled file name `extract_ami_metdata.py` still works and runs this same script.

### update_vendor_collection_titles.py

Command: `update_vendor_collection_titles` · Needs: none · Settings: none

Fills in collection titles in a vendor spreadsheet. For each row of the vendor CSV it looks up `bibliographic.cmsCollectionID` in the collections CSV (columns `c #` and `c title`) and, when found, writes the title into `cmsCollectionTitle`. The result is saved as a new CSV with the same delimiter and encoding as the vendor file; the input files are not changed. Comma- and tab-delimited files are both accepted.

```bash
update_vendor_collection_titles -v /path/to/vendor.csv -c /path/to/collections.csv -o /path/to/vendor_updated.csv
```

| Option | What it does |
|---|---|
| `-v`, `--vendor` | **Required.** Vendor CSV, with `bibliographic.cmsCollectionID` and `cmsCollectionTitle` columns. |
| `-c`, `--collections` | **Required.** Collections CSV, with `c #` and `c title` columns. |
| `-o`, `--output` | **Required.** CSV file to write. |

### scsb_batch_availability.py

Command: `scsb_batch_availability` · Needs: none · Settings: `SCSB_API_KEY`, `SCSB_API_URL`

Checks the SCSB (shared collection) availability of a list of barcodes. It reads the `id_barcode` column of the input CSV, queries SCSB in batches of 100 (with a 5-second pause between batches), and writes a CSV with the columns `SPEC_ID`, `id_barcode`, `building`, `room`, `row` and `SCSB_availability`. The other columns are copied from the input when present. Read-only.

```bash
scsb_batch_availability /path/to/barcodes.csv /path/to/availability.csv
```

| Option | What it does |
|---|---|
| `input_csv` | **Required.** Input CSV (comma-delimited) with an `id_barcode` column. |
| `output_csv` | **Required.** CSV file to write. |

Notes:
- Barcodes that SCSB does not return are marked `not_found_in_map`; failed requests are marked with an `Error: …` message.

### test_jdbc.py

Command: `python3 ami_scripts/test_jdbc.py` · Needs: Java, FileMaker JDBC driver · Settings: `FM_SERVER` (or `FM_DEV_SERVER`), `AMI_DATABASE*`

Tests the JDBC connection to the AMI database. It prints the server, database name, username and driver path it is using (the password is hidden), tries to connect, and reports success or the error. Nothing is read from or written to the database.

```bash
python3 ami_scripts/test_jdbc.py --dev-server
```

| Option | What it does |
|---|---|
| `--dev-server` | Use the development server (`FM_DEV_SERVER`) instead of production (`FM_SERVER`). |

Notes:
- The JDBC driver is expected at `~/Desktop/ami-preservation/ami_scripts/jdbc/fmjdbc.jar`.

## Storage and transfer (AWS, Preservica, repository)

### copy_to_s3.py

Command: `copy_to_s3` · Needs: boto3; ffmpeg for `--transcode` · Settings: AWS SSO profile; `ORANGE_ACCESS_KEY_TEST`/`_PROD`, `ORANGE_SECRET_KEY_TEST`/`_PROD`, `ORANGE_BUCKET_TEST`/`_PROD` (and optionally `ORANGE_REGION_TEST`/`_PROD`) for the Orange Logic options

Uploads access files from bags to AWS S3. It finds every bag (folder with a `manifest-md5.txt`) under each input folder. From each bag it takes the service copy video and its JSON (`sc.mp4`, `sc.json`), or, if the bag has no service copy, the edit master audio and its JSON (`em.wav`, `em.flac`, `em.json`). Before uploading it checks that the filenames follow the naming convention, that every media file has a matching JSON, that each JSON's `asset.referenceFilename` matches its media file, and that each barcode starts with `33433`. Bags that fail these checks are skipped and listed in the summary.

Files are uploaded to the root of the bucket under their own filename: the service copy bucket (`ami-carnegie-servicecopies`) by default, or an Orange Logic bucket with `--orange-test` or `--orange-prod`. In the default mode every file is uploaded, **replacing any object of the same name** already in the bucket. `-c` only reports which files are missing from the bucket; `--check_and_upload` uploads only the missing ones. With `--transcode`, FLAC files are converted to AAC MP4 in a temporary folder and uploaded with a JSON whose `referenceFilename` is changed to the MP4; the files in the bag are not changed.

```bash
copy_to_s3 -i /path/to/bags_folder --check_and_upload -p my-profile
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** One or more folders to search for bags. |
| `-c`, `--check_only` | Report which files are already in the bucket, without uploading. |
| `--check_and_upload` | Upload only files from valid bags that are not already in the bucket. |
| `-p`, `--profile` | AWS SSO profile to use (ignored with the Orange Logic options). |
| `--orange-test` | Use the Orange Logic test bucket and credentials from the environment. Cannot be combined with `--orange-prod`. |
| `--orange-prod` | Use the Orange Logic production bucket and credentials from the environment. Cannot be combined with `--orange-test`. |
| `--transcode` | Convert FLAC to MP4 before upload. |
| `--dry_run` | Show what would be uploaded without running ffmpeg or uploading. |

Notes:
- `--dry_run` still logs in to AWS (or checks the Orange Logic credentials) and, combined with `-c` or `--check_and_upload`, still lists the bucket.
- If the AWS login has expired, run `aws sso login --profile <profile>` (or `aws_auth.py`) and try again.
- Known issue: failed uploads are counted as uploaded in the summary totals. Check for the "ERRORS: … files failed" line and the "Failed …" messages above it.

### copy_from_s3.py

Command: `copy_from_s3` · Needs: aws CLI · Settings: AWS SSO profile

Retrieves files for a list of object IDs from an S3 bucket. It reads the six-digit IDs from the numbers CSV, finds matching files with the chosen extension in a saved listing of the bucket (the input file), and then, depending on the mode, downloads them (`copy`), requests a Glacier restore that keeps them available for 5 days (`restore`), or reports restore progress (`status`). IDs that are not in the bucket listing are printed.

```bash
copy_from_s3 -n /path/to/ids.csv -i /path/to/bucket_listing.txt -o /path/to/destination -b BUCKET_NAME -p my-profile -e mkv -m restore
```

| Option | What it does |
|---|---|
| `-n`, `--numbers` | **Required.** CSV with the object IDs in the first column. |
| `-i`, `--input` | **Required.** Listing of the bucket contents to search (for example saved output of `aws s3 ls`); the object key must be the last item on each line. |
| `-o`, `--output` | **Required.** Local folder to download to (used in `copy` mode). |
| `-b`, `--bucket` | **Required.** S3 bucket name. |
| `-p`, `--profile` | **Required.** AWS SSO profile to use. |
| `-e`, `--extension` | **Required.** File extension to retrieve: `mkv`, `mov`, `mp4`, `flac`, `wav` or `dv`. |
| `-m`, `--mode` | **Required.** `copy`, `restore` or `status`. |

Notes:
- The numbers CSV must not have a header row.
- Files in Glacier must be restored (`-m restore`) and the restore finished (`-m status`) before `-m copy` can download them.

### export_s3_to_csv.py

Command: `export_s3_to_csv` · Needs: boto3 · Settings: AWS credentials (default profile, or set `AWS_PROFILE`)

Lists every object in an S3 bucket and writes the key, last-modified date and size of each to a CSV file. Read-only on the bucket.

```bash
export_s3_to_csv -b BUCKET_NAME -o /path/to/bucket_contents.csv
```

| Option | What it does |
|---|---|
| `-b`, `--bucket` | **Required.** Name of the S3 bucket. |
| `-o`, `--output` | **Required.** CSV file to write. |

Notes:
- There is no profile option; the script uses the default AWS credentials, so set `AWS_PROFILE` and log in first if you use SSO.

### compare_aws_eavie.py

Command: `compare_aws_eavie` · Needs: none · Settings: none

Finds objects that have files in the AWS bucket but are marked as not available on the streaming platform. It collects the six-digit IDs from the keys in a bucket listing, then reads the streaming platform export and lists every `item_idf` whose `media_available` value is `FALSE` but whose ID is in the bucket. The IDs are written to a text file, one per line.

```bash
compare_aws_eavie -b /path/to/bucket_listing.csv -s /path/to/streaming_export.csv -o /path/to/issues.txt
```

| Option | What it does |
|---|---|
| `-b`, `--bucket` | **Required.** Bucket listing with the object key in the first column (for example the output of `export_s3_to_csv`). |
| `-s`, `--streaming` | **Required.** Streaming platform CSV with `item_idf` and `media_available` columns. |
| `-o`, `--output` | Text file for the results (default: `issues.txt` in the current folder). |

Notes:
- No output file is written when no issues are found.

### aws_auth.py

Command: `python3 ami_scripts/aws_auth.py` · Needs: aws CLI · Settings: AWS SSO profile

Checks whether you are logged in to AWS and, if not, starts `aws sso login` so you can log in through the browser. It then checks the login again. Useful before running `copy_to_s3` or `ami_single_collection_processor --check-aws`.

```bash
python3 ami_scripts/aws_auth.py --profile my-profile
```

| Option | What it does |
|---|---|
| `--profile` | AWS profile to check and log in with (default: the AWS CLI default profile). |

### prsv_download.py

Command: `prsv_download` · Needs: lxml · Settings: `PRESERVICA_USERNAME`, `PRESERVICA_PASSWORD`, `PRESERVICA_TENANT`, or a credentials file

Downloads files from Preservica by AMI ID. For each six-digit ID it finds the matching AMI media asset in Preservica and downloads every file in the chosen representation into the output folder. Downloads resume after network interruptions (partial files are kept as `.part` until complete), and each file is checked against the checksum stored in Preservica. A file whose checksum does not match is deleted.

```bash
prsv_download --ids 123456 234567 -r production -o /path/to/downloads
```

| Option | What it does |
|---|---|
| `--ids` | One or more AMI IDs. Use this or `-c`. |
| `-c`, `--csv` | CSV with AMI IDs in the first column. Use this or `--ids`. |
| `--config-file` | Credentials file (default: `~/.preservica_credentials.ini`), used when the `PRESERVICA_*` variables are not set. |
| `-r`, `--representation` | Which files to download: `access`, `production` or `preservation` (default: `production`). |
| `-o`, `--output` | Folder to download into (default: the current folder). |
| `-v`, `--verbose` | Show detailed (debug) logging. |

Notes:
- The credentials file needs a `[default]` section with `username`, `password` and `tenant`.
- If an asset has no production representation, the preservation representation is downloaded instead.

### prsv_list_ids.py

Command: `prsv_list_ids` · Needs: lxml · Settings: `PRESERVICA_USERNAME`, `PRESERVICA_PASSWORD`, `PRESERVICA_TENANT`, or a credentials file

Lists every AMI ID stored in Preservica. It pages through all AMI media assets and writes the sorted IDs to `prsv_all_ami_ids_<YYYY-MM-DD>.csv` (one column, `amiId`) in the output folder. Read-only on Preservica.

```bash
prsv_list_ids -o /path/to/output_folder
```

| Option | What it does |
|---|---|
| `--config-file` | Credentials file (default: `~/.preservica_credentials.ini`), used when the `PRESERVICA_*` variables are not set. |
| `-o`, `--output` | Folder in which to write the CSV (default: the current folder; created if missing). |
| `-v`, `--verbose` | Show detailed (debug) logging. |

### copy_repo_file.py

Command: `python3 ami_scripts/copy_repo_file.py` · Needs: mediainfo, rsync; aws CLI for `-s` · Settings: none; AWS credentials for `-s`

Copies files out of the digital repository by object ID or file UUID. It looks up the files in an assets CSV exported from the repository (columns `name`, `uuid`, `capture_uuid`, `type`), finds each file in the repository's UUID folder structure, works out the correct extension with MediaInfo, and copies it with rsync to the destination under its original name. With `-s`, it downloads the web service copies (`.mp4` or `.m4a`) from the `repo-transcoded-web-media` S3 bucket instead.

```bash
python3 ami_scripts/copy_repo_file.py --object 123456 -a /path/to/assets.csv -r /Volumes/repo/ -o /path/to/destination
```

| Option | What it does |
|---|---|
| `--object` | Object ID (CMS ID) to retrieve files for, lowercase letters, digits and underscores only (for example `123456` or `1126_7993`). Repeat to retrieve several. |
| `-a`, `--assets` | CSV of repository assets. |
| `--uuid` | UUID of a single file in the repository. Repeat to retrieve several. |
| `-r`, `--repo` | Path to the repository folder, usually `/Volumes/repo/`. Needed unless `-s` is used. |
| `-s`, `--servicecopies` | Download service copies from S3 instead of copying from the repository. |
| `-o`, `--output` | Destination folder (default: `/Volumes/video_repository/Working_Storage/`). |

Notes:
- At least one `--object` or `--uuid` is required.
- Always pass `-a`: the default `~/assets.csv` is not expanded and is rejected as missing. The `-o` default is only accepted if that volume is mounted.

### ami_file_sync.py

Command: `ami_file_sync` · Needs: rsync · Settings: none

Checks a list of file paths for a set of AMI IDs and, optionally, copies the matching files. The IDs come either from a SPEC export (`-s`; only rows with `migration_status` "Migrated" are used, IDs from `ref_ami_id`) or from a plain list (`--ids`; a CSV with an `id` column). The path list is a text or CSV file with one file path per line. In `check` mode the script prints how many IDs were found and lists the ones that were not. In `rsync` mode it copies each matching path whose name ends with one of the given extensions to the output folder with rsync.

```bash
ami_file_sync --ids /path/to/ids.csv -p /path/to/path_list.csv -o /path/to/destination -m rsync -f flac mp4
```

| Option | What it does |
|---|---|
| `-s`, `--spec` | SPEC AMI export: a CSV of AMI IDs with migration status. Use this or `--ids`. |
| `--ids` | CSV with a single column of AMI IDs (header `id`). Use this or `-s`. |
| `-p`, `--pathlist` | **Required.** File listing file paths, one per line. |
| `-o`, `--output` | **Required.** Destination folder for copied files (must be given even in `check` mode). |
| `-m`, `--mode` | **Required.** `check` or `rsync`. |
| `-f`, `--filetypes` | File endings to copy in `rsync` mode (for example `flac mp4`). Needed for `rsync` mode. |

### migrated_media_file_checker.py

Command: `migrated_media_file_checker` · Needs: none · Settings: none

Finds migrated objects that have no files. It takes the IDs marked "Migrated" in a SPEC export, compares them with the IDs found in a list of filenames, prints how many were found and missing, and writes the missing IDs to a CSV file (one per line, no header).

```bash
migrated_media_file_checker -f /path/to/files.csv -s /path/to/spec.csv -o /path/to/missing_ids.csv
```

| Option | What it does |
|---|---|
| `-f`, `--files` | **Required.** List of media filenames, one per line, no header. |
| `-s`, `--spec` | **Required.** SPEC export with `ref_ami_id` and `migration_status` columns. |
| `-o`, `--output` | **Required.** CSV file for the missing IDs. |

Notes:
- Only filenames starting with the `mao_` prefix (for example `mao_123456_v01_pm.mkv`) are recognized; IDs in files with other prefixes are not counted as found.

### analyze_files.py

Command: `analyze_files` · Needs: none · Settings: none

Summarizes a file listing, such as a bucket listing or a list of file paths. Each line can be a path or filename, or an `aws s3 ls`-style line (date, time, size, filename). It prints the number of unique six-digit IDs, counts of FLAC, MP4, JSON and all media files, the number of filenames that do not follow the `prefix_123456_` pattern, and discrepancies: FLAC files without a matching MP4, MP4 files without a JSON, and JSON files without an MP4 (with up to five examples of MP4s missing JSON). Nothing is written to disk.

```bash
analyze_files -i /path/to/listing.txt
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** CSV or text file with one file per line. |

## Trello

### trello_card_creator.py

Command: `trello_card_creator` · Needs: none · Settings: `TRELLO_API_KEY`, `TRELLO_TOKEN`, `TRELLO_BENJAMIN_LIST_ID`

Creates a new card on Trello. It asks for a card name and an optional description, then adds the card to the list named by `TRELLO_BENJAMIN_LIST_ID`. It has no options.

```bash
trello_card_creator
```

Notes:
- The card is created on the live board as soon as you enter the name and description.

### trello_engineer_notifier.py

Command: `trello_engineer_notifier` · Needs: none · Settings: `TRELLO_API_KEY`, `TRELLO_TOKEN`, `NYPL_MPL_BOARD_ID`, and per engineer `TRELLO_<NAME>_LIST_ID`, `TRELLO_<NAME>_USERNAME`, `TRELLO_<NAME>_MEMBER_ID`

Hands a production card to an engineer. It finds the card on the production board (`NYPL_MPL_BOARD_ID`), moves it to the bottom of that engineer's list, posts a comment that @-mentions the engineer, and adds them as a member of the card. The engineer name is matched to environment variables in upper case (for example `-e smith` uses `TRELLO_SMITH_LIST_ID`).

```bash
trello_engineer_notifier -c "MDR1234 Box 5" -e smith
```

| Option | What it does |
|---|---|
| `-c`, `--card` | **Required.** The card to move. Despite the help text ("Card ID"), this is the card's name, matched exactly but ignoring upper/lower case. |
| `-e`, `--engineer` | **Required.** Engineer name, used to look up their list, username and member ID. |

Notes:
- This moves and comments on live Trello cards immediately.
- If the comment step fails after the card has moved, the script stops with an error and the engineer is not added to the card.

### trello_list_ids.py

Command: `trello_list_ids` · Needs: none · Settings: `TRELLO_API_KEY`, `TRELLO_TOKEN`

A read-only lookup for setting up the other Trello scripts. It asks for a board ID, then prints the name and ID of every list on that board, and the name, username and ID of every board member. It has no options.

```bash
trello_list_ids
```

### trello_mdr_aggregator.py

Command: `trello_mdr_aggregator` · Needs: none · Settings: `TRELLO_API_KEY`, `TRELLO_TOKEN`, `NYPL_MPL_BOARD_ID`, `MPS_QUALITY_CONTROL_BOARD_ID`

A read-only progress report on MDR projects. It reads every card on the production board and the quality-control board, groups cards by the MDR number at the start of the card name, and shows where each project's cards sit (board and list) and what percent have reached QC. Projects with all cards in QC are hidden. On-hold lists are highlighted. Single-card projects are listed alphabetically; multi-card projects are ranked by percent in QC. The same report is saved as `MDR_Active_Report_<date_time>.csv` on your Desktop. It has no options.

```bash
trello_mdr_aggregator
```

Notes:
- Only projects that have at least one card on the production board are included.

### trello_qcqueue_mover.py

Command: `trello_qcqueue_mover` · Needs: none · Settings: `TRELLO_API_KEY`, `TRELLO_TOKEN`, `TRELLO_QCQUEUE_LIST_ID`, `IN_HOUSE_QC_INBOX_LIST_ID`

Moves every card in the QC queue list (`TRELLO_QCQUEUE_LIST_ID`) to the in-house QC inbox list (`IN_HOUSE_QC_INBOX_LIST_ID`), even when the two lists are on different boards. It has no options and does not ask for confirmation.

```bash
trello_qcqueue_mover
```

Notes:
- This moves all cards in the source list on the live boards as soon as it runs.

## Reports

### ami_collections_digitization_reporter.py

Command: `ami_collections_digitization_reporter` · Needs: Java + FileMaker JDBC driver (not needed with `--input_csv`) · Settings: `FM_SERVER`, `AMI_DATABASE`, `AMI_DATABASE_USERNAME`, `AMI_DATABASE_PASSWORD`

Makes a PDF report of AMI digitization by SPEC collection, for sharing with curatorial divisions. It reads digitized-item records (vendor and in-house) from the AMI database, or from a saved CSV, and produces a title page, a bar chart of recent monthly activity, and tables ranking collections by items digitized over the reporting period. The PDF is saved on your Desktop as `Digitized_AMI_Items_[<division>_]<start month>_to_present.pdf`. The database is only read.

```bash
ami_collections_digitization_reporter --all -o /path/to/ami_data.csv
ami_collections_digitization_reporter -d MSS --input_csv /path/to/ami_data.csv
```

| Option | What it does |
|---|---|
| `-d`, `--division` | Report on one division: `DAN`, `MSS`, `MUS + RHA`, `SCH`, `THE + TOFT`. Default: all divisions together. |
| `--all` | Make a separate report for each of the five divisions. |
| `--recent_months` | Months shown in the recent-activity chart. Default 3. |
| `--overall_months` | Months covered by the overall listing. Default 18. |
| `--input_csv` | Read data from this CSV instead of the database. |
| `-o`, `--output` | Also save the data fetched from the database as a CSV here (ignored with `--input_csv`). |
| `--media_type` | Limit the report to `audio`, `video`, `film` or `data`. |

Notes:
- Quote `MUS + RHA` and `THE + TOFT` on the command line, e.g. `-d "MUS + RHA"`.

### digitization_performance_tracker.py

Command: `digitization_performance_tracker` · Needs: Java + FileMaker JDBC driver (not needed with `--input_csv`) · Settings: `FM_SERVER`, `AMI_DATABASE`, `AMI_DATABASE_USERNAME`, `AMI_DATABASE_PASSWORD`

Makes a PDF of digitization production statistics from the AMI database (or a saved CSV): monthly output per engineer, totals by format, media type, division, project type and equipment, total duration and file size. By default it covers the current calendar year of in-house work. The PDF is saved on your Desktop with a name based on the scope, for example `Digitization_Report_Fiscal_Year_<year>.pdf` or `Combined_AMI_Digitization_Report_<year>.pdf`. The database is only read.

```bash
digitization_performance_tracker -f
digitization_performance_tracker -p FY24 -c -o /path/to/fy24_data.csv
```

| Option | What it does |
|---|---|
| `-f`, `--fiscal` | Organize by fiscal year instead of calendar year. |
| `-e`, `--engineer` | Only include these engineers (one or more last names). |
| `-H`, `--historical` | Include all years, not just the current one. |
| `-p`, `--previous-fiscal` | Report on the previous fiscal year (`-p` alone) or a named one (e.g. `-p FY23`). A plain year such as `-p 2020` selects that calendar year. |
| `--vendor` | Use vendor-digitized records only. |
| `-c`, `--combined` | Use both vendor and in-house records. |
| `--input_csv` | Read data from this CSV instead of the database. |
| `-o`, `--output` | Also save the data fetched from the database as a CSV here. |

### append_eoy_report_intro.py

Command: `append_eoy_report_intro` · Needs: Python package PyPDF2 · Settings: none

Puts an introduction (cover letter, summary) in front of a statistics PDF, such as the end-of-year report from `digitization_performance_tracker`. All pages of the intro come first, followed by all pages of the statistics PDF, saved as a new file. The input files are not changed.

```bash
append_eoy_report_intro --intro /path/to/intro.pdf -s /path/to/stats.pdf -o /path/to/combined.pdf
```

| Option | What it does |
|---|---|
| `--intro` | **Required.** The introductory PDF. |
| `-s`, `--stats` | **Required.** The statistics PDF. |
| `-o`, `--output` | Output PDF. Default: the stats file name with `_w_Intro` added, on your Desktop. |

### media_metrics_aggregator.py

Command: `media_metrics_aggregator` · Needs: none · Settings: none

Calculates typical sizes and durations by format, for planning storage and digitization. It reads a CSV exported from the AMI database (needs the columns `source.object.format`, `asset.referenceFilename`, `technical.durationMilli.measure`, `technical.fileSize.measure`), groups files by physical object (the filename up to `_v`), adds up file sizes per object, and writes a CSV with each format's average duration (HH:MM:SS.mmm) and average file size per object (in binary units such as GiB, and in GB).

```bash
media_metrics_aggregator -i /path/to/amidb_export.csv -o /path/to/format_averages.csv
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Input CSV. |
| `-o`, `--output` | **Required.** Output CSV. |

Notes:
- Known issue: some audio formats are left out of the totals.
- If a required column is missing, the script prints a message and writes nothing.

### migration_status_reporter.py

Command: `migration_status_reporter` · Needs: Java + FileMaker JDBC driver · Settings: `FM_SERVER`, `AMI_DATABASE`, `AMI_DATABASE_USERNAME`, `AMI_DATABASE_PASSWORD`

Lists items with migration exceptions or capture issues. It reads `tbl_metadata` from the AMI database (ID, migration exceptions, capture issue notes and categories, issue type, engineer, format, object type), cleans and combines the issue fields, drops records with no issues, sorts by exception and issue type, and saves `migration_status_<date>.csv` on your Desktop. The database is only read. Fetching takes a few minutes.

```bash
migration_status_reporter -e smith jones
```

| Option | What it does |
|---|---|
| `-e`, `--engineer` | Only include these engineers (one or more last names). |

### markdown_linter.py

Command: `markdown_linter` · Needs: none · Settings: none

Checks a Markdown file (written for NYPL's digital asset specifications) for formatting problems and prints them with line numbers: skipped heading levels, missing blank lines before headings, repeated blank lines, anchor names that are duplicated or not in kebab-case, table-of-contents links with no matching anchor, table rows with the wrong number of columns, tab indents and `-` bullets, and sample filenames that do not follow the `division_..._pm` pattern. With `-o`, it also writes a cleaned copy that fixes the spacing, list and anchor problems. The input file is not changed.

```bash
markdown_linter -i /path/to/spec.md -o /path/to/spec_clean.md
```

| Option | What it does |
|---|---|
| `-i`, `--input` | **Required.** Markdown file to check. |
| `-o`, `--output` | Write a cleaned copy to this file. |
