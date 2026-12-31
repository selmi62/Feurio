"""Install, check or remove the current user's FeurioSync logon task."""
import sys, os, subprocess, shutil, tempfile, json
from pathlib import Path
from xml.sax.saxutils import escape
import xml.etree.ElementTree as ET
import sync

TASK = 'FeurioSync'
DEST = Path(r'\\server\CDArchiv\db_personal.cdb')
EXE = Path(sys.executable).with_name('pythonw.exe')
WORK = sync.ROOT
FILE = WORK/'sync.py'
TOOLS = Path(os.environ['SystemRoot'])/'System32'


def task(*args,check=True):
    return subprocess.run([str(TOOLS/'schtasks.exe'),*args],check=check)


def definition():
    import csv
    data = subprocess.check_output([TOOLS/'whoami.exe','/user','/fo','csv','/nh'])
    sid = next(csv.reader(data.decode('oem').splitlines()))[1]
    xml = f'''<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
<RegistrationInfo><Description>FeurioSync - Manueller Feurio-Import</Description></RegistrationInfo>
<Triggers><LogonTrigger><Enabled>true</Enabled><UserId>{sid}</UserId></LogonTrigger></Triggers>
<Principals><Principal id="User"><UserId>{sid}</UserId><LogonType>InteractiveToken</LogonType><RunLevel>LeastPrivilege</RunLevel></Principal></Principals>
<Settings><MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
<DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries><StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
<StartWhenAvailable>true</StartWhenAvailable><ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
<RestartOnFailure><Interval>PT1M</Interval><Count>3</Count></RestartOnFailure></Settings>
<Actions Context="User"><Exec><Command>{escape(str(EXE))}</Command><Arguments>-B "{escape(str(FILE))}"</Arguments>
<WorkingDirectory>{escape(str(WORK))}</WorkingDirectory></Exec></Actions></Task>'''
    ET.fromstring(xml.encode('utf-16'))
    return xml


def main():
    if '--remove' in sys.argv:
        raw=subprocess.check_output([TOOLS/'schtasks.exe','/Query','/TN',TASK,'/XML'])
        root=ET.fromstring(raw if b'\x00' in raw else raw.decode('oem'))
        if root.findtext('.//{*}Arguments') != f'-B "{FILE}"':
            raise RuntimeError('Unbekannte Aufgabe')
        task('/End','/TN',TASK,check=False)
        task('/Delete','/TN',TASK,'/F')
        print('Aufgabe entfernt. Sicherungen und Einstellungen bleiben erhalten.')
        return
    if sys.version_info < (3,10) or not EXE.is_file():
        raise RuntimeError('Python ab 3.10 mit pythonw.exe erforderlich')
    xml=definition()
    src=sync.SOURCE
    dst=DEST
    print('Quelle:',src,'Ziel:',dst)
    _,source=sync.parse(src.read_bytes())
    _,target=sync.parse(dst.read_bytes())
    sync.require(target.keys() <= source.keys(), 'Auf dem PC fehlen CDs. Erst Sicherungen vergleichen.')
    print('CDs auf PC und Server:',len(source),len(target))
    print('Vorpruefung erfolgreich.')
    if '--check' in sys.argv:
        return
    if task('/Query','/TN',TASK,check=False).returncode==0:
        raise RuntimeError('Aufgabe bereits vorhanden. Vor einem Update Entfernen.cmd starten.')
    if input('Aufgabe einrichten? JA eingeben: ').strip().upper()!='JA':
        return
    WORK.mkdir(exist_ok=True)
    for old in (FILE,WORK/'config.json'):
        if old.exists():
            shutil.copy2(old,old.with_name(old.name+'.'+sync.uuid.uuid4().hex+'.bak'))
    shutil.copyfile(Path(__file__).with_name('sync.py'),FILE)
    (WORK/'config.json').write_text(json.dumps(dict(source=str(src),target=str(dst),local=False)),encoding='utf-8')
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'task.xml'
        f.write_text(xml,encoding='utf-16')
        task('/Create','/TN',TASK,'/XML',str(f))
    task('/Run','/TN',TASK)
    print('FeurioSync gestartet. Protokoll:',WORK/'sync.log')


if __name__=='__main__':
    main()
