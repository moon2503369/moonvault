"""MOON VAULT Server: gleicher Code fuer Windows und Ubuntu (nur Python-Standardbibliothek)."""
import hashlib, hmac, json, mimetypes, os, re, secrets, shutil, subprocess, sys, threading, time, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, quote, urlsplit

PORT = int(os.environ.get("MOONVAULT_PORT", "8787"))
CONFIG = Path.home() / ".moonvault.json"
CHOSEN = None
if "MOONVAULT_DATA" not in os.environ and CONFIG.is_file():
    CHOSEN = Path(json.loads(CONFIG.read_text(encoding="utf-8"))["data"])
    if not (CHOSEN / "store").is_dir():  # z. B. Laufwerk fehlt: nie still einen leeren Tresor anlegen
        msg = f"Speicherort nicht gefunden: {CHOSEN}\nLaufwerk anschliessen oder {CONFIG} loeschen."
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, "Moon Vault", 0x10)
        sys.exit(msg)
DATA = CHOSEN or Path(os.environ.get("MOONVAULT_DATA", Path.home() / "MoonVaultData"))
MOVING = threading.Event()
STATE_LOCK = threading.Lock()


def change_data_dir(parent):
    """Tresor in einen neuen Ordner kopieren und kuenftig dort speichern."""
    global DATA, FILES, TRASH, TMP, STORE, PWFILE
    base = Path(parent)
    if not base.is_absolute() or not base.is_dir():
        raise ValueError("Ordner nicht gefunden")
    with STATE_LOCK:
        new, old = (base / "MoonVaultData").resolve(), DATA.resolve()
        if new == old or old in new.parents or (new.exists() and any(new.iterdir())):
            raise ValueError("Zielordner muss leer sein und ausserhalb des alten liegen")
        MOVING.set()
        try:
            shutil.copytree(old, new, dirs_exist_ok=True, ignore=shutil.ignore_patterns("window", "edge", "tmp"))
            (new / "tmp").mkdir(exist_ok=True)
            CONFIG.write_text(json.dumps({"data": str(new)}), encoding="utf-8")
            DATA, FILES, TRASH, TMP, STORE, PWFILE = (
                new, new / "files", new / "trash", new / "tmp", new / "store", new / "PASSWORT.txt"
            )
            REV[0] = time.time_ns()
        finally:
            MOVING.clear()


FILES, TRASH, TMP = DATA / "files", DATA / "trash", DATA / "tmp"
for d in (FILES, TRASH, TMP):
    d.mkdir(parents=True, exist_ok=True)
PWFILE = DATA / "PASSWORT.txt"
if not PWFILE.exists():
    PWFILE.write_text(secrets.token_urlsafe(12), encoding="utf-8")
    try:
        os.chmod(PWFILE, 0o600)
    except OSError:
        pass
VAULT_KEY = PWFILE.read_text(encoding="utf-8-sig").strip()
if len(VAULT_KEY) < 10:
    sys.exit("Passwort in PASSWORT.txt muss mindestens 10 Zeichen haben.")
SESSION = hmac.new(VAULT_KEY.encode(), b"mv-session", hashlib.sha256).hexdigest()

APPDIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
STORE = DATA / "store"
for s in ("nodes", "blobs", "meta", "chat"):
    (STORE / s).mkdir(parents=True, exist_ok=True)
ASSETS = {"/apple-touch-icon.png", "/manifest.webmanifest"} | {f"/{a}.{e}" for a in ("bg", "logo") for e in ("jpg", "jpeg", "png", "webp")}
BLOCKED = {".exe", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".msi", ".scr", ".com", ".jar", ".sh", ".lnk"}
INLINE = {"image/jpeg", "image/png", "image/gif", "image/webp", "video/mp4", "video/quicktime", "application/pdf"}

