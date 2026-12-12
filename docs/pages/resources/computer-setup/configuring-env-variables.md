---
title: Configuring Environmental Variables for Scripts
layout: default
nav_order: 2
parent: Computer Setup
grand_parent: Resources
---


# Configuring Environmental Variables for Scripts

Certain scripts utilized in our workflows, such as `clean_spec_csv_to_excel.py`, `digitization_performance_tracker.py`, and `fetch_spec_data.py`, require specific environmental variables to be set in your `.zshrc` file to function correctly. These variables typically include API keys, tokens, configuration settings, and database credentials necessary for the scripts to interact with external services like Trello and our two FileMaker databases: the AMI production database and SPEC, our collection management system.

**Setting up Environmental Variables:**

1. **Open your Terminal application.**
2. **Access your `.zshrc` file by typing:**
   ```bash
   open -e ~/.zshrc
   ```
   This command will open your `.zshrc` file in TextEdit. If the file does not exist, it will be created.

3. **Add the required environmental variables.** Below are examples of how you might configure your `.zshrc` for our specific scripts:

   - For `clean_spec_csv_to_excel.py`, which interfaces with Trello:
     ```bash
     export TRELLO_API_KEY='your_trello_api_key'
     export TRELLO_TOKEN='your_trello_token'
     export TRELLO_LIST_ID='your_trello_list_id'
     ```
   - **FileMaker servers**, used by every FileMaker script. Scripts with a `--dev-server` option connect to `FM_DEV_SERVER` instead of `FM_SERVER`:
     ```bash
     export FM_SERVER='<server_ip>'
     export FM_DEV_SERVER='<dev_server_ip>'
     ```
   - **AMI production database**, used by scripts such as `classify_audio.py`, `mediainfo_extractor.py`, `check_fm_media_records.py`, `duplicate_filemaker_records.py`, `filemaker_to_json_validator.py`, and `digitization_performance_tracker.py`:
     ```bash
     export AMI_DATABASE='<database_name>'
     export AMI_DATABASE_USERNAME='<username>'
     export AMI_DATABASE_PASSWORD='<password>'
     ```
   - **SPEC (collection management system)**, used by `fetch_spec_data.py`, `create_media_json.py`, `ami_record_exporter_and_analyzer.py`, `ami_single_collection_processor.py`, and `fetch_and_export_fm_data.py`. These scripts read the username and password from here; `-u`/`-p` on the command line are optional overrides:
     ```bash
     export SPEC_DATABASE='<database_name>'
     export SPEC_LAYOUT='<layout_name>'
     export SPEC_DATABASE_USERNAME='<username>'
     export SPEC_DATABASE_PASSWORD='<password>'
     ```
     These were previously named `FM_DATABASE`, `FM_LAYOUT`, `FM_DATABASE_USERNAME`, and `FM_DATABASE_PASSWORD`. The old names still work, but please rename them in your `.zshrc` when convenient.

4. **Save and close TextEdit.** After adding your variables, save the changes and close the editor.

5. **Apply the changes by typing the following in Terminal:**
   ```bash
   source ~/.zshrc
   ```
   This command reloads your `.zshrc`, applying the new environmental settings.

**Installing and Configuring Java (OpenJDK 11)**

1. **Install OpenJDK 11 using Homebrew**
   ```bash
   brew install openjdk@11
   ```
2. **Add OpenJDK 11 to your environment**
   ```bash
  echo 'export PATH="/usr/local/opt/openjdk@11/bin:$PATH"' >> ~/.zshrc
  echo 'export JAVA_HOME="/usr/local/opt/openjdk@11"' >> ~/.zshrc
   ```

3. **Reload your .zshrc file**
   ```bash
   source ~/.zshrc
   ```
4. **Verify the Java installation**
   ```bash
   java -version
   ```
5. **Install the required jaydebeapi Python package**

For the fetch_and_export_fm_data.py script to work, you need to install the jaydebeapi package for connecting to the FileMaker database through JDBC. You can install it using the following command:
   ```bash
   python3 -m pip install jaydebeapi
   ```

6. Verify the installation by importing jaydebeapi in a Python script or running the following command:

   ```bash
   python3 -c "import jaydebeapi; print('jaydebeapi installed successfully!')"
   ```

**Verification:**

- To verify that the environmental variables are set correctly, you can echo them in the Terminal. For example:
  ```bash
  echo $TRELLO_API_KEY
  ```
  This should display the value you set for the TRELLO_API_KEY variable.

**Troubleshooting:**

- If changes to `.zshrc` do not seem to apply, make sure you have saved the file after editing and run `source ~/.zshrc` again.
- If a script fails to recognize the variables, ensure that there are no typos in your `.zshrc` file and that all variable names are correct.

By setting up these variables as instructed, users will ensure smooth operation of scripts requiring specific configurations, supporting effective digitization and preservation workflows.
