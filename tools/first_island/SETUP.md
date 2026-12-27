# Setup problems

## start.cmd doesn't open

Open VS Code, click Terminal and New Terminal at the top, and paste this:

```
curl.exe --ssl-revoke-best-effort -L -o "$env:TEMP\start.cmd" https://github.com/BLHS-CS-Club/First-Island/releases/download/download/start.cmd; & "$env:TEMP\start.cmd"
```

## You're on a different computer

Your code is only saved on the computer you used. Before you leave, copy your folder to Google Drive. It's `CS-Club\First-Island\first` in your user folder, next to Downloads.

On the new computer, open `start.cmd`, use the same nickname, and copy your `island.py` and `lighthouse.py` back in.

## You have your own laptop

If you have Git and Python, clone this repo in VS Code and type `.\play` in the terminal.
