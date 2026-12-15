// Uji GUI Guntingin di Windows (runner GitHub): menyetir aplikasi ASLI yang terpasang lewat WebView2 DevTools (CDP),
// persis alur pembeli baru: Coba gratis dulu → Mulai tanpa key (unduh mesin transkrip) → tempel video → Lanjut → Buat klip → Hasil.
// pakai: node gui.mjs <path video> <folder bukti>
import { chromium } from 'playwright-core';
import fs from 'node:fs';

const [, , sumber, bukti] = process.argv;
const t0 = Date.now();
const dtk = () => `${Math.round((Date.now() - t0) / 1000)}s`;
const log = (...a) => console.log(`[${dtk()}]`, ...a);
const tidur = (ms) => new Promise((r) => setTimeout(r, ms));
const hasil = { langkah: [], galatKonsol: [] };
fs.mkdirSync(bukti, { recursive: true });

let browser;
for (let i = 0; i < 90 && !browser; i++) {
  try { browser = await chromium.connectOverCDP('http://127.0.0.1:9222'); } catch { await tidur(1000); }
}
if (!browser) { console.log('GAGAL: DevTools WebView2 tidak tersambung'); process.exit(1); }
let page;
for (let i = 0; i < 60 && !page; i++) {
  page = browser.contexts().flatMap((c) => c.pages()).find((p) => !p.url().startsWith('devtools'));
  if (!page) await tidur(1000);
}
page.on('console', (m) => m.type() === 'error' && hasil.galatKonsol.push(m.text().slice(0, 300)));
page.on('pageerror', (e) => hasil.galatKonsol.push(`pageerror: ${String(e).slice(0, 300)}`));
let no = 0;
const foto = async (nama) => { no += 1; await page.screenshot({ path: `${bukti}/${String(no).padStart(2, '0')}-${nama}.png` }).catch(() => {}); };
const langkah = async (nama, f) => {
  const a = Date.now();
  try { await f(); hasil.langkah.push({ nama, ok: true, dtk: Math.round((Date.now() - a) / 1000) }); log('✓', nama); }
  catch (e) {
    hasil.langkah.push({ nama, ok: false, galat: String(e.message ?? e).split('\n')[0].slice(0, 300) });
    log('✗', nama, String(e.message ?? e).split('\n')[0]);
    await foto(`gagal-${nama}`);
    const teks = await page.locator('body').innerText().catch(() => '');
    fs.writeFileSync(`${bukti}/teks-layar.txt`, teks);
    selesai(1);
  }
};
function selesai(kode) {
  fs.writeFileSync(`${bukti}/gui.json`, JSON.stringify(hasil, null, 2));
  console.log(JSON.stringify(hasil, null, 2));
  process.exit(kode);
}

await page.waitForLoadState('domcontentloaded');
log('halaman:', page.url());
await foto('buka');
await langkah('coba-gratis', async () => {
  await page.getByRole('button', { name: 'Coba gratis dulu' }).click({ timeout: 60000 });
});
await langkah('mulai-tanpa-key', async () => {
  await page.getByRole('button', { name: /Mulai tanpa key/ }).click({ timeout: 60000 });
  await foto('unduh-mesin');
  await page.getByLabel('Link video').waitFor({ state: 'visible', timeout: 25 * 60000 }); // unduh mesin transkrip ±1,6 GB
});
await foto('beranda');
await langkah('tempel-video', async () => {
  await page.getByLabel('Link video').fill(sumber);
  await page.getByRole('button', { name: 'Lanjut', exact: true }).click({ timeout: 30000 });
});
await tidur(2000);
await foto('atur');
await langkah('buat-klip', async () => {
  await page.locator('button.utama.besar', { hasText: 'Buat klip' }).click({ timeout: 60000 });
});
await langkah('tunggu-hasil', async () => {
  const batas = Date.now() + 30 * 60000;
  let fotoBerikut = Date.now() + 20000;
  while (Date.now() < batas) {
    if (await page.locator('.layar.hasil .kepalaHasil').isVisible().catch(() => false)) return;
    const salah = await page.locator('.salah').first().innerText({ timeout: 500 }).catch(() => '');
    if (salah.trim()) throw new Error(`pesan galat di layar: ${salah.trim()}`);
    if (Date.now() > fotoBerikut) { await foto('proses'); fotoBerikut = Date.now() + 90000; }
    await tidur(2000);
  }
  throw new Error('belum selesai setelah 30 menit');
});
await tidur(3000);
await foto('hasil');
hasil.teksHasil = (await page.locator('.layar.hasil').innerText().catch(() => '')).slice(0, 1500);
selesai(0);
