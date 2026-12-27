"""MOON VAULT Server: gleicher Code fuer Windows und Ubuntu (nur Python-Standardbibliothek)."""
import hashlib, hmac, urllib.request, json, mimetypes, os, re, secrets, shutil, subprocess, sys, threading, time, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, unquote, quote, urlsplit

for _e, _m in ((".webp", "image/webp"), (".png", "image/png"), (".jpg", "image/jpeg"), (".jpeg", "image/jpeg"), (".heic", "image/heic"),
               (".mp4", "video/mp4"), (".mov", "video/quicktime"), (".mp3", "audio/mpeg"), (".pdf", "application/pdf")):
    mimetypes.add_type(_m, _e)  # Windows liefert sonst teils falsche Typen


def safe_replace(src, dst):
    """Windows sperrt Dateien, die gerade gelesen werden: kurz warten und erneut versuchen."""
    for attempt in range(40):
        try:
            return os.replace(src, dst)
        except PermissionError:
            if attempt == 39:
                raise
            time.sleep(0.05)


def read_all(folder):
    for f in folder.iterdir():
        try:
            yield f.read_bytes()
        except OSError:  # zwischenzeitlich geloescht
            continue


PORT = int(os.environ.get("MOONVAULT_PORT", "8787"))
CONFIG = Path.home() / ".moonvault.json"
CHOSEN = None
# Portable Variante: Daten liegen neben der EXE (z. B. auf dem USB-Stick)
PORTABLE = bool(getattr(sys, "frozen", False)) and "portable" in Path(sys.executable).stem.lower() and "MOONVAULT_DATA" not in os.environ
if "MOONVAULT_DATA" not in os.environ and not PORTABLE and CONFIG.is_file():
    CHOSEN = Path(json.loads(CONFIG.read_text(encoding="utf-8"))["data"])
    if not (CHOSEN / "store").is_dir():  # z. B. Laufwerk fehlt: nie still einen leeren Tresor anlegen
        msg = f"Speicherort nicht gefunden: {CHOSEN}\nLaufwerk anschliessen oder {CONFIG} loeschen."
        if os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, msg, "Moon Vault", 0x10)
        sys.exit(msg)
DATA = CHOSEN or Path(os.environ.get("MOONVAULT_DATA", Path.home() / "MoonVaultData"))
MOVING = threading.Event()


if PORTABLE:
    DATA = Path(sys.executable).parent / "MoonVaultData"


def linked_root():
    try:
        root = Path((DATA / "linked.txt").read_text(encoding="utf-8").strip())
        return root if root.is_absolute() and root.is_dir() else None
    except OSError:
        return None


def linked_path(rel):
    root = linked_root()
    if not root:
        return None
    root = root.resolve()
    target = (root / rel).resolve()
    parts = Path(rel).parts
    if (target != root and root not in target.parents) or any(x.startswith(".") for x in parts):
        return None
    return target


def change_data_dir(parent):
    """Tresor in einen neuen Ordner kopieren und kuenftig dort speichern."""
    global DATA, FILES, TRASH, TMP, STORE, PWFILE
    if PORTABLE:
        raise ValueError("Portable version keeps its data next to the program")
    base = Path(parent)
    if not base.is_absolute() or not base.is_dir():
        raise ValueError("Ordner nicht gefunden")
    new, old = (base / "MoonVaultData").resolve(), DATA.resolve()
    if new == old or old in new.parents or (new.exists() and any(new.iterdir())):
        raise ValueError("Zielordner muss leer sein und ausserhalb des alten liegen")
    MOVING.set()
    try:
        shutil.copytree(old, new, dirs_exist_ok=True, ignore=shutil.ignore_patterns("window", "edge", "tmp"))
        (new / "tmp").mkdir(exist_ok=True)
        CONFIG.write_text(json.dumps({"data": str(new)}), encoding="utf-8")
        DATA, FILES, TRASH, TMP, STORE, PWFILE = new, new / "files", new / "trash", new / "tmp", new / "store", new / "PASSWORT.txt"
    finally:
        MOVING.clear()


