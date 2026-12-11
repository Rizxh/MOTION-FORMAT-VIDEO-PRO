#!/usr/bin/env python
"""Voice over GRATIS (tanpa kredit ElevenLabs) dengan edge-tts (github.com/rany2/edge-tts).

  python -m pip install edge-tts           (sekali saja)
  python tools/tts_gratis.py suara                                  daftar suara Indonesia
  python tools/tts_gratis.py vo <proyek> --no 1 --teks "Kalimat..." [--suara id-ID-ArdiNeural] [--laju=+6%] [--nada=-2Hz]
                                         [--satu-tarikan] [--filter lama]
  python tools/tts.py kata <proyek>                                 kata.js dari waktu kata (sama seperti ElevenLabs)

Hasil: <proyek>/assets/audio/vo-01.mp3 + vo-01.kata.json (waktu tiap kata asli dari mesin suara).

Bawaan "natural" (dipilih user 2026-12-11, contoh: uji-suara/ardi-natural/D-natural-tutur.mp3):
  - id-ID-ArdiNeural, laju +6%, nada -2Hz. Nada -6Hz + laju -4% yang lama terdengar berat dan kaku.
  - Satu klip per kalimat: kalimat tanya nada +2Hz, kalimat <= 6 kata laju -3% (penekanan).
    Jeda 0,32 dtk setelah titik, 0,42 setelah tanda tanya, 0,36 setelah tanda seru.
  - Filter: buang dengung 260Hz, presence 4,5kHz, de-esser, kompresi halus, ruang kecil samar, -16 LUFS.
  - Naskah gaya tutur ikut menentukan: "Udah", "nggak", "Coba deh", dan koma di tempat orang ambil napas.
Suara cewek: id-ID-GadisNeural dinilai datar/jelek (2026-12-11). Kandidat yang lebih hidup (multilingual, bisa
  bahasa Indonesia): en-US-AvaMultilingualNeural, en-US-EmmaMultilingualNeural, pt-BR-ThalitaMultilingualNeural,
  pakai --laju=+4% --nada=+0Hz. Contoh: uji-suara/cewek/.
--satu-tarikan = seluruh teks satu panggilan (cara lama). --filter lama = rantai ffmpeg lama (bas hangat).
Lembut (suara cewek tenang): --laju=-4% --nada=-2Hz --filter lembut --jeda 1.3.
Tulis --laju=+6% / --nada=-2Hz dengan tanda '=' (tanpa itu, nilai negatif dianggap opsi).
Catatan: butuh internet (layanan suara Microsoft Edge). Bukan suara clone; clone Ko Popo tetap di tools/tts.py.
"""
import argparse, asyncio, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RANTAI = {
    'natural': ('highpass=f=80,equalizer=f=120:t=q:w=1:g=1,equalizer=f=260:t=q:w=1.2:g=-2.5,'
                'equalizer=f=4500:t=q:w=1.4:g=2,deesser=i=0.4,'
                'acompressor=threshold=-20dB:ratio=2:attack=12:release=160,'
                'aecho=0.9:0.9:23|41:0.07|0.04,loudnorm=I=-16:TP=-1.5:LRA=11'),
    # lembut: bas hangat, presence & desis diredam, kompresi pelan, ruang sedikit lebih lebar
    'lembut': ('highpass=f=70,equalizer=f=220:t=q:w=1:g=1.5,equalizer=f=3500:t=q:w=1.5:g=-2,highshelf=f=7500:g=-3,'
               'deesser=i=0.6,acompressor=threshold=-22dB:ratio=1.6:attack=20:release=250,'
               'aecho=0.9:0.9:31|57:0.08|0.05,loudnorm=I=-16:TP=-2:LRA=12'),
    'lama': ('highpass=f=70,equalizer=f=160:t=q:w=1:g=2.5,equalizer=f=3200:t=q:w=1.2:g=1.5,'
             'acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120,loudnorm=I=-16:TP=-1.5:LRA=9'),
}
JEDA = {'.': .32, '?': .42, '!': .36}   # jeda setelah kalimat, menurut tanda bacanya
AWAL = .06                               # hening yang disisakan sebelum kata pertama tiap klip
EKOR = 'areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse'


def proyek(nama):
    p = Path(nama)
    if not p.exists():
        p = ROOT / 'proyek' / nama
    if not (p / 'scene.html').exists():
        sys.exit(f'Proyek tidak ditemukan: {nama}')
    return p.resolve()


def alat(nama):
    f = shutil.which(nama)
    if not f:
        sys.exit(f'{nama} tidak ada di PATH')
    return f


def ff(*a):
    subprocess.run([alat('ffmpeg'), '-y', '-loglevel', 'error', *a], check=True)


