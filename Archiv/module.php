<?php
declare(strict_types=1);

class HausCDArchiv extends IPSModuleStrict
{
    private const BLOCK = 131072;

    public function Create(): void
    {
        parent::Create();
        $this->RegisterPropertyInteger('CheckSeconds', 0);
        $this->SetVisualizationType(INSTANCE_VISUALIZATION_TYPE_HTML_FULLSCREEN);
        $this->RegisterPropertyString('Title', 'Feurio CD-Archiv');
        $this->RegisterPropertyString('Directory', 'C:/CDArchiv');
        $this->RegisterPropertyString('Database', 'db_personal.cdb');


    }

    public function ApplyChanges(): void
    {
        parent::ApplyChanges();
        $this->SetStatus($this->info() ? 102 : 201);
    }

    private function folder(string $dir): string
    {
        return rtrim(str_replace('\\', '/', trim($dir)), '/') . '/';
    }

    private function info(): ?array
    {
        $dir = $this->ReadPropertyString('Directory');
        $name = $this->ReadPropertyString('Database');
        if (trim($dir) === '' || !preg_match('~^[^/\\\\:]+\.cdb$~iD', $name)) return null;
        $file = $this->folder($dir) . $name;
        clearstatcache(true, $file);
        $stat = @stat($file);
        if (!$stat || !is_file($file) || !$stat['size']) return null;
        $head = @file_get_contents($file, false, null, 0, 4096);
        if (!$head || !preg_match('/^<LIST>\r?$/m', $head)) return null;
        return [$file, $stat['size'], hash('sha256', $stat['mtime'] . ':' . $stat['size'] . ':' . $head)];
    }

    public function GetVisualizationTile(): string
    {
        $html = file_get_contents(__DIR__ . '/archive.html');
        $reader = file_get_contents(__DIR__ . '/reader.js');
        return strtr($html, [
            '/* FEURIO_READER */'=>$reader,
            '/* INTERVAL */60'=>(string)max(0, min(86400, $this->ReadPropertyInteger('CheckSeconds'))),

            '__TITLE__'=>htmlspecialchars($this->ReadPropertyString('Title'), ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')
        ]);
    }

    public function RequestAction(string $Ident, mixed $Value): void
    {
        if ($Ident !== 'Archive' || !is_string($Value) || strlen($Value) > 512) return;
        $request = json_decode($Value, true);
        $id = $request['id'] ?? null;
        if (!is_string($id) || !preg_match('/^[a-z0-9-]{1,80}$/D', $id)) return;
        [$status, $type, $bytes] = $this->readPart($request);
        $this->UpdateVisualizationValue(json_encode([
            'id'=>$id, 'status'=>$status, 'payload'=>base64_encode($bytes)
        ]));
    }

    private function readPart(array $q): array
    {
        if (isset($q['import'])) {
            return [200,'application/json',json_encode($this->importState($q['import']==='start'))];
        }
        $info = $this->info();
        if (!$info) return [503,'',''];
        [$file, $size, $version] = $info;
        if (isset($q['info'])) {
            // Only metadata requests scan the complete file, never individual blocks.
            $digest = @hash_file('sha256', $file);
            if (!$digest || ($this->info()[2] ?? '') !== $version) return [409,'',''];
            return [200,'application/json',json_encode([
                'digest'=>$digest, 'size'=>$size, 'version'=>$version, 'block'=>self::BLOCK,
                'mtime'=>filemtime($file)
            ])];
        }
        $part = $q['teil'] ?? null;
        if (!is_string($part) || !ctype_digit($part) || (int)$part >= ceil($size / self::BLOCK)) return [400,'',''];
        if (($q['v'] ?? '') !== $version) return [409,'',''];
        $offset = (int)$part * self::BLOCK;
        $length = min(self::BLOCK, $size - $offset);
        $bytes = @file_get_contents($file, false, null, $offset, $length);
        if ($bytes === false || strlen($bytes) !== $length || ($this->info()[2] ?? '') !== $version) return [409,'',''];
        return [200,'application/octet-stream',$bytes];
    }

    private function importState(bool $start): array
    {
        $dir=$this->folder($this->ReadPropertyString('Directory'));
        if (strtolower($dir)!=='c:/cdarchiv/' || $this->ReadPropertyString('Database')!=='db_personal.cdb') return ['state'=>'failed'];
        $path=$dir.'FeurioTouch.request';
        $lock='HausCDArchiv.Import';
        if (!IPS_SemaphoreEnter($lock,2000)) return ['state'=>'waiting'];
        try {
            $job=json_decode((string)@file_get_contents($path,false,null,0,512),true);
            $result=json_decode((string)@file_get_contents($dir.'FeurioTouch.status',false,null,0,512),true);
            $age=time()-($job['ts']??0);
            $match=isset($job['key']) && ($result['key']??null)===$job['key'];
            if ($match && $result['state']==='reading' && $age<90) return ['state'=>'reading'];
            if (!$match && $age<18) return ['state'=>'waiting'];
            if (!$start) return $match ? ($result['state']==='reading'?['state'=>'failed']:$result) : ['state'=>'offline'];
            $content=json_encode(['key'=>bin2hex(random_bytes(16)),'ts'=>time()]);
            if (@file_put_contents($path.'.tmp',$content)!==strlen($content) || !@rename($path.'.tmp',$path)) return ['state'=>'failed'];
            return ['state'=>'waiting'];
        } finally { IPS_SemaphoreLeave($lock); }
    }
}