FILES, TRASH, TMP = DATA / "files", DATA / "trash", DATA / "tmp"
for d in (FILES, TRASH, TMP):
    d.mkdir(parents=True, exist_ok=True)
PWFILE = DATA / "PASSWORT.txt"
if not PWFILE.exists():
    PWFILE.write_text(secrets.token_urlsafe(12), encoding="utf-8")
    os.chmod(PWFILE, 0o600)
PASSWORD = PWFILE.read_text(encoding="utf-8-sig").strip()
if len(PASSWORD) < 10:
    sys.exit("Passwort in PASSWORT.txt muss mindestens 10 Zeichen haben.")
SESSION = hmac.new(PASSWORD.encode(), b"mv-session", hashlib.sha256).hexdigest()

APPDIR = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
STORE = DATA / "store"
for s in ("nodes", "blobs", "meta", "chat"):
    (STORE / s).mkdir(parents=True, exist_ok=True)
ASSETS = {"/apple-touch-icon.png", "/manifest.webmanifest"} | {f"/{a}.{e}" for a in ("bg", "logo") for e in ("jpg", "jpeg", "png", "webp")}
BLOCKED = {".exe", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".msi", ".scr", ".com", ".jar", ".sh", ".lnk"}
INLINE = {"image/jpeg", "image/png", "image/gif", "image/webp", "video/mp4", "video/quicktime", "application/pdf"}

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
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
<div id="login" hidden><input id="pw" type="password" placeholder="Password" autocomplete="current-password"><button id="go">Sign in</button></div>
<main id="app" hidden><label class="up">Upload files<input id="pick" type="file" multiple hidden></label>
<progress id="bar" max="1" hidden></progress><input id="q" placeholder="Search"><ul id="list"></ul></main>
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
  b.textContent='Delete';
  b.onclick=async()=>{if(confirm(f.name+' – move to trash?')){await fetch(a.href.replace('/files/','/api/files/'),{method:'DELETE',headers:H});load()}};
  li.append(a,b);return li}));
}
function send(f){return new Promise(done=>{
 const x=new XMLHttpRequest();x.open('PUT','/api/files/'+encodeURIComponent(f.name));x.setRequestHeader('X-MV','1');
 x.upload.onprogress=e=>$('bar').value=e.loaded/e.total;
 x.onload=()=>done(x.status===201);x.onerror=()=>done(false);x.send(f)})}
$('pick').onchange=async e=>{
 const bad=[];$('bar').hidden=false;
 for(const f of [...e.target.files]){$('msg').textContent='Uploading '+f.name;if(!await send(f))bad.push(f.name)}
 $('bar').hidden=true;e.target.value='';
 $('msg').textContent=bad.length?'Not uploaded: '+bad.join(', '):'Uploaded';load()};
$('go').onclick=async()=>{const r=await fetch('/api/login',{method:'POST',headers:H,body:$('pw').value});if(r.ok)location.reload();else $('msg').textContent='Wrong password'};
if(localStorage.getItem('mvLang')==='de'){document.documentElement.lang='de';$('pw').placeholder='Passwort';$('go').textContent='Anmelden';$('q').placeholder='Suchen';$('pick').parentNode.firstChild.textContent='Dateien hochladen'}
$('q').oninput=show;setInterval(()=>{if(!document.hidden&&!$('app').hidden)load().catch(()=>{})},5000);
load().catch(()=>$('msg').textContent='Server not reachable');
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


REV = [time.time_ns()]  # aendert sich bei jeder Aenderung, die Geraete fragen danach


JOB = threading.Lock()


def adopt(src, name):
    ident = "u-" + secrets.token_hex(10)
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    kind = "image" if mime.startswith("image/") else "video" if mime.startswith("video/") else "other"
    now, size = int(time.time() * 1000), src.stat().st_size
    safe_replace(src, STORE / "blobs" / ident)
    node = {"id": ident, "parent": "root", "type": "file", "kind": kind, "name": name, "mime": mime,
            "size": size, "created": now, "modified": now, "star": False, "enc": False}
    tmp = TMP / ident
    tmp.write_text(json.dumps(node), encoding="utf-8")
    safe_replace(tmp, STORE / "nodes" / ident)
    REV[0] += 1
