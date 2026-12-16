# Uji GUI Guntingin di Windows (runner GitHub) lewat Windows UI Automation — aplikasi ASLI yang terpasang, tanpa DevTools
# (wry/Tauri selalu mengisi argumen WebView2 sendiri, jadi port DevTools tidak bisa dibuka dari luar; 15 Des 2026).
# Alur pembeli (sejak 0.1.8 TANPA versi coba): Aktifkan lisensi (kode lisensi uji CI dari env GUNTINGIN_LISENSI_CI) → Mulai tanpa
# key (unduh mesin transkrip) → Lewati panduan pertama (0.1.9+) → tempel video → Lanjut → Basic → Buat klip → Hasil → Lisensi → Lepas dari laptop ini.
# Kode lisensi TIDAK pernah dicetak / masuk argumen / tertangkap screenshot (kolom dikosongkan dulu sebelum foto galat).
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

KODE = os.environ.get('GUNTINGIN_LISENSI_CI', '').strip()


def kolom_kode():
    return cari('EditControl', 'GT-XXXX-XXXX-XXXX', 90)


def kosongkan_kode():
    try:
        e = jendela().EditControl(searchDepth=40, Name='GT-XXXX-XXXX-XXXX')
        if e.Exists(1, 0.3):
            e.Click(simulateMove=False)
            ua.SendKeys('{Ctrl}a{Del}', waitTime=0.3)
    except Exception:  # noqa: BLE001
        pass


def aktivasi():
    if not KODE:
        raise RuntimeError('rahasia GUNTINGIN_LISENSI_CI kosong (tugas VPS lisensi-ci belum jalan?)')
    try:
        e = kolom_kode()
        e.Click(simulateMove=False)
        time.sleep(0.5)
        ua.SendKeys('{Ctrl}a{Del}', waitTime=0.2)
        ua.SendKeys(KODE, interval=0.02, waitTime=0.5)
        time.sleep(1)
        klik(cari('ButtonControl', 'Aktifkan', 30))
        akhir = time.time() + 90
        while time.time() < akhir:
            teks = semua_teks(jendela(), 400)
            if 'Aktifkan lisensi' not in teks:
                hasil['sesudahAktivasi'] = teks[:30]
                return
            salah = [t for t in teks if any(k in t for k in ('gagal', 'Gagal', 'tidak', 'Terlalu', 'sudah aktif', 'Coba lagi'))]
            salah = [t for t in salah if not t.startswith('Tempel kode') and 'sekali bayar' not in t]
            if salah:
                raise RuntimeError('aktivasi ditolak: ' + ' | '.join(salah[:3]))
            time.sleep(2)
        raise RuntimeError('layar Aktifkan lisensi masih tampil 90 dtk setelah klik Aktifkan')
    except Exception:
        kosongkan_kode()  # kode tidak boleh tertangkap screenshot galat
        raise


langkah('aktivasi', aktivasi)
time.sleep(3)
foto('sesudah-aktivasi')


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


def lewati_tur():
    # 0.1.9+: "Panduan pertama" (tur 3 langkah) tampil sekali sesudah lisensi aktif & mesin transkrip siap. Kartunya punya
    # tombol "Lanjut" sendiri (bentrok dengan tombol Lanjut Beranda) → robot menekan "Lewati" seperti pembeli yang melewatinya.
    # Versi lama tanpa tur: tombol tidak muncul dalam 30 dtk → lanjut biasa. Perilaku aplikasi untuk pembeli tidak diubah.
    akhir = time.time() + 30
    while time.time() < akhir:
        try:
            b = jendela().ButtonControl(searchDepth=40, Name='Lewati')
            if b.Exists(1, 0.5):
                hasil['tur'] = 'tampil'
                foto('tur')
                klik(b)
                for _ in range(10):
                    time.sleep(1)
                    if not jendela().ButtonControl(searchDepth=40, Name='Lewati').Exists(0.5, 0.2):
                        hasil['tur'] = 'dilewati'
                        return
                ua.SendKeys('{Esc}', waitTime=1)  # cadangan: Esc juga menutup tur
                if jendela().ButtonControl(searchDepth=40, Name='Lewati').Exists(1, 0.3):
                    raise RuntimeError('panduan pertama tidak tertutup sesudah Lewati / Esc')
                hasil['tur'] = 'dilewati (Esc)'
                return
        except RuntimeError:
            raise
        except Exception as e:  # noqa: BLE001
            log('(coba lagi) cari tur', str(e)[:120])
        time.sleep(1)
    hasil['tur'] = 'tidak tampil'


langkah('lewati-tur', lewati_tur)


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


def pilih_basic():
    # Atur klip 0.1.8: 2 fitur utama (radio) Basic | Campaign; Basic = bawaan, diklik untuk memastikan
    try:
        c = cari('RadioButtonControl', 'Klip biasa dari video panjang', 30, cocok_sebagian=True)
    except RuntimeError:
        c = cari('ButtonControl', 'Klip biasa dari video panjang', 10, cocok_sebagian=True)
    klik(c)
    time.sleep(1)
    try:
        hasil['basicTerpilih'] = bool(c.GetSelectionItemPattern().IsSelected)
    except Exception:  # noqa: BLE001
        hasil['basicTerpilih'] = None


langkah('pilih-basic', pilih_basic)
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


def lepas_lisensi():
    # menu lisensi menampilkan sebagian kode → TIDAK difoto; sukses = layar Aktifkan lisensi tampil lagi
    klik(cari('ButtonControl', 'Lisensi', 30))
    time.sleep(2)
    klik(cari('ButtonControl', 'Lepas dari laptop ini', 30))
    akhir = time.time() + 60
    while time.time() < akhir:
        if 'Aktifkan lisensi' in semua_teks(jendela(), 400):
            return
        time.sleep(2)
    raise RuntimeError('layar Aktifkan lisensi tidak kembali 60 dtk setelah Lepas')


langkah('lepas-lisensi', lepas_lisensi)
foto('sesudah-lepas')
selesai(0)