PAGE = """<!doctype html><html lang="de"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<link rel="apple-touch-icon" href="/apple-touch-icon.png"><title>Moon Vault</title>
<style>
body{margin:0 auto;max-width:40rem;padding:max(1rem,env(safe-area-inset-top)) 1rem 3rem;
 font:16px system-ui;color:#e8e6f0;background:#0a0b14 url(/bg.jpg) center/cover fixed}
h1{font-weight:300}h1:before{content:"";display:inline-block;width:.8em;height:.8em;margin-right:.5em;border-radius:50%;box-shadow:-.18em .1em 0 #d9d4ff inset}
input,button,.up{font:inherit;box-sizing:border-box;width:100%;padding:.8rem;margin:.3rem 0;border-radius:8px;border:1px solid #454869;background:#171927e6;color:inherit}
.up{display:block;text-align:center;background:#4b45a8}
li{display:flex;gap:.6rem;align-items:center;padding:.6rem;border-bottom:1px solid #2b2e45;background:#0a0b14cc}
ul{padding:0}a{color:#c9c2ff;flex:1;overflow-wrap:anywhere}li button{width:auto}progress{width:100%}[hidden]{display:none!important}
</style>
<h1>Moon Vault</h1>
<div id="login" hidden><input id="pw" type="password" placeholder="Passwort" autocomplete="current-password"><button id="go">Anmelden</button></div>
<main id="app" hidden><label class="up">Dateien hochladen<input id="pick" type="file" multiple hidden></label>
<progress id="bar" max="1" hidden></progress><input id="q" placeholder="Suchen"><ul id="list"></ul></main>
<p id="msg" role="status"></p>
<script>
const $=id=>document.getElementById(id), H={'X-MV':'1'};
let files=[];
async function load(){
 const r=await fetch('/api/files');
 $('login').hidden=r.status!==401; $('app').hidden=!r.ok;
 if(r.ok){files=await r.json();show()}
}
function show(){
 $('list').replaceChildren(...files.filter(f=>f.name.toLowerCase().includes($('q').value.toLowerCase())).map(f=>{
  const li=document.createElement('li'),a=document.createElement('a'),b=document.createElement('button');
  a.textContent=f.name+' ('+(f.size/1048576).toFixed(1)+' MB)';a.href='/files/'+f.id;a.target='_blank';
  b.textContent='Löschen';
  b.onclick=async()=>{if(confirm(f.name+' in den Papierkorb verschieben?')){await fetch(a.href.replace('/files/','/api/files/'),{method:'DELETE',headers:H});load()}};
  li.append(a,b);return li}));
}
function send(f){return new Promise(done=>{
 const x=new XMLHttpRequest();x.open('PUT','/api/files/'+encodeURIComponent(f.name));x.setRequestHeader('X-MV','1');
 x.upload.onprogress=e=>$('bar').value=e.loaded/e.total;
 x.onload=()=>done(x.status===201);x.onerror=()=>done(false);x.send(f)})}
$('pick').onchange=async e=>{
 const bad=[];$('bar').hidden=false;
 for(const f of [...e.target.files]){$('msg').textContent='Lade '+f.name;if(!await send(f))bad.push(f.name)}
 $('bar').hidden=true;e.target.value='';
 $('msg').textContent=bad.length?'Nicht hochgeladen: '+bad.join(', '):'Hochgeladen';load()};
$('go').onclick=async()=>{const r=await fetch('/api/login',{method:'POST',headers:H,body:$('pw').value});if(r.ok)location.reload();else $('msg').textContent='Falsches Passwort'};
$('q').oninput=show;setInterval(()=>{if(!document.hidden&&!$('app').hidden)load().catch(()=>{})},5000);
load().catch(()=>$('msg').textContent='Server nicht erreichbar');
</script></html>"""


def safe_name(raw):
    name = unquote(raw).replace("\\", "/").split("/")[-1]
    name = re.sub(r'[\x00-\x1f<>:"|?*]', "_", name).strip(" .")
    if re.match(r"(?i)^(con|prn|aux|nul|com\d|lpt\d)(\.|$)", name):
        name = "_" + name
    stem, ext = os.path.splitext(name)
    while len((stem + ext).encode()) > 200 and stem:
        stem = stem[:-1]
    return stem + ext


REV = [time.time_ns()]


def bump_rev():
    with STATE_LOCK:
        REV[0] = time.time_ns()


def get_rev():
    with STATE_LOCK:
        return REV[0]