# nur echte Mediencontainer lesen: keine Playlists, die auf andere Dateien zeigen
SAFE_IN = ["-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mp3,wav,flac,ogg,aac,gif,png_pipe,jpeg_pipe,webp_pipe"]
FFMPEG = {"compress": ([], "-c:v libx264 -crf 28 -preset medium -c:a aac -b:a 128k", ".mp4"),
          "mp4": ([], "-c:v libx264 -crf 20 -c:a aac", ".mp4"),
          "scale720": ([], "-vf scale=-2:720 -c:v libx264 -crf 23 -c:a aac", ".mp4"),
          "trim": ([], "-c:v libx264 -crf 20 -c:a aac", ".mp4"),
          "mute": ([], "-an -c:v libx264 -crf 20", ".mp4"),
          "rotate": ([], "-vf transpose=1 -c:v libx264 -crf 20 -c:a aac", ".mp4"),
          "audio": ([], "-vn -c:a libmp3lame -b:a 192k", ".mp3"),
          "mp3": ([], "-vn -c:a libmp3lame -b:a 128k", ".mp3"),
          "frame": ([], "-frames:v 1", ".png")}


def find_tool(name):
    local = DATA / "tools" / (name + (".exe" if os.name == "nt" else ""))
    return str(local) if local.is_file() else shutil.which(name)


