"""Feurio Sync for Windows. No third-party dependencies."""
from pathlib import Path
import os, re, hashlib, collections, sys, time, json, logging, logging.handlers
import subprocess, tempfile, uuid, datetime, argparse, msvcrt

ROOT = Path(os.environ['LOCALAPPDATA'])/'FeurioSync'
SOURCE = ROOT.parent/'VirtualStore/Program Files (x86)/Feurio/db_personal.cdb'
EOL = b'\r\n'
SEP = EOL + b'#'
PREFIX = re.compile(rb'^([AT]:|\d+:[^,]*,[^,]*,[^,]*,)(.*)$')
LOG = logging.getLogger('FeurioSync')

trans=str.maketrans('[]{}','()()')
def balance(t):
    n=0
    for c in t:
        n+=(c=='(')-(c==')')
        if n<0:return False
    return n==0
def upper(m):
    c=m[0]
    u=c.upper()
    return u if len(u)==1 and ord(u)<256 or u in 'ŒŠŽŸ' else c
def clean(s):
    t=s.replace(r'\r\n',' ').translate(trans)
    t=re.sub(r'[/\\]+','-',t)
    t=' '.join(t.split())
    t=re.sub(r'\( +','(',t)
    t=re.sub(r' +\)',')',t)
    t=re.sub(r'(?<!\w)cd\s*(\d{1,2})(?!\w)',r'CD \1',t,flags=re.I)
    t=re.sub(r'\bfeat\.(?=\s|[A-Za-z])\s*','Feat. ',t,flags=re.I)
    if balance(t):
        t=re.sub(r'(^| )Feat\. ([^()]+?)(?= +- | *\(|$)',lambda m:m[1]+'(Feat. '+m[2].strip()+')' if m[2].strip() else m[0],t)
        if not re.search(r"\b(?:to|let|you|i|he|they|we|us|wanna|gonna|don't|my|of|yourself|can|me|will|must|how|still|long|who|never) live$",t,re.I) and not re.fullmatch(r'(?:the|a|to|we|i|you|they|let me|how do i|long) (?:live|remix)',t,re.I):
            t=re.sub(r'(?<=\S)(?: +\- +| +)(Radio Edit|Extended Version|Live|Remix|CD \d{1,2})$',r' (\1)',t,flags=re.I)
    t=re.sub(r'\s*([-–—])\s*',r'\1',t)
    t=re.sub(r'(?<!\S)[^\W\d_]|(?<=[(\-–—"])[^\W\d_]',upper,t)
    t=re.sub(r'\bAc-Dc\b','AC-DC',t,flags=re.I)
    t=re.sub(r'\bCd\b','CD',t)
    t=re.sub(r'\bDj\b','DJ',t)
    return t


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def parse(data):
    require(data.endswith(EOL+b'$'+EOL), 'Unvollständiges Dateiende')
    head, *items = data[:-2].split(SEP)
    require(head.endswith(EOL+b'<LIST>') and items, 'Kein Feurio-Archiv')
    records = {}
    seen = collections.Counter()
    for record in items:
        code, _, body = record.partition(EOL)
        require(re.fullmatch(rb'[a-fA-F0-9]{8,16}(?:,.*)?', code), 'Ungültige CD-Kennung')
        require(body.endswith(EOL+b'$') and body.count(EOL+b'$') == 1, 'CD unvollständig')
        count = re.search(rb'(?m)^R:(\d+)\r$', body)
        track_ids = re.findall(rb'(?m)^(\d+):', body)
        songs = re.findall(rb'(?m)^(\d+):[^,\r\n]*,[^,\r\n]*,[^,\r\n]*,', body)
        require(count and int(count[1]) == len(songs) and songs == track_ids and
                all(int(v)==i for i,v in enumerate(songs)), 'Titelzahl oder Nummerierung ungültig')
        key = (code, seen[code])
        seen[code] += 1
        records[key] = record
    return head, records


def texts(record):
    track = None
    for index,line in enumerate(record.split(EOL)):
        m = PREFIX.fullmatch(line)
        if m:
            if m[1][0:1].isdigit():
                track = int(m[1].split(b':')[0])
                field = b'song'
            else:
                field = m[1]
            yield (track,field),index,m[1],m[2]


def prepare(source, previous):
    head, current = parse(source)
    _, old = parse(previous)
    require(old.keys() <= current.keys(), 'CD fehlt oder Kennung geändert. Abgleich zur Sicherheit gestoppt.')
    changed = 0
    for key, record in current.items():
        before = old.get(key,b'')
        if record == before:
            continue
        original = {k:v for k,_,_,v in texts(before)}
        lines = record.split(EOL)
        for k,i,prefix,value in texts(record):
            if original.get(k) == value:
                continue
            fixed = clean(value.decode('cp1252','surrogateescape')).encode('cp1252','surrogateescape')
            if fixed != value:
                lines[i] = prefix + fixed
                changed += 1
        current[key] = EOL.join(lines)
    result = SEP.join([head,*current.values()])+EOL
    require(parse(result)[1].keys()==current.keys(),'Prüfung der Ausgabe fehlgeschlagen')
    return result, changed, len(current)


