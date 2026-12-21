<?php
declare(strict_types=1);

class Feurio extends IPSModuleStrict
{
    private const BLOCK = 131072;

    public function Create(): void
    {
        parent::Create();
        $this->RegisterPropertyInteger('CheckSeconds', 60);
        $this->SetVisualizationType(INSTANCE_VISUALIZATION_TYPE_HTML_FULLSCREEN);
        $this->RegisterPropertyString('Title', 'Feurio CD-Archiv');
        $this->RegisterPropertyString('Directory', '');
        $this->RegisterPropertyString('Database', 'db_personal.cdb');
        $this->RegisterPropertyString('Covers', '');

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

    // Form actions run in the management console only. The tile can only select data blocks and cover keys.
    public function Browse(string $dir): void
    {
        $options = [['caption' => 'Ordner oder CDB auswählen …', 'value' => '']];
        if (trim($dir) === '') {
            foreach (PHP_OS_FAMILY === 'Windows' ? range('C','Z') : ['/'] as $drive) {
                $root = $drive === '/' ? '/' : $drive . ':/';
                if (@is_dir($root)) $options[] = ['caption'=>$root, 'value'=>$root];
            }
        } else {
            $path = $this->folder($dir);
            $names = @scandir($path);
            if ($names === false) {
                echo 'Ordner nicht lesbar. Pfad und Rechte des Symcon-Dienstes prüfen.';
                return;
            }
            $options[] = ['caption'=>'↑ Übergeordneter Ordner', 'value'=>$this->folder(dirname($path))];
            foreach ($names as $name) {
                if ($name === '.' || $name === '..') continue;
                if (@is_dir($path . $name)) {
                    $options[] = ['caption'=>'📁 ' . $name, 'value'=>$path . $name . '/'];
                } elseif (preg_match('/\.cdb$/iD', $name)) {
                    $options[] = ['caption'=>$name, 'value'=>$path . $name];
                }
            }
        }
        $this->UpdateFormField('Picker', 'options', json_encode($options, JSON_INVALID_UTF8_SUBSTITUTE));
        $this->UpdateFormField('Picker', 'value', '');
    }

    public function Choose(string $entry): void
    {
        if ($entry === '') return;
        $dir = str_ends_with($entry, '/') ? $entry : $this->folder(dirname($entry));
        $this->UpdateFormField('Directory', 'value', $dir);
        if ($dir !== $entry) $this->UpdateFormField('Database', 'value', basename($entry));
        $this->Browse($dir);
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

    public function CheckDatabase(): void
    {
        $info = $this->info();
        echo $info ? 'Feurio-Liste lesbar (' . number_format($info[1], 0, ',', '.') . ' Bytes).' :
            'Keine lesbare Feurio-Liste. Änderungen übernehmen und Dienstrechte prüfen.';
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
        if (isset($q['cover'])) {
            $key = $q['cover'];
            $dir = trim($this->ReadPropertyString('Covers'));
            if (!$dir || !is_string($key) || !preg_match('/^[a-f0-9]{64}$/D', $key)) return [404,'',''];
            $base = $this->folder($dir);
            $gen = trim((string)@file_get_contents($base . 'active.txt', false, null, 0, 100));
            if (!preg_match('/^gen-[a-f0-9]{32}$/D', $gen)) return [404,'',''];
            $jpg = @file_get_contents($base . $gen . '/' . $key . '.jpg', false, null, 0, 250001);
            if (!$jpg || strlen($jpg) > 250000 || !str_starts_with($jpg, "\xFF\xD8\xFF")) return [404,'',''];
            return [200,'image/jpeg',$jpg];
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
                'mtime'=>filemtime($file), 'covers'=>trim($this->ReadPropertyString('Covers')) !== ''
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
}
