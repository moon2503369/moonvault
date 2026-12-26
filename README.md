# Moon Vault
A self-hosted personal vault for files, links and notes-to-self, shared between a Windows PC and an iPhone. The user interface is in German.

## Features
File vault with folders, favorites and search; chat with yourself (chat list with pictures); multi-file download; selectable storage folder; chat favorites and automatic categories; image studio (crop, resize, sharpen); optional AES-256-GCM file encryption; sync between devices.

## Requirements
- Windows 10/11 with Python 3 (to run or build), or Linux with Python 3.9+
- For phone access: [Tailscale](https://tailscale.com) on both devices

## Setup
**Windows:** run `build-exe.cmd`, then start `dist\MoonVault.exe` (a desktop shortcut is created). Or run `py server.py` and open `http://localhost:8787`.

**Linux server:** copy the files to `~/moonvault`, replace `YOUR_USER` in `deploy/moonvault.service`, then:

    sudo cp deploy/moonvault.service /etc/systemd/system/
    sudo systemctl daemon-reload
    sudo systemctl enable --now moonvault

**iPhone:** on the host run `tailscale serve --bg 8787`, then open the shown `https://...ts.net` address in Safari.

On first start a random password is written to `MoonVaultData/PASSWORT.txt` in your home directory. Data never lives in the repository.

Optional: put your own `bg.jpg`, `logo.jpg` or `apple-touch-icon.png` into `MoonVaultData` to replace the placeholders.

## Limitations and security
- Built for **one user**. Everyone with the password has full access.
- Never expose it to the public internet (no port forwarding, no `tailscale funnel`). It has not been security audited.
- Files are stored unencrypted unless you enable encryption. Chat messages, names and thumbnails are never encrypted.
- The app window logs in through a local URL that contains a session token. Sessions stay valid until the password changes.
- The app loads whole files into memory. For large videos use `/einfach`.
- The host must be running for other devices to reach it. There is no offline sync and no backup.

`tools/migrate-console.js` exports data from the old browser-only version (paste it into that page's console).

## License
MIT, see `LICENSE`.

## Note
Parts of this code were written with AI assistance.