def run_tool(job):
    ident, op = str(job.get("id", "")), job.get("op")
    if not re.fullmatch(r"\w[\w.-]{0,80}", ident):
        raise ValueError("Unknown file")
    node = json.loads((STORE / "nodes" / ident).read_bytes())
    src = STORE / "blobs" / ident
    if node.get("enc"):
        raise ValueError("Encrypted files cannot be processed")
    if op in FFMPEG:
        exe, (_, args, ext) = find_tool("ffmpeg"), FFMPEG[op]
    else:
        exe = find_tool({"ai": "realesrgan-ncnn-vulkan", "rembg": "rembg"}.get(op, "-"))
        ext = ".png"
    if not exe:
        raise ValueError("Tool not installed on the PC")
    audio = op == "trim" and node.get("mime", "").startswith("audio/")
    if audio:
        ext = ".mp3"
    out = TMP / (secrets.token_hex(8) + ext)
    pic = None
    if op in FFMPEG:
        start, end = max(float(job.get("from") or 0), 0), max(float(job.get("to") or 0), 0)
        cut = (["-ss", str(start)] if start and op in ("trim", "frame") else []) + (["-t", str(end - start)] if op == "trim" and end > start else [])
        cmd = [exe, "-nostdin", "-y", *SAFE_IN, *cut, "-i", str(src), *("-vn -c:a libmp3lame -b:a 192k" if audio else args).split(), str(out)]
    else:  # diese Werkzeuge brauchen eine Dateiendung
        pic = TMP / (secrets.token_hex(8) + (Path(node["name"]).suffix.lower() if Path(node["name"]).suffix.lower() in (".png", ".jpg", ".jpeg", ".webp") else ".png"))
        shutil.copyfile(src, pic)
        if op == "ai":
            model = "realesrgan-x4plus-anime" if job.get("style") == "art" else "realesrgan-x4plus"
            cmd = [exe, "-i", str(pic), "-o", str(out), "-n", model]
        else:
            cmd = [exe, "i", str(pic), str(out)]
    try:
        done = subprocess.run(cmd, capture_output=True, timeout=3600, cwd=str(Path(exe).parent),
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if done.returncode or not out.is_file():
            raise ValueError("Processing failed (unsupported file?)")
        adopt(out, f"{Path(node['name']).stem}_{op}{ext}")
    finally:
        out.unlink(missing_ok=True)
        if pic:
            pic.unlink(missing_ok=True)


def free_path(folder, name):
    p, n = folder / name, 2
    while p.exists():
        p = folder / f"{Path(name).stem} ({n}){Path(name).suffix}"
        n += 1
    return p


def load_node(nid):
    try:
        return json.loads((STORE / "nodes" / nid).read_bytes())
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
    safe_replace(tmp, STORE / "nodes" / nid)


def adopt_old_files():  # Uploads aus frueheren Versionen in den Tresor holen
    for p in list(FILES.iterdir()):
        if p.is_file():
            nid = "e" + secrets.token_hex(8)
            safe_replace(p, STORE / "blobs" / nid)
            add_node(nid, p.name)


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

    def target(self, prefix):
        path = urlsplit(self.path).path
        return safe_name(path[len(prefix):]) if path.startswith(prefix) else ""

    def item(self):
        m = re.fullmatch(r"/api/store/(nodes|blobs|meta|chat)/(\w[\w.-]{0,80})", self.path)
        return STORE / m[1] / m[2] if m else None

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
            safe_replace(tmp, dest())
            if after:
                after()
            REV[0] += 1
        finally:
            tmp.unlink(missing_ok=True)
        self.reply(201)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/auto" and hmac.compare_digest(urlsplit(self.path).query.encode(), f"k={SESSION}".encode()):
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
            rows = list(read_all((STORE / path.rsplit("/", 1)[1])))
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
        if path == "/api/version":  # aendert sich bei jeder Aenderung im Tresor
            sig = sorted(f"{e.name}:{e.stat().st_mtime_ns}" for e in os.scandir(STORE / "nodes"))
            return self.reply(200, hashlib.sha1("|".join(sig).encode()).hexdigest().encode())
        if path == "/api/info":
            disk = shutil.disk_usage(DATA)
            used = sum(p.stat().st_size for p in STORE.rglob("*") if p.is_file())
            local = not self.headers.get("X-Forwarded-For")
            body = {"used": used, "free": disk.free, "total": disk.total, "dir": str(DATA) if local else None}
            return self.reply(200, json.dumps(body).encode(), "application/json")
        if path == "/api/tools":
            have = {"ffmpeg": bool(find_tool("ffmpeg")), "ai": bool(find_tool("realesrgan-ncnn-vulkan")), "rembg": bool(find_tool("rembg"))}
            return self.reply(200, json.dumps(have).encode(), "application/json")
        if path == "/api/rev":
            return self.reply(200, str(REV[0]).encode())
        if path == "/api/files":
            nodes = [load_node(p.name) for p in (STORE / "nodes").iterdir()]
            items = sorted((n for n in nodes if n and n.get("type") == "file" and not n.get("enc")), key=lambda n: -n.get("created", 0))
            data = [{"id": n["id"], "name": n["name"], "size": n.get("size", 0)} for n in items]
            return self.reply(200, json.dumps(data).encode(), "application/json")
        query = parse_qs(urlsplit(self.path).query)
        rel = query.get("p", [""])[0]
        if path == "/api/linked":
            root, here = linked_root(), linked_path(rel)
            entries = []
            if here and here.is_dir():
                for x in sorted(here.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:500]:
                    try:
                        if not x.name.startswith(".") and linked_path(str(x.relative_to(root.resolve()))):
                            entries.append({"name": x.name, "dir": x.is_dir(), "size": x.stat().st_size})
                    except OSError:
                        continue
            body = {"root": root.name if root else "", "entries": entries, "local": not self.headers.get("X-Forwarded-For")}
            return self.reply(200, json.dumps(body).encode(), "application/json")
        if path == "/api/linkedfile":
            f = linked_path(rel)
            return self.send_file(f, f.name) if f and f.is_file() else self.reply(404)
        nid = self.target("/files/")
        node = load_node(nid) if nid else None
        f = STORE / "blobs" / nid
        if not node or not f.is_file():
            return self.reply(404)
        name = node["name"]
        return self.send_file(f, name)

    def send_file(self, f, name):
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
        if self.path == "/api/link":  # nur direkt am PC
            if not self.authed() or self.headers.get("X-MV") != "1" or self.headers.get("X-Forwarded-For"):
                return self.reply(403)
            n = self.headers.get("Content-Length", "")
            text = self.rfile.read(int(n)).decode("utf-8", "replace").strip() if n.isdigit() and int(n) <= 2000 else ""
            if text:
                root, data = Path(text), DATA.resolve()
                if not root.is_absolute() or not root.is_dir():
                    return self.reply(400, b"Folder not found")
                root = root.resolve()
                if root == data or root in data.parents or data in root.parents or root == Path(root.anchor):
                    return self.reply(400, b"This folder would expose the vault or the whole drive")
            (DATA / "linked.txt").write_text(text, encoding="utf-8")
            return self.reply(204)
        if self.path == "/api/tool":
            if not self.authed() or self.headers.get("X-MV") != "1":
                return self.reply(401)
            n = self.headers.get("Content-Length", "")
            if MOVING.is_set() or not n.isdigit() or int(n) > 2000 or not JOB.acquire(blocking=False):
                return self.reply(503, b"Busy, try again later")
            try:
                run_tool(json.loads(self.rfile.read(int(n))))
            except (ValueError, OSError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as e:
                return self.reply(400, str(e)[:150].encode())
            finally:
                JOB.release()
            return self.reply(204)
        if self.path in ("/api/pickdir", "/api/datadir"):  # nur direkt am PC
            if not self.authed() or self.headers.get("X-MV") != "1" or self.headers.get("X-Forwarded-For"):
                return self.reply(403)
            n = self.headers.get("Content-Length", "")
            text = self.rfile.read(int(n)).decode("utf-8", "replace") if n.isdigit() and int(n) <= 2000 else ""
            if self.path == "/api/pickdir":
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
            REV[0] += 1
            return self.reply(204)
        if self.path in ("/api/quit", "/api/window"):  # nur direkt am PC, nicht ueber Tailscale
            if not self.authed() or self.headers.get("X-MV") != "1" or self.headers.get("X-Forwarded-For"):
                return self.reply(403)
            n = self.headers.get("Content-Length", "")
            action = self.rfile.read(int(n)).decode("ascii", "replace") if n.isdigit() and int(n) <= 20 else ""
            if self.path == "/api/quit":
                action = "quit"
            if action == "show" and not UI["window"]:
                return self.reply(404)
            run = {"show": show_window, "hide": hide_window, "quit": quit_app}.get(action)
            if not run:
                return self.reply(400)
            self.reply(204)
            return threading.Thread(target=run).start()
        if self.path != "/api/login" or self.headers.get("X-MV") != "1":
            return self.reply(403)
        n = self.headers.get("Content-Length", "")
        given = self.rfile.read(int(n)) if n.isdigit() and int(n) <= 500 else b""
        if not hmac.compare_digest(given, PASSWORD.encode()):
            time.sleep(1)
            return self.reply(401)
        secure = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
        self.reply(204, extra=[("Set-Cookie", f"mv={SESSION}; Path=/; HttpOnly; SameSite=Strict; Max-Age=31536000{secure}")])

    def do_PUT(self):
        if MOVING.is_set():
            return self.reply(503)
        if not self.authed() or self.headers.get("X-MV") != "1":
            return self.reply(401)
        if self.path.startswith("/api/store/"):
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
        if MOVING.is_set():
            return self.reply(503)
        if not self.authed() or self.headers.get("X-MV") != "1":
            return self.reply(401)
        REV[0] += 1
        if self.path == "/api/store/all":  # Panic Wipe: verschieben statt vernichten
            old = TRASH / f"wipe-{time.time_ns()}"
            safe_replace(STORE, old)
            for s in ("nodes", "blobs", "meta", "chat"):
                (STORE / s).mkdir(parents=True)
            return self.reply(204)
        if self.path.startswith("/api/store/"):
            f = self.item()
            if f and f.is_file():
                if self.headers.get("X-Purge") == "1":  # Klartext nach dem Verschluesseln nicht im Papierkorb lassen
                    f.unlink()
                else:
                    safe_replace(f, TRASH / f"{time.time_ns()}-{f.parent.name}-{f.name}")
            return self.reply(204)
        nid = self.target("/api/files/")
        if not nid or not load_node(nid):
            return self.reply(404)
        for part in ("nodes", "blobs"):
            if (STORE / part / nid).is_file():
                safe_replace(STORE / part / nid, TRASH / f"{time.time_ns()}-{part}-{nid}")
        self.reply(204)


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"  # Windows: kein zweiter Server auf demselben Port


UI = {"window": None, "tray": None, "quit": False, "server": None}


def show_window():
    if UI["window"]:
        UI["window"].show()
        UI["window"].restore()


def hide_window():
    if UI["window"]:
        UI["window"].hide() if UI["tray"] else UI["window"].minimize()


def quit_app():
    UI["quit"] = True
    if UI["tray"]:
        UI["tray"].stop()
    if UI["window"]:
        UI["window"].destroy()
    if UI["server"]:
        UI["server"].shutdown()


def ask_close():
    try:
        shown = UI["window"].evaluate_js("typeof window.mvClose === 'function' ? (window.mvClose(), true) : false")
    except Exception:
        shown = False
    if not shown:  # z. B. auf der Anmeldeseite: Windows-Dialog
        import ctypes
        answer = ctypes.windll.user32.MessageBoxW(0, "Moon Vault beenden? / Quit Moon Vault?\n\nJa/Yes: beenden / quit\nNein/No: im Infobereich weiterlaufen / keep in tray", "Moon Vault", 0x40023)
        if answer == 6:
            quit_app()
        elif answer == 7:
            hide_window()


def on_closing():
    if UI["quit"]:
        return True
    threading.Thread(target=ask_close, daemon=True).start()  # eigener Thread, sonst blockiert das Fenster
    return False


def start_tray():
    try:
        import pystray
        from PIL import Image
        menu = pystray.Menu(pystray.MenuItem("Öffnen / Open", lambda: show_window(), default=True),
                            pystray.MenuItem("Beenden / Quit", lambda: quit_app()))
        UI["tray"] = pystray.Icon("moonvault", Image.open(APPDIR / "apple-touch-icon.png"), "Moon Vault", menu)
        UI["tray"].run_detached()
    except Exception as e:
        UI["tray"] = None
        (DATA / "fenster-fehler.txt").write_text("tray: " + repr(e), encoding="utf-8")


def show_running(url):
    """Laeuft Moon Vault schon, dessen Fenster nach vorn holen."""
    try:
        request = urllib.request.Request(url + "/api/window", b"show", {"X-MV": "1", "Cookie": "mv=" + SESSION})
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=3) as answer:
            return answer.status == 204
    except OSError:
        return False


def open_window(url, hidden=False, owner=True):
    """Eigenes Programmfenster; Ersatz ohne pywebview: Edge im App-Modus."""
    try:
        import webview
        webview.settings["ALLOW_DOWNLOADS"] = True
        window = webview.create_window("Moon Vault", url, width=1280, height=860, hidden=hidden)
        if owner:
            UI["window"] = window
            window.events.closing += on_closing
            start_tray()
            if hidden and not UI["tray"]:
                window.show()
        webview.start(private_mode=False, storage_path=str(DATA / "window"))
        if owner and UI["tray"] and not UI["quit"]:
            UI["tray"].stop()
        return
    except Exception as e:
        UI["window"] = None
        (DATA / "fenster-fehler.txt").write_text(repr(e), encoding="utf-8")
    if hidden:
        return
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
        UI["server"] = server
    except OSError:  # laeuft schon
        worker = None
    if sys.stdout:
        print(f"Moon Vault: {url}\nPasswort: {PWFILE}", flush=True)
    hidden = "--hidden" in sys.argv
    if os.name == "nt" and (worker or (not hidden and not show_running(url))):
        open_window(f"{url}/auto?k={SESSION}", hidden, owner=bool(worker))
    if worker:  # ohne Fenster weiter fuer das iPhone bereit
        worker.join()
