
name: Build Video Review Pro

on:
  workflow_dispatch:
  push:
    branches:
      - main

jobs:
  build:
    runs-on: windows-latest

    steps:
      - name: Checkout Repository
        uses: actions/checkout@v4

      - name: Setup Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Install VLC
        run: choco install vlc -y --no-progress

      - name: Install Requirements
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Build EXE
        shell: powershell
        run: |
          $VLC = "$env:ProgramFiles\VideoLAN\VLC"

          if (!(Test-Path "$VLC\libvlc.dll")) {
            throw "VLC DLL not found"
          }

          python -m PyInstaller `
            --noconfirm `
            --clean `
            --windowed `
            --onedir `
            --contents-directory "." `
            --name VideoReviewPro `
            --collect-all PySide6 `
            --add-data "$VLC;VLC" `
            main.py

      - name: Create ZIP
        shell: powershell
        run: |
          Compress-Archive `
            -Path "dist/VideoReviewPro/*" `
            -DestinationPath "VideoReviewPro.zip" `
            -Force

      - name: Upload Artifact
        uses: actions/upload-artifact@v4
        with:
          name: VideoReviewPro-Windows
          path: VideoReviewPro.zip
          if-no-files-found: error
