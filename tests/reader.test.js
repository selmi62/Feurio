const assert = require('node:assert/strict');
const {parseFeurio,archiveRows} = require('../Feurio/reader.js');
const db = [
    '!0','<LIST>','#12345678','A:Test','T:Demo','Y:2026','F:4','R:2','P:225',
    '0:16,44100,0,Titel, mit Komma','A:Änne','1:,88200,75,Zwei','X:Live','$',''
].join('\r\n');
const data = parseFeurio(db);
assert.equal(data.count, 2);
assert.equal(data.seconds, 3);
assert.equal(data.albums[0].tracks[0].title, 'Titel, mit Komma');
assert.equal(data.albums[0].tracks[0].A, 'Änne');
assert.equal(data.albums[0].tracks[1].duration, 2);
assert.equal(data.albums[0].tracks[1].X, 'Live');
const rows=archiveRows(data);
assert.deepEqual(rows.albums[0],[1,'Test','Demo','',2026,null,4,3,2,0]);
assert.deepEqual(rows.tracks[1],[1,2,'Zwei',null,'Live',2]);
for (const bad of ['', db.trim().slice(0,-1), db.replace('R:2','R:3'), db.replace('1:,','3:,'), db.replace('<LIST>','')]) {
    assert.throws(()=>parseFeurio(bad));
}
console.log('Feurio reader OK');
