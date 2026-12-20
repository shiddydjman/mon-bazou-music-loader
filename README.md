# Mon Bazou Music Loader

Add your own music to the Mon Bazou in-game CD player. Pick your songs, click
"Load Into Game", and it converts them to .ogg and puts them in the game's
CDPlayer folder for you.

## Download
Go to the **Releases** page (right side of this page), download
`MonBazouMusicLoader.exe`, and double click it. No install needed.

Windows may show "Windows protected your PC". Click **More info**, then
**Run anyway**. This happens with most small unsigned apps. The full source
code is in this repo if you want to check it.

## How to use
1. Open the app and click the add-songs box to pick your music files.
2. Click **Load Into Game**.
3. In Mon Bazou: load your save, press Esc, and click **LOAD** next to
   "CD Player". Then press the CD button on any in-game radio.

Default folder: `C:\Users\<you>\AppData\LocalLow\Santa Goat\Mon Bazou\CDPlayer`
You can change it in Settings.

## Run from source
    pip install -r requirements.txt
    python mon_bazou_music_loader.py

## Disclaimer
Unofficial fan tool, not affiliated with Santa Goat or Mon Bazou.
Only use music you own or have the rights to use.