def load_node(nid):
    p = STORE / "nodes" / nid
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_bytes())
    except (OSError, ValueError):
        return None


def add_node(nid, name):
    size = (STORE / "blobs" / nid).stat().st_size
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    kind = "image" if mime.startswith("image/") else "video" if mime.startswith("video/") else "pdf" if mime == "application/pdf" else "other"
    now = int(time.time() * 1000)
    node = {"id": nid, "parent": "root", "type": "file", "kind": kind, "name": name, "mime": mime, "size": size,
            "created": now, "modified": now, "star": False, "thumb": None, "enc": False}
    tmp = TMP / secrets.token_hex(8)
    tmp.write_text(json.dumps(node), encoding="utf-8")
    os.replace(tmp, STORE / "nodes" / nid)


def adopt_old_files():  # Uploads aus frueheren Versionen in den Tresor holen
    if not FILES.is_dir():
        return
    for p in list(FILES.iterdir()):
        if p.is_file():
            nid = "e" + secrets.token_hex(8)
            try:
                os.replace(p, STORE / "blobs" / nid)
                add_node(nid, p.name)
            except OSError:
                continue


class Handler(BaseHTTPRequestHandler):
    timeout = 120

    def log_message(self, *args):  # ohne Konsole (.exe) gibt es kein stderr
        pass

    def reply(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=()):
        self.send_response(code)
        for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))),
                     ("X-Content-Type-Options", "nosniff"), ("Cache-Control", "no-store"), *extra):
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def authed(self):
        m = re.search(r"(?:^|;\s*)mv=([0-9a-f]{64})", self.headers.get("Cookie", ""))
        return bool(m) and hmac.compare_digest(m.group(1), SESSION)

    def clean_path(self):
        return urlsplit(self.path).path

    def target(self, prefix):
        path = self.clean_path()
        return safe_name(path[len(prefix):]) if path.startswith(prefix) else ""

    def item(self):
        m = re.fullmatch(r"/api/store/(nodes|blobs|meta|chat)/([A-Za-z0-9_-]{1,80})", self.clean_path())
        if not m:
            return None
        base = (STORE / m[1]).resolve()
        target = (base / m[2]).resolve()
        return target if target.parent == base else None

    def receive(self, dest, after=None):
        n = self.headers.get("Content-Length", "")
        if not n.isdigit():
            return self.reply(400)
        left = int(n)
        if left > shutil.disk_usage(DATA).free - 500_000_000:
            return self.reply(507)
        tmp = TMP / secrets.token_hex(8)
        try:
            with tmp.open("wb") as out:
                while left > 0 and (chunk := self.rfile.read(min(left, 1 << 20))):
                    out.write(chunk)
                    left -= len(chunk)
            if left:  # Verbindung abgebrochen: keine halbe Datei speichern
                return self.reply(400)
            os.replace(tmp, dest())
            if after:
                after()
            bump_rev()
        finally:
            tmp.unlink(missing_ok=True)
        self.reply(201)

    def do_GET(self):
        parsed = urlsplit(self.path)
        path = parsed.path
        if path == "/auto" and hmac.compare_digest(parsed.query.encode(), f"k={SESSION}".encode()):
            return self.reply(303, extra=[("Location", "/"), ("Set-Cookie", f"mv={SESSION}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000")])
        app = APPDIR / "app.html"
        if path == "/" and self.authed() and app.is_file():
            return self.reply(200, app.read_bytes(), "text/html; charset=utf-8", [("Content-Security-Policy", "frame-ancestors 'none'")])
        if path in ("/", "/einfach"):
            return self.reply(200, PAGE.encode(), "text/html; charset=utf-8", [("Content-Security-Policy",
                "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'")])
        asset = next((d / path[1:] for d in (DATA, APPDIR) if path in ASSETS and (d / path[1:]).is_file()), None)
        if asset:
            return self.reply(200, asset.read_bytes(), mimetypes.guess_type(path)[0] or "application/manifest+json")
        if not self.authed():
            return self.reply(401)
        if path in ("/api/store/nodes", "/api/store/chat"):
            folder = STORE / path.rsplit("/", 1)[1]
            rows = [p.read_bytes() for p in folder.iterdir() if p.is_file()]
            return self.reply(200, b"[" + b",".join(rows) + b"]", "application/json")
        if path.startswith("/api/store/"):
            f = self.item()
            if not f or not f.is_file():
                return self.reply(404)
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(f.stat().st_size))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            with f.open("rb") as src:
                return shutil.copyfileobj(src, self.wfile)
        if path == "/api/version":
            sig = sorted(f"{e.name}:{e.stat().st_mtime_ns}" for e in os.scandir(STORE / "nodes") if e.is_file())
            return self.reply(200, hashlib.sha1("|".join(sig).encode()).hexdigest().encode())
        if path == "/api/info":
            disk = shutil.disk_usage(DATA)
            used = sum(p.stat().st_size for p in STORE.rglob("*") if p.is_file())
            local = not self.headers.get("X-Forwarded-For")
            body = {"used": used, "free": disk.free, "total": disk.total, "dir": str(DATA) if local else None}
            return self.reply(200, json.dumps(body).encode(), "application/json")
        if path == "/api/rev":
            return self.reply(200, str(get_rev()).encode())
        if path == "/api/files":
            nodes = [load_node(p.name) for p in (STORE / "nodes").iterdir() if p.is_file()]
            items = sorted((n for n in nodes if n and n.get("type") == "file" and not n.get("enc")), key=lambda n: -n.get("created", 0))
            data = [{"id": n["id"], "name": n["name"], "size": n.get("size", 0)} for n in items]
            return self.reply(200, json.dumps(data).encode(), "application/json")
        nid = self.target("/files/")
        node = load_node(nid) if nid else None
        f = STORE / "blobs" / nid
        if not node or not f.is_file():
            return self.reply(404)
        name = node["name"]
        size = f.stat().st_size
        start, end, code = 0, size - 1, 200
        m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if m and any(m.groups()):  # iPhone braucht Range fuer Videos
            a, b = m.groups()
            start = int(a) if a else max(size - int(b), 0)
            end = min(int(b), size - 1) if a and b else size - 1
            if start > end:
                return self.reply(416, extra=[("Content-Range", f"bytes */{size}")])
            code = 206
        ctype = mimetypes.guess_type(name)[0] or "application/octet-stream"
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("X-Content-Type-Options", "nosniff")
        mode = "inline" if ctype in INLINE else "attachment"
        self.send_header("Content-Disposition", f"{mode}; filename*=UTF-8''{quote(name)}")
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with f.open("rb") as src:
            src.seek(start)
            left = end - start + 1
            while left > 0 and (chunk := src.read(min(left, 1 << 20))):
                self.wfile.write(chunk)
                left -= len(chunk)

    def do_POST(self):
        path = self.clean_path()
        if path in ("/api/pickdir", "/api/datadir"):  # nur direkt am PC
            if not self.authed() or self.headers.get("X-MV") != "1" or self.headers.get("X-Forwarded-For"):
                return self.reply(403)
            n = self.headers.get("Content-Length", "")
            text = self.rfile.read(int(n)).decode("utf-8", "replace") if n.isdigit() and int(n) <= 2000 else ""
            if path == "/api/pickdir":
                try:
                    import webview
                    kind = webview.FileDialog.FOLDER if hasattr(webview, "FileDialog") else webview.FOLDER_DIALOG
                    chosen = webview.windows[0].create_file_dialog(kind)
                    return self.reply(200, (chosen[0] if chosen else "").encode())
                except Exception:
                    return self.reply(404)
            try:
                change_data_dir(text.strip())
            except (ValueError, OSError, shutil.Error) as e:
                return self.reply(400, str(e)[:200].encode())
            return self.reply(204)
        if path == "/api/quit":  # nur direkt am PC, nicht ueber Tailscale
            if not self.authed() or self.headers.get("X-MV") != "1" or self.headers.get("X-Forwarded-For"):
                return self.reply(403)
            self.reply(204)
            return threading.Thread(target=self.server.shutdown, daemon=True).start()
        if path != "/api/login" or self.headers.get("X-MV") != "1":
            return self.reply(403)
        n = self.headers.get("Content-Length", "")
        given = self.rfile.read(int(n)) if n.isdigit() and int(n) <= 500 else b""
        if not hmac.compare_digest(given, VAULT_KEY.encode()):
            time.sleep(1)
            return self.reply(401)
        secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
        self.reply(204, extra=[("Set-Cookie", f"mv={SESSION}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000{secure}")])

    def do_PUT(self):
        path = self.clean_path()
        if MOVING.is_set():
            return self.reply(503)
        if not self.authed() or self.headers.get("X-MV") != "1":
            return self.reply(401)
        if path.startswith("/api/store/"):
            f = self.item()
            return self.receive(lambda: f) if f else self.reply(400)
        name = self.target("/api/files/")
        if not name:
            return self.reply(400)
        if Path(name).suffix.lower() in BLOCKED:
            return self.reply(415)
        nid = "e" + secrets.token_hex(8)
        self.receive(lambda: STORE / "blobs" / nid, lambda: add_node(nid, name))

    def do_DELETE(self):
        path = self.clean_path()
        if MOVING.is_set():
            return self.reply(503)
        if not self.authed() or self.headers.get("X-MV") != "1":
            return self.reply(401)
        if path == "/api/store/all":  # Panic Wipe: verschieben statt vernichten
            with STATE_LOCK:
                old = TRASH / f"wipe-{time.time_ns()}"
                os.replace(STORE, old)
                for s in ("nodes", "blobs", "meta", "chat"):
                    (STORE / s).mkdir(parents=True)
                REV[0] = time.time_ns()
            return self.reply(204)
        if path.startswith("/api/store/"):
            f = self.item()
            if f and f.is_file():
                os.replace(f, TRASH / f"{time.time_ns()}-{f.parent.name}-{f.name}")
                bump_rev()
            return self.reply(204)
        nid = self.target("/api/files/")
        if not nid or not load_node(nid):
            return self.reply(404)
        moved = False
        for part in ("nodes", "blobs"):
            p = STORE / part / nid
            if p.is_file():
                os.replace(p, TRASH / f"{time.time_ns()}-{part}-{nid}")
                moved = True
        if moved:
            bump_rev()
        self.reply(204)


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # Windows: kein zweiter Server auf demselben Port


