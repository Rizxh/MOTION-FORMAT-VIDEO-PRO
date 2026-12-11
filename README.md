# MOTION-FORMAT-VIDEO-PRO

> Setup di komputer baru: lihat **[SETUP.md](SETUP.md)**.

Folder kerja video dengan skill **motion-format v2.0.0** (`~/.claude/skills/motion-format`).

```
.env              ElevenLabs: API key, voice d7XUsgDgmf1xpHAogu7G (KO POPO BERCERITA), model eleven_v4
brand/shifupo/    BRAND.md (palet, font, zona aman) + logo
tools/tts.py      generate VO / efek suara via API + waktu kata asli untuk subtitle
proyek/<nama>/    satu folder per video (scene.html, gaya.md, naskah.md, assets/audio, MP4)
RENCANA-*.md      rencana topik
```

## Perintah (Windows: pakai `python`, bukan `python3`)

```
python %USERPROFILE%\.claude\skills\motion-format\scripts\mf.py baru proyek\<nama> --dasar <gaya> --rasio 9:16
python %USERPROFILE%\.claude\skills\motion-format\scripts\mf.py potret proyek\<nama> --t 0.5,3,7
python tools\tts.py kuota
python tools\tts.py vo <nama> --no 1 --teks "[curious] Kalimat..."    (tanpa --ya = cek biaya saja)
python tools\tts.py sfx <nama> whoosh "soft airy whoosh" --dur 0.6
python tools\tts.py kata <nama>                                         (kata.js dari waktu asli ElevenLabs)
python %USERPROFILE%\.claude\skills\motion-format\scripts\mf.py render proyek\<nama> --sampai 8
```

Kredit ElevenLabs hanya terpakai kalau ada `--ya`. Default VO: stability 0.5, similarity 0.9, tempo 1.1.

**VO gratis (tanpa kredit, saat kuota ElevenLabs habis):** edge-tts, suara `id-ID-ArdiNeural` setelan "natural":
laju +6%, nada -2Hz, satu klip per kalimat (tanya nada +2Hz, kalimat pendek sedikit lambat, jeda 0,32/0,42 dtk),
filter jernih -16 LUFS. Contoh yang dipilih: `uji-suara/ardi-natural/D-natural-tutur.mp3`.
Tulis naskah gaya tutur ("Udah", "nggak", "Coba deh", koma di tempat ambil napas): itu yang paling bikin hidup.
```
python -m pip install edge-tts
python tools/tts_gratis.py vo <nama> --no 1 --teks "Kalimat..."
python tools/tts.py kata <nama>
```
Suara cewek: Gadis (`id-ID-GadisNeural`) datar. Kandidat multilingual yang lebih hidup: Ava, Emma, Thalita
(`--suara en-US-AvaMultilingualNeural --laju=+4% --nada=+0Hz`), contoh di `uji-suara/cewek/`.
Versi lembut: `--laju=-4% --nada=-2Hz --filter lembut --jeda 1.3` (juga `ms-MY-YasminNeural`, logat Melayu),
contoh di `uji-suara/cewek-lembut/`.
Cara lama: `--satu-tarikan --filter lama`.
Keluarannya sama (`vo-01.mp3` + `vo-01.kata.json`), jadi bisa ditukar ke suara clone Ko Popo kapan saja.

## Gaya Toon 3D (Shifu Po)

Gaya utama untuk konten Shifu Po: dunia three.js bertinta (rumah komplek, jalan, pohon, warga, lampion,
aset Feng Shui) + tokoh chibi 2D dengan rig IK (jalan/lari tanpa kaki meluncur). Kodenya ada di `toon-addon/` (dipasang ke skill dengan
`python toon-addon/pasang.py`), resepnya di `toon-addon/references/gaya/toon-3d.md`
(bank topik, brief, kerangka adegan, rumus hook & CTA).

```
python %USERPROFILE%\.claude\skills\motion-format\scripts\mf.py baru proyek\<nama> --dasar toon-3d --rasio 9:16
copy brand\shifupo\logo-shifupo-red.png proyek\<nama>\assets\gambar\logo-shifupo.png
```

Contoh jadi: `proyek/sp-tusuk-sate-toon` (Rumah Tusuk Sate, 15 dtk, tanpa VO) dan `proyek/sp-meja-kantor`
(Meja Membelakangi Pintu, 39 dtk, VO gratis + musik + SFX, interior kantor).
`proyek/_uji-tokoh` = lembar uji semua pose/ekspresi/siklus jalan, `proyek/_uji-dunia` = uji aset dunia.
