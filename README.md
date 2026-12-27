<p align="center">
  <img src="logo.jpg" alt="Moon Vault logo" width="160">
</p>

<h1 align="center">Moon Vault</h1>

<p align="center">Your own private vault for files, links and notes to yourself, shared between a Windows PC and an iPhone.<br>No cloud account, no subscription.</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-v18-4b45a8" alt="Version v18">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/platform-Windows%20%7C%20iPhone-blue" alt="Windows and iPhone">
</p>

## Features

- **Vault:** folders, favorites, search, multi‑file download, folder import and a read‑only linked PC folder
- **Encryption:** optional AES‑256‑GCM for the whole vault or single folders (derived with PBKDF2)
- **Chat with yourself:** pictures, favorites, detected and custom categories
- **4K Studio:** crop, Lanczos upscaling, background removal, video and audio tools
- **Desktop:** own window, system tray, portable version and installer
- **English and German** user interface

## Screenshots
<p align="center">
  <img src="docs/screenshots/desktop.png" alt="Moon Vault on the desktop" width="760">
</p>
<p align="center">
  <img src="docs/screenshots/iphone.png" alt="Moon Vault in a phone-sized view" width="300">
</p>

| Chat | 4K Studio |
| --- | --- |
| ![Chat](docs/chat.jpg) | ![4K Studio](docs/studio.jpg) |

| Studio tools | Security |
| --- | --- |
| ![Studio tools](docs/studio-tools.jpg) | ![Security](docs/security.jpg) |

<sub>Screenshots show demo data, taken in Chromium. The phone view is emulated.</sub>

## Quick start

**Ready-made programs:** get `MoonVault-Setup.exe` or `MoonVault-Portable.exe` from **Releases** or from the latest **Build Windows** run under **Actions**. They are not code-signed, so Windows may show a SmartScreen warning. On first run, allow the application if prompted.

**From source** (Windows 10/11 with Python 3):

1. Run `build-exe.cmd` and start `dist\MoonVault.exe`, or run `py server.py` and open `http://localhost:8787`.
2. The password is in `MoonVaultData\PASSWORT.txt` (in your home folder; next to the program for the portable version).

**iPhone:** install [Tailscale](https://tailscale.com) on both devices, run `tailscale serve --bg 8787` on the PC and open the shown `https://...ts.net` address in Safari.

**Linux server:** copy the files to `~/moonvault`, set `YOUR_USER` in `deploy/moonvault.service`, copy it to `/etc/systemd/system/` and run `sudo systemctl enable --now moonvault`.

## Optional tools for the 4K Studio
Video and audio editing needs [ffmpeg](https://ffmpeg.org). AI upscaling uses [Real-ESRGAN ncnn](https://github.com/xinntao/Real-ESRGAN) (`realesrgan-ncnn-vulkan` with its `models` folder), AI cut-out uses `rembg`. Put them in `MoonVaultData/tools` or on your PATH. They are not included and keep their own licenses.

## Limitations
- Built for one user. Read [SECURITY.md](SECURITY.md) before storing important data.
- A lost passphrase cannot be recovered. There is no offline sync and no automatic backup.
- Automated tests ran on Linux. Try it on your own devices first.

## License
[MIT](LICENSE). Parts of this code were written with AI assistance.