def save(path,data,guard):
    # Replace only after a complete read-back on the destination volume.
    f = tempfile.NamedTemporaryFile(dir=path.parent,prefix='.feuriosync-',suffix='.tmp',delete=False)
    temp = Path(f.name)
    try:
        with f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        require(temp.read_bytes()==data, 'Kopie nicht verifiziert')
        guard()
        os.replace(temp,path)
        require(path.read_bytes()==data, 'Zieldatei prüfen')
    finally:
        temp.unlink(missing_ok=True)


def backup(path, raw):
    folder = path.parent/'FeurioSync-Backup'
    folder.mkdir(exist_ok=True)
    name = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'-'+sha(raw)[:12]+'.bak'
    copy = folder/name
    with copy.open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    require(copy.read_bytes()==raw,'Sicherung fehlerhaft')
    return folder


def prune(folder):
    copies = sorted(p for p in folder.iterdir() if re.fullmatch(
        r'\d{8}-\d{6}-\d{6}-[0-9a-f]{12}\.bak',p.name))
    for p in copies[:-5]:
        p.unlink()


def closed():
    r = subprocess.run(['tasklist.exe','/FO','CSV','/NH'],capture_output=True,
                       check=True,timeout=15,creationflags=subprocess.CREATE_NO_WINDOW)
    require(b'.exe"' in r.stdout.lower(),'Prozessliste nicht verfügbar')
    return not re.search(rb'(?im)^"feurio[^"]*\.exe"',r.stdout)


def unchanged(path,data):
    require(path.read_bytes()==data, 'Datei inzwischen verändert. Neuer Versuch folgt.')


def statefile(src, dst):
    tag = sha((str(src)+'|'+str(dst)).lower().encode())[:16]
    return ROOT/(tag+'.json')


def remember(path, state):
    save(path,json.dumps(state).encode(),lambda:None)


def sync(src,dst,local,expected,preview=False):
    require(src.resolve()!=dst.resolve(),'Quelle und Ziel identisch')
    raw = src.read_bytes()
    require(sha(raw)==expected,'Quelle noch nicht stabil')
    prior = dst.read_bytes()
    remote = sha(prior)
    path = statefile(src,dst)
    state = json.loads(path.read_text()) if path.exists() else {}
    require(not state or remote in [state.get('server'),state.get('pending')],
            'Serverdatei separat geändert. Keine automatische Überschreibung.')
    if state.get('raw')==expected and remote==state.get('pending'):
        ready,changes,n = prior,0,len(parse(prior)[1])
    elif raw==prior:
        ready,changes,n = raw,0,len(parse(raw)[1])
    else:
        ready,changes,n = prepare(raw,prior)
    digest = sha(ready)
    LOG.info('%s CDs, %s Textkorrekturen, Serveränderung: %s',n,changes,ready!=prior)
    if preview:
        return False
    stage = {'server':remote,'pending':digest,'raw':expected}
    remember(path,stage)
    if ready != prior:
        folder = backup(dst,prior)
        def server_guard():
            unchanged(src,raw)
            unchanged(dst,prior)
        save(dst,ready,server_guard)
        LOG.info('Serverkopie geprüft: %s',digest)
        prune(folder)
    remember(path,{'server':digest,'pending':digest,'raw':expected})
    if local and ready != raw:
        if not closed():
            LOG.info('Lokale Bereinigung wartet auf das Ende von Feurio.')
            return True
        unchanged(src,raw)
        folder = backup(src,raw)
        def local_guard():
            unchanged(dst,ready)
            unchanged(src,raw)
            require(closed(),'Feurio wurde wieder geöffnet')
        save(src,ready,local_guard)
        LOG.info('Lokale Bereinigung geprüft: %s',digest)
        prune(folder)
    return False


def watch(src,dst,local):
    last = done = None
    waiting = False
    while True:
        try:
            st = src.stat()
            stamp = (st.st_mtime_ns,st.st_size,st.st_ino,st.st_ctime_ns)
            now = time.monotonic()
            if last != stamp or now >= rescan:
                last = stamp
                rescan = now+60
                current = sha(src.read_bytes())
                if current != done:
                    since = now
                    candidate = current
                    waiting = False
                else:
                    candidate = None
            if waiting and closed():
                candidate = done
                since = now-30
            if candidate and now-since >= 30:
                waiting = sync(src,dst,local,candidate)
                done = candidate
                candidate = None
            time.sleep(5)
        except Exception:
            LOG.exception('Abgleich ausgesetzt, erneuter Versuch in 60 Sekunden')
            last = done = None
            waiting = False
            time.sleep(60)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args()
    cfg = json.loads((ROOT/'config.json').read_text(encoding='utf-8-sig'))
    src,dst = Path(cfg['source']),Path(cfg['target'])
    LOG.setLevel(logging.INFO)
    if args.preview:
        LOG.addHandler(logging.StreamHandler())
        sync(src,dst,cfg['local'],sha(src.read_bytes()),True)
        return
    with (ROOT/'sync.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        handler = logging.handlers.RotatingFileHandler(ROOT/'sync.log',maxBytes=500000,backupCount=2,encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
        LOG.addHandler(handler)
        LOG.info('Überwachung gestartet')
        watch(src,dst,cfg['local'])


if __name__ == '__main__':
    main()
