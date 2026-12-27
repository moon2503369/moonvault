# Security Policy

## Supported versions

| Version | Security fixes |
| --- | --- |
| 18.x | Yes |
| < 18 | No |

This is a hobby project. Fixes are provided on a best-effort basis.

## Security architecture

- **Local only by default.** The server listens on `127.0.0.1`. It is not reachable from the LAN or the internet unless you publish it yourself.
- **Remote access** from a phone is meant to go through Tailscale (`tailscale serve`), which provides HTTPS inside your private network. Do not use `tailscale funnel` or port forwarding.
- **Access gate.** A random password is generated on first start. Signing in sets an `HttpOnly`, `SameSite=Strict` session cookie. Write requests also need a custom header. Actions such as quitting or choosing folders are refused for forwarded (remote) requests.
- **Optional encryption.** File contents can be encrypted in the browser with AES-256-GCM (key derived with PBKDF2) before they are stored.

## What is not protected

- Encryption is **off by default**. Chats, file names and folder names are never encrypted.
- One password, one user: anyone who has it has full access. The session stays valid until the password changes.
- The password is stored in plain text in `PASSWORT.txt` inside the data folder.
- A linked PC folder is readable by everyone who is signed in.
- Anyone with access to your Windows account can read the unencrypted data.
- The project has **not been security audited**.

## Reporting a vulnerability

Please do **not** open a public issue. Report privately through [GitHub Security Advisories](https://github.com/moon2503369/moonvault/security/advisories/new). Include the version, the steps to reproduce and the impact. Never include real passwords or personal files.
