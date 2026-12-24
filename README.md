# z486 custom MiSTer database

Downloader database for the latest z486 cores. A GitHub Actions workflow rebuilds `db.json` daily (and on manual run) from:

- nand2mario/z486_MiSTer latest release: `z486_*.rbf`, plus `boot0.rom` and `boot1.rom`
- https://p2i-lab.com/486/: `z486dx2k_*.rbf` and `z486fast*_*.rbf`

Cores go to `_Unstable/_custom/`. Boot ROMs go to `games/Z486/`.

Add to `downloader.ini` (replace kronicd/mister_update_neat):

```ini
[z486_custom]
db_url = https://raw.githubusercontent.com/kronicd/mister_update_neat/main/db.json
```