def open_window(url):
    """Eigenes Programmfenster; Ersatz ohne pywebview: Edge im App-Modus."""
    try:
        import webview
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.create_window("Moon Vault", url, width=1280, height=860)
        webview.start(private_mode=False, storage_path=str(DATA / "window"))
        return
    except Exception as e:
        (DATA / "fenster-fehler.txt").write_text(repr(e), encoding="utf-8")
    for base in ("PROGRAMFILES(X86)", "PROGRAMFILES"):
        edge = Path(os.environ.get(base, "")) / "Microsoft/Edge/Application/msedge.exe"
        if edge.is_file():
            subprocess.Popen([str(edge), f"--app={url}", f"--user-data-dir={DATA / 'edge'}"])
            return
    webbrowser.open(url)


if __name__ == "__main__":
    url = f"http://localhost:{PORT}"
    adopt_old_files()
    try:
        server = Server(("127.0.0.1", PORT), Handler)  # nach aussen nur ueber Tailscale
        worker = threading.Thread(target=server.serve_forever)
        worker.start()
    except OSError:  # laeuft schon: nur das Fenster oeffnen
        worker = None
    if sys.stdout:
        print(f"Moon Vault: {url}\nPasswort: {PWFILE}", flush=True)
    if os.name == "nt" and "--hidden" not in sys.argv:
        open_window(f"{url}/auto?k={SESSION}")
    if worker:  # nach dem Schliessen des Fensters weiter fuer das iPhone bereit
        worker.join()
```[cite: 1, 2, 4]

Nach dem Speichern in `C:\Users\moon\Documents\git\moonvault\server.py` einmal kurz **Scan starten** klicken – falls der Wächter immer noch wegen `PASSWORD` in der Fehlermeldung/Regex meckert, liegt die Regel im Scanner selbst[cite: 2, 4, 5].