def durasi(f):
    r = subprocess.run([alat('ffprobe'), '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def angka(s, satuan):
    """'+6%' → 6, '-2Hz' → -2"""
    try:
        return int(round(float(s.replace(satuan, ''))))
    except ValueError:
        sys.exit(f'Nilai tidak valid: {s} (contoh: +6{satuan})')


def kalimat(teks):
    """pecah di . ? ! yang diikuti spasi (angka seperti 1.500 tidak terpotong)"""
    return [k.strip() for k in re.split(r'(?<=[.?!])\s+', teks.strip()) if k.strip()]


async def bicara(teks, suara, laju, nada, mentah):
    import edge_tts
    c = edge_tts.Communicate(teks, suara, rate=laju, pitch=nada, boundary='WordBoundary')
    batas = []
    with open(mentah, 'wb') as f:
        async for ch in c.stream():
            if ch['type'] == 'audio':
                f.write(ch['data'])
            elif ch['type'] == 'WordBoundary':
                t0 = ch['offset'] / 1e7
                batas.append({'w': ch['text'], 't0': t0, 't1': t0 + ch['duration'] / 1e7})
    return batas


def tempel_tanda_baca(batas, teks):
    """kata dari mesin suara tanpa tanda baca → pakai token asli naskah (agar subtitle tahu jeda kalimat)"""
    token = [t for t in re.split(r'\s+', re.sub(r'\[[^\]]*\]', ' ', teks)) if t.strip()]
    norm = lambda s: re.sub(r'[^\w]', '', s.lower())
    out, j = [], 0
    for b in batas:
        w = b['w']
        for k in range(j, min(j + 4, len(token))):
            if norm(token[k]).startswith(norm(b['w'])) or norm(b['w']).startswith(norm(token[k])):
                w, j = token[k], k + 1
                break
        out.append({'w': w, 't0': b['t0'], 't1': b['t1']})
    return out


def klip(teks, suara, laju, nada, wav):
    """satu panggilan suara → wav mono tanpa hening ujung; kembalikan waktu kata relatif awal wav"""
    mentah = wav.with_suffix('.mp3')
    batas = asyncio.run(bicara(teks, suara, laju, nada, mentah))
    geser = max(0.0, (batas[0]['t0'] if batas else 0) - AWAL)
    ff('-i', str(mentah), '-af', f'atrim=start={geser:.3f},asetpts=PTS-STARTPTS,{EKOR}', '-ar', '44100', '-ac', '1', str(wav))
    return [{'w': k['w'], 't0': k['t0'] - geser, 't1': k['t1'] - geser} for k in tempel_tanda_baca(batas, teks)]


def cmd_vo(a):
    p = proyek(a.proyek)
    d = p / 'assets' / 'audio'; d.mkdir(parents=True, exist_ok=True)
    nama = f'vo-{a.no:02d}'
    laju0, nada0 = angka(a.laju, '%'), angka(a.nada, 'Hz')
    potong = [a.teks.strip()] if a.satu_tarikan else kalimat(a.teks)
    tmp = Path(tempfile.mkdtemp(prefix='tts-gratis-'))
    try:
        daftar, kata, t = [], [], 0.0
        for i, k in enumerate(potong):
            laju, nada = laju0, nada0
            if not a.satu_tarikan:
                if k.endswith('?'):
                    nada += 2
                if len(k.split()) <= 6:
                    laju -= 3
            wav = tmp / f'{i:02d}.wav'
            kata += [{'w': x['w'], 't0': round(t + x['t0'], 3), 't1': round(t + x['t1'], 3)}
                     for x in klip(k, a.suara, f'{laju:+d}%', f'{nada:+d}Hz', wav)]
            daftar.append(wav); t += durasi(wav)
            if i < len(potong) - 1:
                j = max(.1, JEDA.get(k[-1], JEDA['.']) * a.jeda - AWAL)
                hening = tmp / f'{i:02d}-jeda.wav'
                ff('-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=mono', '-t', f'{j:.3f}', str(hening))
                daftar.append(hening); t += durasi(hening)
        lst = tmp / 'daftar.txt'
        lst.write_text(''.join(f"file '{f.as_posix()}'\n" for f in daftar), encoding='utf-8')
        akhir = d / f'{nama}.mp3'
        ff('-f', 'concat', '-safe', '0', '-i', str(lst), '-af', RANTAI[a.filter], '-ar', '44100', '-b:a', '192k', str(akhir))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    (d / f'{nama}.kata.json').write_text(json.dumps(kata, ensure_ascii=False), encoding='utf-8')
    mode = 'satu tarikan' if a.satu_tarikan else f'{len(potong)} kalimat'
    print(f'OK {akhir.name}  {durasi(akhir):.2f} dtk | {len(kata)} kata | {mode} | {a.suara} {a.laju} {a.nada} | filter {a.filter}')


def cmd_suara(a):
    import edge_tts
    for v in asyncio.run(edge_tts.list_voices()):
        if v['Locale'].startswith('id-') or v['Locale'].startswith('ms-'):
            print(f"{v['ShortName']:28} {v['Gender']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest='cmd', required=True)
    sp.add_parser('suara')
    v = sp.add_parser('vo'); v.add_argument('proyek'); v.add_argument('--no', type=int, required=True); v.add_argument('--teks', required=True)
    v.add_argument('--suara', default='id-ID-ArdiNeural'); v.add_argument('--laju', default='+6%'); v.add_argument('--nada', default='-2Hz')
    v.add_argument('--satu-tarikan', action='store_true', help='seluruh teks satu panggilan (cara lama)')
    v.add_argument('--filter', choices=sorted(RANTAI), default='natural')
    v.add_argument('--jeda', type=float, default=1.0, help='pengali jeda antar-kalimat (lembut: 1.3)')
    a = ap.parse_args()
    {'vo': cmd_vo, 'suara': cmd_suara}[a.cmd](a)


if __name__ == '__main__':
    main()
