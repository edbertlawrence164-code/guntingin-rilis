# Uji GUI Guntingin di Windows (runner GitHub) lewat Windows UI Automation — aplikasi ASLI yang terpasang, tanpa DevTools
# (wry/Tauri selalu mengisi argumen WebView2 sendiri, jadi port DevTools tidak bisa dibuka dari luar; 15 Des 2026).
# Alur pembeli baru: Coba gratis dulu → Mulai tanpa key (unduh mesin transkrip) → tempel video → Lanjut → Buat klip → Hasil.
# pakai: python gui_uia.py <path video> <folder bukti>
import json, os, sys, time
import uiautomation as ua
from PIL import ImageGrab

sumber, bukti = sys.argv[1], sys.argv[2]
os.makedirs(bukti, exist_ok=True)
t0 = time.time()
hasil = {'langkah': []}
no = 0


def log(*a):
    print(f'[{int(time.time() - t0)}s]', *a, flush=True)


def foto(nama):
    global no
    no += 1
    try:
        ImageGrab.grab().save(os.path.join(bukti, f'{no:02d}-{nama}.png'))
    except Exception as e:  # noqa: BLE001
        log('foto gagal', e)


def jendela():
    return ua.WindowControl(searchDepth=1, Name='Guntingin')


def semua_teks(w, batas=4000):
    """Semua nama elemen (teks layar) di jendela, urut pohon."""
    out = []
    try:
        for c, _d in ua.WalkControl(w, maxDepth=40):
            n = (c.Name or '').strip()
            if n and n not in out[-1:]:
                out.append(n)
            if len(out) > batas:
                break
    except Exception as e:  # noqa: BLE001
        out.append(f'(gagal membaca pohon: {e})')
    return out


def selesai(kode):
    with open(os.path.join(bukti, 'gui.json'), 'w', encoding='utf-8') as f:
        json.dump(hasil, f, ensure_ascii=False, indent=2)
    print(json.dumps(hasil, ensure_ascii=False, indent=2))
    sys.exit(kode)


def langkah(nama, f):
    a = time.time()
    try:
        f()
        hasil['langkah'].append({'nama': nama, 'ok': True, 'dtk': int(time.time() - a)})
        log('✓', nama)
    except Exception as e:  # noqa: BLE001
        hasil['langkah'].append({'nama': nama, 'ok': False, 'galat': str(e)[:400]})
        log('✗', nama, e)
        foto(f'gagal-{nama}')
        with open(os.path.join(bukti, 'teks-layar.txt'), 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(semua_teks(jendela())))
        selesai(1)


def cari(jenis, nama, detik, cocok_sebagian=False):
    akhir = time.time() + detik
    while time.time() < akhir:
        try:  # pohon UIA bisa berubah saat dibaca (galat COM sementara) → coba lagi
            w = jendela()
            if w.Exists(1, 0.5):
                kw = {'SubName': nama} if cocok_sebagian else {'Name': nama}
                c = getattr(w, jenis)(searchDepth=40, **kw)
                if c.Exists(1, 0.5):
                    return c
        except Exception as e:  # noqa: BLE001
            log('(coba lagi)', jenis, nama, str(e)[:120])
        time.sleep(1)
    raise RuntimeError(f'{jenis} "{nama}" tidak muncul dalam {detik} dtk')


def klik(c):
    try:
        c.GetInvokePattern().Invoke()
    except Exception:  # noqa: BLE001
        c.Click(simulateMove=False)


# jendela aplikasi
if not jendela().Exists(120, 1):
    log('GAGAL: jendela Guntingin tidak ditemukan')
    selesai(1)
jendela().SetActive()
time.sleep(5)
foto('buka')
hasil['teksAwal'] = semua_teks(jendela(), 80)

langkah('coba-gratis', lambda: klik(cari('ButtonControl', 'Coba gratis dulu', 90)))


def mulai_tanpa_key():
    # layar setelan awal bisa tidak muncul (aplikasi langsung ke Beranda; mesin transkrip diunduh saat proses)
    akhir = time.time() + 120
    while time.time() < akhir:
        try:
            w = jendela()
            if w.EditControl(searchDepth=40, Name='Link video').Exists(1, 0.5):
                log('Beranda langsung tampil (tanpa layar setelan awal)')
                return
            b = w.ButtonControl(searchDepth=40, SubName='Mulai tanpa key')
            if b.Exists(1, 0.5):
                klik(b)
                time.sleep(5)
                foto('unduh-mesin')
                cari('EditControl', 'Link video', 25 * 60)  # unduh mesin transkrip ±1,6 GB
                return
        except Exception as e:  # noqa: BLE001
            log('(coba lagi) setelan awal', str(e)[:120])
        time.sleep(2)
    raise RuntimeError('Beranda maupun "Mulai tanpa key" tidak muncul dalam 120 dtk')


langkah('mulai-tanpa-key', mulai_tanpa_key)
foto('beranda')


def tempel():
    e = cari('EditControl', 'Link video', 60)
    e.Click(simulateMove=False)
    time.sleep(0.5)
    ua.SendKeys('{Ctrl}a{Del}', waitTime=0.2)
    ua.SendKeys(sumber, interval=0.01, waitTime=0.5)  # path uji tanpa { }
    time.sleep(1)
    klik(cari('ButtonControl', 'Lanjut', 30))


langkah('tempel-video', tempel)
time.sleep(3)
foto('atur')
def buat_klip():
    # menu samping juga bernama "Buat klip" (kembali ke Beranda) → pakai tombol "Buat klip" TERAKHIR di pohon (panel Atur)
    cari('ButtonControl', 'Buat klip', 60)
    w = jendela()
    akhir = None
    for i in range(1, 6):
        c = w.ButtonControl(searchDepth=40, Name='Buat klip', foundIndex=i)
        if not c.Exists(0.5, 0.2):
            break
        akhir = c
    hasil['tombolBuatKlip'] = i - 1
    if akhir is None:
        raise RuntimeError('tombol Buat klip tidak ditemukan')
    klik(akhir)
    time.sleep(8)
    teks = '\n'.join(semua_teks(jendela(), 600))
    if 'Tempel link atau seret video ke sini' in teks:
        raise RuntimeError('setelah klik, aplikasi kembali ke Beranda (yang terklik menu samping)')


langkah('buat-klip', buat_klip)

TANDA_GAGAL = ('Proses berhenti', ' keluar ', 'Invalid argument', 'belum didukung', 'gagal dirender', 'Transkrip gagal',
               'Pemotongan video gagal', 'Mesin transkrip bermasalah', 'Mesin pendukung tidak bisa dijalankan')


def tunggu_hasil():
    batas = time.time() + 60 * 60  # termasuk unduh mesin transkrip ±1,6 GB
    foto_berikut = time.time() + 20
    while time.time() < batas:
        try:
            teks = semua_teks(jendela(), 1500)
        except Exception:  # noqa: BLE001
            time.sleep(3)
            continue
        gabung = '\n'.join(teks)
        if 'klip siap upload' in gabung:
            hasil['teksHasil'] = teks[:120]
            return
        kena = [t for t in teks if any(k in t for k in TANDA_GAGAL)]
        if kena:
            raise RuntimeError('pesan galat di layar: ' + ' | '.join(kena[:4]))
        if time.time() > foto_berikut:
            foto('proses')
            foto_berikut = time.time() + 120
        time.sleep(5)
    raise RuntimeError('belum selesai setelah 60 menit')


langkah('tunggu-hasil', tunggu_hasil)
time.sleep(3)
foto('hasil')
selesai(0)
