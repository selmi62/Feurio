"""Feurio Sync for Windows. No third-party dependencies."""
from pathlib import Path
import os, re, hashlib, collections, sys, time, json, logging, logging.handlers
import subprocess, tempfile, uuid, datetime, argparse, msvcrt

ROOT = Path(os.environ['LOCALAPPDATA'])/'FeurioSync'
SOURCE = ROOT.parent/'VirtualStore/Program Files (x86)/Feurio/db_personal.cdb'
EOL = b'\r\n'
SEP = EOL + b'#'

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



def transfer(src, dst, current):
    require(src.resolve()!=dst.resolve(), 'Quelle und Ziel identisch')
    data=src.read_bytes()
    old=dst.read_bytes()
    _, rows=parse(data)
    if data==old:
        return dict(state='same',count=len(rows))
    _, before=parse(old)
    if not before.keys() <= rows.keys():
        return dict(state='missing')
    def guard():
        require(src.read_bytes()==data and dst.read_bytes()==old,'Datenbank inzwischen geändert')
        require(current(),'Auftrag abgelaufen')
    guard()
    backup(dst,old)
    save(dst,data,guard)
    return dict(state='done',count=len(rows),added=len(rows)-len(before))

def watch(src,dst):
    req=dst.with_name('FeurioTouch.request')
    res=dst.with_name('FeurioTouch.status')
    started=time.time()
    seen=None
    while True:
        try:
            if not req.is_file(): continue
            raw=req.read_bytes()
            if raw==seen: continue
            job=json.loads(raw)
            key=job['key']
            if not re.fullmatch('[a-f0-9]{32}',key): continue
            seen=raw
            age=time.time()-job['ts']
            if age>15 or age < -5 or job['ts'] < int(started): continue
            def current():
                return req.read_bytes()==raw and time.time()-job['ts'] < 85
            def publish(**reply):
                save(res,json.dumps(dict(key=key,**reply)).encode(),lambda:require(current(),'Abgelaufen'))
            publish(state='reading')
            try:
                result=transfer(src,dst,current)
            except (ValueError,OSError):
                logging.exception('Import abgebrochen')
                result=dict(state='failed')
            publish(**result)
            logging.info('Manueller Import %s',result)
        except (OSError,ValueError,TypeError,KeyError):
            logging.exception('Auftrag nicht verfügbar')
            time.sleep(10)
        finally:
            time.sleep(3)

if __name__=='__main__':
    cfg=json.loads((ROOT/'config.json').read_text(encoding='utf-8-sig'))
    dst=Path(cfg['target'])
    require(Path(cfg['source'])==SOURCE and dst==Path(r'\\server\CDArchiv\db_personal.cdb'),'Pfade prüfen')
    with (ROOT/'sync.lock').open('a+b') as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s',handlers=[
            logging.handlers.RotatingFileHandler(ROOT/'sync.log',maxBytes=500000,backupCount=2,encoding='utf-8')])
        logging.info('Manueller Modus: warte auf Importtaste')
        watch(SOURCE,dst)
