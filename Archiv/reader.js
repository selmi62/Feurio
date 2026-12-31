// Feurio personal database, Windows-1252. Text after the third comma is literal.
function parseFeurio(text) {
    const albums = [];
    let list = false, cd, track, count = 0, seconds = 0;
    function invalid() {
        throw new Error('Ungültiger Datensatz bei CD ' + (albums.length + 1) + '. Feurio schliessen und neu laden.');
    }
    for (const line of text.split(/\r?\n/)) {
        if (!list) {
            if (line === '<LIST>') list = true;
            continue;
        }
        if (!line) continue;
        if (line.startsWith('#')) {
            if (cd || !/^#[\da-f]{8,16}(?:,|$)/i.test(line)) invalid();
            cd = {id: albums.length + 1, tracks: [], A:'', T:'', C:'', X:'', Y:'', F:'0'};
            track = null;
            continue;
        }
        if (!cd) invalid();
        if (line === '$') {
            if (!/^\d+$/.test(cd.R) || +cd.R !== cd.tracks.length) invalid();
            const flags = parseInt(cd.F, 16) || 0;
            cd.kind = flags & 4 ? 'Various' : flags & 2 ? 'Maxi' : 'Interpreten';
            cd.year = Number(cd.Y) || '';
            cd.duration = (+cd.P | 0) / 75;
            if (cd.duration <= 0) cd.duration = cd.tracks.reduce((n,t)=>n+t.duration,0);
            seconds += cd.duration;
            count += cd.tracks.length;
            albums.push(cd);
            cd = null;
            continue;
        }
        const colon = line.indexOf(':');
        if (colon < 1) invalid();
        const key = line.slice(0,colon), value = line.slice(colon+1);
        if (/^\d+$/.test(key)) {
            const match = /^[^,]*,([^,]*),[^,]*,(.*)$/s.exec(value);
            if (!match || +key !== cd.tracks.length) invalid();
            track = {title:match[2], duration: Math.max(0,Number(match[1])||0)/44100,A:'',X:''};
            cd.tracks.push(track);
        } else if (track) {
            if (key === 'A' || key === 'X') track[key] = value;
        } else if (/^[ATCXYFRP]$/.test(key)) cd[key] = value;
    }
    if (!list || cd || !albums.length) invalid();
    return {albums,count,seconds};
}

function archiveRows(parsed) {
    const albums=[], tracks=[];
    for (const cd of parsed.albums) {
        albums.push([cd.id,cd.A,cd.T,cd.C,cd.year||null,cd.X||null,parseInt(cd.F,16)||0,cd.duration,cd.tracks.length,tracks.length]);
        cd.tracks.forEach((t,i)=>tracks.push([cd.id,i+1,t.title,t.A||null,t.X||null,t.duration]));
    }
    return {albums,tracks,statistics:{albums:albums.length,tracks:tracks.length,seconds:parsed.seconds}};
}
if (typeof module !== 'undefined') module.exports = {parseFeurio,archiveRows};
