# Rencana Implementasi Fitur Muslimah Cycle

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Kerjakan SATU fitur per sesi.

**Goal:** Menambahkan 6 fitur hasil perbandingan dengan Flo, Clue, Oky, SimpleInnovation, dan Leap ke Muslimah Cycle, satu per satu.

**Architecture:** Aplikasi yang sudah ada dipertahankan. Logika baru ditulis sebagai fungsi murni di file terpisah (bukan menambah isi `server.py` yang sudah 1000+ baris), lalu disambungkan lewat endpoint tambahan. Hukum fikih hanya dihitung di paket `backend/fiqh/` (lihat [backend/fiqh/README.md](../../../backend/fiqh/README.md)); fitur di rencana ini tidak menambah hukum di tempat lain.

**Tech Stack:** Expo SDK 54, React Native 0.81, TypeScript, expo-router, date-fns; FastAPI, SQLAlchemy async, PostgreSQL, pytest.

**Spec:** [replica/perbandingan.md](../../../replica/perbandingan.md) dan laporan per app di folder `replica/`. Rencana induk lama: [MUSLIMAH_CYCLE_UNIFIED_PLAN.md](../../../MUSLIMAH_CYCLE_UNIFIED_PLAN.md).

## Global Constraints

- Jangan mengubah hasil `analyze_cycle()` di `backend/server.py` maupun hukum di paket `backend/fiqh/`.
- Perubahan API bersifat aditif: endpoint dan field lama tetap ada.
- Prediksi dan statistik selalu diberi label perkiraan. Teks wajib: `Perkiraan saja, bukan penentu hukum.`
- Teks notifikasi default tidak boleh menyebut haid, darah, atau nifas (terlihat di layar kunci).
- Data pengguna tidak dikirim ke pihak ketiga. Tanpa iklan dan analitik.
- Semua teks antarmuka berbahasa Indonesia, ditulis sendiri. Jangan menyalin teks, ikon, atau ilustrasi app lain. Jangan menyalin kode Oky (AGPL-3.0).
- Teks yang berisi hukum atau tata cara ibadah harus disetujui ustadz/ustadzah sebelum rilis.
- Warna dan label diambil dari `frontend/src/theme.ts`.

## Review Focus

1. Pengguna baru tanpa catatan sama sekali: setiap layar baru menampilkan keadaan kosong, bukan `NaN`, `0 hari`, atau crash. (Fitur 1, 2)
2. Ada nifas di antara dua haid: jarak siklus itu tidak dihitung, dan prediksi tidak muncul sebelum ada haid baru. (Fitur 1, 2)
3. Lama tidak mencatat (jarak lebih dari 90 hari): tidak merusak rata-rata. (Fitur 1)
4. Catatan jam pagi WIB (hari sebelumnya dalam UTC): tanggal yang tampil sesuai zona waktu ponsel. (Fitur 1, 2)
5. Hapus akun: tidak ada baris data milik pengguna yang tertinggal, termasuk tabel yang ditambahkan belakangan. (Fitur 4, 6)

---

## 1. Perbandingan

| fitur | App Anda sekarang | Flo | Clue | Oky | SimpleInnovation | Leap | Dikerjakan di |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hukum haid/nifas/istihadhoh | **ada** | - | - | - | - | - | keunggulan Anda |
| Status ibadah | **ada** | - | - | - | - | - | keunggulan Anda |
| Usia Hijriyah, simulasi kasus | **ada** | - | - | - | - | - | keunggulan Anda |
| Statistik siklus | dasar (2 angka) | ya | ya | ya | ya | ya | Fitur 1 |
| Prediksi haid | dasar (selalu +28 hari) | ya | ya | ya | ya | ya | Fitur 2 |
| Pengingat | belum (banner statis) | ya | ya | - | ya | ya | Fitur 3 |
| Hapus akun | belum | ya | ya | ya | - | - | Fitur 4 |
| Ekspor / cadangan | belum | via dukungan | via email | - | ya | ya (PDF) | Fitur 4 |
| Mode remaja | belum | - | - | khusus remaja | ya | - | Fitur 5 |
| Gejala dan suasana hati | belum (catatan teks) | ya | ya | ya | ya | ya | Fitur 6 |
| Mode hamil, pasangan, komunitas | belum | ya | sebagian | - | sebagian | sebagian | nanti |

"-" berarti tidak terlihat di sumber yang dibaca.

### Apa yang diambil dari tiap app

| app | diambil | tidak diambil |
| --- | --- | --- |
| Leap | riwayat siklus berupa daftar + rata-rata, ekspor PDF | maskot, iklan |
| SimpleInnovation | hitung mundur besar di Beranda, Mode Sederhana | klaim perangkat medis |
| Clue | label "tipikal / tidak biasa", pengingat yang bisa diatur | fitur terkunci berbayar |
| Flo | Beranda "hari ini", kontrol privasi | paywall agresif, komunitas, chat kesehatan |
| Oky | bahasa sederhana untuk remaja, edukasi berkategori | kode dan konten UNICEF |

## 2. Urutan pengerjaan

| # | fitur | ukuran | butuh | selesai jika |
| --- | --- | --- | --- | --- |
| 0 | Persiapan | S | - | tes lokal bisa jalan |
| 1 | Statistik dan riwayat siklus | S | 0 | layar Statistik menampilkan riwayat dan rata-rata |
| 2 | Prediksi dan hitung mundur | S | 1 | Beranda menampilkan "dalam N hari" |
| 3 | Pengingat | M | 2 | notifikasi muncul di ponsel |
| 4 | Hapus akun dan ekspor data | M | 0 | akun terhapus bersih, data bisa diunduh |
| 5 | Mode remaja | M | 2, teks disetujui | bisa dinyalakan di Profil |
| 6 | Gejala dan suasana hati | M | 4 | bisa dicatat per hari dan ikut terekspor |

**Sebelum dipakai pengguna sungguhan:** selesaikan keamanan dasar di rencana induk (Fase 1). Secara khusus, `JWT_SECRET` pernah tercetak di laporan audit dan harus diganti (SEC-01), dan CORS masih `*` (SEC-02). Fitur 4 sekaligus menutup SEC-14.

## 3. Cara memakai rencana ini

Untuk tiap fitur, buka sesi baru dan kirim:

```text
Baca docs/superpowers/plans/2026-12-11-roadmap-fitur-muslimah-cycle.md.
Kerjakan FITUR <nomor> saja, task demi task, ikuti Global Constraints.
Centang langkah yang selesai. Jangan mulai fitur berikutnya.
```

---

## Fitur 0: Persiapan

Tes yang ada di `backend/tests/` memanggil server di internet (`conftest.py` menunjuk URL preview). Tes baru dibuat lokal.

### Task 0.1: Titik aman dan tes lokal

**Files:** Modify: `.gitignore`, `backend/requirements.txt` · Create: `backend/tests/test_smoke_local.py`

- [ ] Tambahkan `.metro-cache/`, `__pycache__/`, `*.pyc`, `.env`, `test.db` ke `.gitignore`.
- [ ] Commit perubahan yang masih menggantung. Pilih file satu per satu; periksa `AUDIT_REPORT.md` dulu karena berisi secret, jangan di-commit.
- [ ] Tambahkan `aiosqlite>=0.20.0` ke `backend/requirements.txt`, lalu `pip install -r requirements.txt` di folder `backend`.
- [ ] Tulis `test_root_ok`: set env `JWT_SECRET=test` dan `DATABASE_URL=sqlite+aiosqlite:///./test.db` sebelum `import server`; `with TestClient(server.app) as c: assert c.get("/api/").status_code == 200`.
- [ ] Jalankan di folder `backend`: `python -m pytest tests/test_smoke_local.py -v` → PASS.
- [ ] Commit: `chore: add local backend test setup`

---

## Fitur 1: Statistik dan riwayat siklus

**Contoh:** Leap (daftar riwayat), Clue (label tipikal).
**Manfaat fikih:** pengguna tahu adat haidnya. Keputusan hukum tetap dari Fiqh Engine.

### Rancangan layar

```
┌──────────────────────────────┐
│ ← Statistik Siklus           │
│ ┌───────────┐ ┌───────────┐  │
│ │  6,3 hari │ │  29 hari  │  │
│ │ Lama haid │ │ Jarak     │  │
│ │           │ │ siklus    │  │
│ └───────────┘ └───────────┘  │
│ Masa suci rata-rata: 22,5 h  │
│                              │
│ Riwayat                      │
│ 28 Feb – 6 Mar    6 hari     │
│ ██████░░░░░░░░░░░░░░         │
│ 29 Jan – 5 Feb    7 hari     │
│ ███████░░░░░░░░░  siklus 30  │
│ 1 Jan – 7 Jan     6 hari     │
│ ██████░░░░░░░░░░  siklus 28  │
│                              │
│ Perkiraan saja, bukan        │
│ penentu hukum.               │
└──────────────────────────────┘
Kosong: "Belum ada riwayat haid. Catat darah untuk melihat statistik."
```

### Task 1.1: Fungsi hitung statistik

**Files:** Create: `backend/cycle_stats.py`, `backend/tests/test_cycle_stats.py`

**Interfaces:**
- Consumes: `periods` = field `periods` dari `analyze_cycle()` (`start`, `end`, `classification`, `type`); `previous` = `user["previous_haid_periods"]` (`start`, `end` format `YYYY-MM-DD`).
- Produces: `compute_cycle_stats(periods: list, previous: list) -> dict` dengan bentuk:

```python
{
  "history": [  # terbaru di atas
    {"start": str, "end": str, "haid_days": float,
     "cycle_days": int | None,  # jarak ke awal haid berikutnya
     "source": "log" | "manual"}
  ],
  "avg_haid_days": float | None,
  "avg_cycle_days": float | None,
  "avg_suci_days": float | None,
  "cycle_count": int,           # jumlah entri history
}
```

Aturan:
- Hanya `classification == "HAID"` dan `type != "haid_aktif"`.
- Lama haid dari log = selisih `end - start` dalam hari; dari riwayat manual = selisih + 1 (sama dengan engine). Dibulatkan 1 desimal.
- Entri manual dan log dengan tanggal mulai sama: pakai log.
- `cycle_days` bernilai `None` jika lebih dari 90 hari, atau ada periode `NIFAS` di antara keduanya. Pasangan itu juga tidak dihitung untuk `avg_suci_days`.

- [ ] Tulis tes berikut:

```python
from cycle_stats import compute_cycle_stats

def haid(start, end):
    return {"start": start, "end": end, "classification": "HAID", "type": "haid_selesai"}

THREE = [haid("2026-01-01T00:00:00+00:00", "2026-01-07T00:00:00+00:00"),
         haid("2026-01-29T00:00:00+00:00", "2026-02-05T00:00:00+00:00"),
         haid("2026-02-28T00:00:00+00:00", "2026-03-06T00:00:00+00:00")]

def test_averages():
    s = compute_cycle_stats(THREE, [])
    assert s["avg_haid_days"] == 6.3
    assert s["avg_cycle_days"] == 29.0
    assert s["avg_suci_days"] == 22.5
    assert [h["cycle_days"] for h in s["history"]] == [None, 30, 28]

def test_empty():
    s = compute_cycle_stats([], [])
    assert s["history"] == [] and s["avg_haid_days"] is None and s["cycle_count"] == 0

def test_long_gap_not_averaged():
    s = compute_cycle_stats(THREE + [haid("2026-09-01T00:00:00+00:00", "2026-09-07T00:00:00+00:00")], [])
    assert s["avg_cycle_days"] == 29.0

def test_nifas_breaks_cycle():
    nifas = {"start": "2026-02-10T00:00:00+00:00", "end": "2026-02-20T00:00:00+00:00",
             "classification": "NIFAS", "type": "melahirkan"}
    s = compute_cycle_stats(THREE + [nifas], [])
    assert s["avg_cycle_days"] == 28.0

def test_manual_history_inclusive_days():
    s = compute_cycle_stats([], [{"start": "2026-01-01", "end": "2026-01-07"}])
    assert s["history"][0]["haid_days"] == 7.0 and s["history"][0]["source"] == "manual"

def test_active_haid_ignored():
    p = haid("2026-01-01T00:00:00+00:00", "2026-01-03T00:00:00+00:00") | {"type": "haid_aktif"}
    assert compute_cycle_stats([p], [])["cycle_count"] == 0
```

- [ ] `python -m pytest tests/test_cycle_stats.py -v` → FAIL (modul belum ada).
- [ ] Implementasikan `compute_cycle_stats` di `backend/cycle_stats.py` (tanpa import dari `server`).
- [ ] Jalankan lagi → 6 PASS.
- [ ] Commit: `feat: compute cycle statistics`

### Task 1.2: Endpoint `GET /api/stats`

**Files:** Modify: `backend/server.py` (setelah route `/analyze`) · Test: `backend/tests/test_smoke_local.py`

**Interfaces:** Produces: `GET /api/stats` (perlu login) → hasil `compute_cycle_stats(analyze_cycle(logs, current)["periods"], current["previous_haid_periods"])`.

- [ ] Tulis tes `test_stats_new_user`: daftar lewat `/api/auth/register`, panggil `/api/stats` dengan token → 200, `history == []`. Tes `test_stats_needs_auth` → 401.
- [ ] Jalankan → FAIL 404. Tambahkan route. Jalankan → PASS.
- [ ] Commit: `feat: add stats endpoint`

### Task 1.3: Layar Statistik

**Files:** Create: `frontend/app/statistik.tsx` · Modify: `frontend/src/DrawerMenu.tsx` (menu baru setelah "Kalender Siklus": judul `Statistik Siklus`, subjudul `Riwayat dan rata-rata haid`, path `/statistik`), `frontend/app/(tabs)/index.tsx:162-172` (kartu statistik bisa diketuk → `/statistik`)

- [ ] Buat layar sesuai rancangan: `api.get('/stats')` dalam `useFocusEffect`, `HeaderBack`, state loading, kosong, error ("Gagal memuat. Tarik untuk mencoba lagi."). Tanggal diformat dengan `format(new Date(x), 'd MMM', { locale: localeId })`. Nilai `null` tampil `–`.
- [ ] Batang riwayat = `View` dengan lebar `haid_days / 15`. Tanpa library grafik.
- [ ] Di folder `frontend`: `npx tsc --noEmit` → tidak ada error baru.
- [ ] Coba manual dengan `npm run web`: akun baru (keadaan kosong), akun dengan 3 catatan (angka cocok).
- [ ] Commit: `feat: add cycle statistics screen`

---

## Fitur 2: Prediksi dan hitung mundur

**Contoh:** SimpleInnovation ("Menstruasi dalam 1 hari"), Leap.
**Sekarang:** `estimate_next_haid()` selalu menambah 28 hari dan hilang jika tanggalnya lewat. Field lama dibiarkan; ditambah field baru.

### Rancangan layar (menggantikan banner "Estimasi Haid Berikutnya")

```
┌──────────────────────────────┐
│  Perkiraan haid dalam        │
│          9 hari              │
│  sekitar 29 Maret            │
│  berdasarkan siklus 29 hari  │
│  Perkiraan saja, bukan       │
│  penentu hukum.              │
└──────────────────────────────┘
Hari ini : "Perkiraan haid hari ini"
Terlambat: "Lewat 4 hari dari perkiraan"
Data < 3 siklus: tambahan "Akan makin tepat setelah 3 siklus."
```

### Task 2.1: Fungsi prediksi

**Files:** Modify: `backend/cycle_stats.py`, `backend/tests/test_cycle_stats.py`

**Interfaces:**
- Consumes: hasil `compute_cycle_stats`, `periods`.
- Produces: `predict_next_haid(stats: dict, periods: list, now: datetime) -> dict | None`
  → `{"next_start": str, "days_until": int, "cycle_days_used": int, "confidence": "rendah" | "sedang"}`

Aturan:
- `None` jika `history` kosong, atau ada `NIFAS` yang mulai setelah haid terakhir.
- Panjang siklus = median 6 `cycle_days` terbaru yang tidak `None`, dibulatkan; jika tidak ada, 28.
- `days_until` = selisih tanggal (bukan jam); negatif berarti terlambat.
- `confidence` = `"sedang"` jika ada minimal 3 nilai dan selisih maksimum−minimum ≤ 7; selain itu `"rendah"`.

- [ ] Tambah tes:

```python
from datetime import datetime, timezone
from cycle_stats import predict_next_haid
at = lambda d: datetime.fromisoformat(d).replace(tzinfo=timezone.utc)

def test_predict_median():
    p = predict_next_haid(compute_cycle_stats(THREE, []), THREE, at("2026-03-20"))
    assert p["cycle_days_used"] == 29 and p["days_until"] == 9
    assert p["next_start"].startswith("2026-03-29") and p["confidence"] == "rendah"

def test_predict_late_is_negative():
    assert predict_next_haid(compute_cycle_stats(THREE, []), THREE, at("2026-04-02"))["days_until"] == -4

def test_predict_none_without_history():
    assert predict_next_haid(compute_cycle_stats([], []), [], at("2026-03-20")) is None

def test_predict_none_after_nifas():
    periods = THREE + [{"start": "2026-03-10T00:00:00+00:00", "end": "2026-04-10T00:00:00+00:00",
                        "classification": "NIFAS", "type": "melahirkan"}]
    assert predict_next_haid(compute_cycle_stats(periods, []), periods, at("2026-05-01")) is None
```

- [ ] FAIL → implementasi → PASS. Commit: `feat: predict next period from personal cycle length`

### Task 2.2: Kirim di `/analyze` dan tampilkan

**Files:** Modify: `backend/server.py` (route `/analyze`), `frontend/app/(tabs)/index.tsx:16-23,138-149`

**Interfaces:** Produces: field `prediction` di respons `/analyze`; `null` jika `current_status != "SUCI"`.

- [ ] Tes `test_analyze_has_prediction_key`: akun baru → `body["prediction"] is None` dan `"next_haid_estimate" in body`.
- [ ] FAIL → tambahkan field di route (jangan ubah `analyze_cycle`) → PASS.
- [ ] Ganti banner dengan kartu sesuai rancangan, pertahankan `testID="next-haid-banner"`.
- [ ] `npx tsc --noEmit`, coba manual tiga teks (akan datang, hari ini, terlambat).
- [ ] Commit: `feat: show period countdown on home`

---

## Fitur 3: Pengingat

**Contoh:** Clue (jam dan pesan bisa diatur).
Notifikasi lokal di ponsel, tanpa server. Di web fitur ini disembunyikan.

### Rancangan layar

```
┌──────────────────────────────┐
│ ← Pengingat                  │
│ Sebelum perkiraan haid  [●○] │
│   Berapa hari sebelum  [ 2 ] │
│   Jam                [07:00] │
│ Cek suci saat haid      [○●] │
│   Jam                [17:00] │
│ Teks notifikasi              │
│ [Ada pengingat untukmu     ] │
│ Teks ini terlihat di layar   │
│ kunci.                       │
└──────────────────────────────┘
```

### Task 3.1: Penjadwal

**Files:** Create: `frontend/src/reminders.ts`

**Interfaces:**

```ts
export type ReminderSettings = {
  beforeHaid: boolean; daysBefore: number; beforeHour: number;
  checkSuci: boolean; checkHour: number; message: string;
};
export const defaultSettings: ReminderSettings; // false, 2, 7, false, 17, 'Ada pengingat untukmu'
export function reminderDate(nextStartISO: string, s: ReminderSettings, now: Date): Date | null; // null jika sudah lewat
export async function loadSettings(): Promise<ReminderSettings>;
export async function saveSettings(s: ReminderSettings): Promise<void>;
export async function syncReminders(nextStartISO: string | null, status: string): Promise<void>;
export async function cancelAllReminders(): Promise<void>;
```

- [ ] `npx expo install expo-notifications`.
- [ ] Implementasikan. `syncReminders` selalu membatalkan semua dulu lalu menjadwalkan ulang (mencegah notifikasi ganda). `checkSuci` = harian, hanya saat `status === 'HAID'`. Pengaturan disimpan di `expo-secure-store`. Semua fungsi tidak berbuat apa-apa di web.
- [ ] `npx tsc --noEmit`. Commit: `feat: local reminder scheduler`

### Task 3.2: Layar dan sambungan

**Files:** Create: `frontend/app/pengingat.tsx` · Modify: `frontend/src/DrawerMenu.tsx`, `frontend/app/(tabs)/index.tsx` (panggil `syncReminders` setelah `/analyze`), `frontend/src/auth.tsx:70` (panggil `cancelAllReminders` di `signOut`)

- [ ] Buat layar. Minta izin notifikasi saat toggle pertama dinyalakan; jika ditolak, toggle kembali mati dengan pesan `Izinkan notifikasi di pengaturan ponsel.`
- [ ] Uji di ponsel Android (development build): jadwalkan 2 menit ke depan, tutup app, notifikasi muncul. Logout → tidak ada notifikasi tersisa. Izin ditolak → pesan muncul.
- [ ] Commit: `feat: reminder settings screen`

---

## Fitur 4: Hapus akun dan ekspor data

**Contoh:** Flo (hapus di app), Leap (PDF).
Google Play mewajibkan app berakun menyediakan hapus akun di dalam app **dan** lewat tautan web.

### Rancangan (bagian bawah Profil)

```
Data Saya
[ Unduh data saya (JSON) ]
[ Buat laporan PDF       ]
[ Hapus akun             ]  ← merah

Dialog: "Semua catatan akan dihapus permanen dan tidak bisa
dikembalikan." [Kata sandi______]  [Batal] [Hapus]
```

### Task 4.1: Endpoint

**Files:** Modify: `backend/server.py` · Test: `backend/tests/test_smoke_local.py`

**Interfaces:** Produces:
- `GET /api/export` → `{"exported_at": str, "user": UserOut, "logs": BloodLog[]}` (tanpa `hashed_password`).
- `DELETE /api/auth/me` body `{"password": str}` → `{"ok": true}`; sandi salah → 403.

- [ ] Tes: `test_export_has_no_password` (`"hashed_password" not in response.text`, log yang dibuat muncul); `test_delete_wrong_password` → 403 dan login masih bisa; `test_delete_account` → 200, lalu login → 401, dan query `blood_logs` untuk user itu kosong; `test_delete_leaves_other_user` (data pengguna kedua utuh). Untuk DELETE dengan body pakai `client.request("DELETE", ...)`.
- [ ] FAIL → implementasi (hapus `blood_logs` milik user, lalu `users`, satu transaksi) → PASS.
- [ ] Commit: `feat: export data and delete account`

### Task 4.2: Tombol di Profil

**Files:** Modify: `frontend/app/(tabs)/profil.tsx` · Create: `frontend/src/exportData.ts`

**Interfaces:** Produces: `exportJson(): Promise<void>`, `exportPdf(): Promise<void>`.

- [ ] `npx expo install expo-print expo-sharing expo-file-system`.
- [ ] `exportJson`: web = unduh Blob; ponsel = tulis file lalu bagikan.
- [ ] `exportPdf`: HTML berisi nama, ringkasan `/stats`, tabel catatan (tanggal, warna, jenis, catatan). **Escape** isi catatan pengguna sebelum dimasukkan ke HTML.
- [ ] Dialog hapus akun; sukses → `signOut()` → layar login.
- [ ] Uji manual di web dan Android, termasuk catatan berisi `<b>tes</b>` yang harus tampil apa adanya di PDF.
- [ ] Commit: `feat: data controls in profile`

### Task 4.3: Halaman web hapus akun

- [ ] Sediakan halaman publik yang menjelaskan cara menghapus akun, dan isikan URL-nya di Play Console (Data safety). Isi alamat kontak Anda sendiri.

---

## Fitur 5: Mode remaja

**Contoh:** SimpleInnovation (Mode Sederhana), Oky (bahasa remaja).
Untuk yang baru baligh: bahasa sederhana, layar lebih ringkas. Hukum yang ditampilkan sama; hanya cara menjelaskannya berbeda.

### Rancangan Beranda

```
┌──────────────────────────────┐
│ Hai, Aisyah 🌸               │
│ ┌──────────────────────────┐ │
│ │ Kamu sedang HAID         │ │
│ │ Hari ke-3                │ │
│ └──────────────────────────┘ │
│ Yang perlu kamu lakukan:     │
│ • Belum shalat dan puasa dulu│
│ • Kalau darah berhenti,      │
│   mandi wajib                │
│ [ Darahku sudah berhenti ]   │
│ [ Cara mandi wajib → ]       │
└──────────────────────────────┘
Disembunyikan: statistik, kartu Usia Hijriyah, menu Simulasi.
```

### Task 5.1: Teks (butuh persetujuan ustadzah)

**Files:** Create: `frontend/src/teenCopy.ts`

**Interfaces:** Produces: `teenCopy: Record<'HAID'|'NIFAS'|'ISTIHADHOH'|'SUCI', { title: string; todo: string[] }>`

- [ ] Tulis draf berdasarkan teks `get_ibadah_instruksi()` di `server.py` tanpa menambah hukum baru.
- [ ] **Berhenti:** kirim draf ke ustadzah. Lanjut setelah disetujui.

### Task 5.2: Pengaturan dan tampilan

**Files:** Create: `frontend/src/teenMode.tsx` (`TeenModeProvider`, `useTeenMode(): { teen: boolean; setTeen(v: boolean): void }`, disimpan di secure-store, `localStorage` di web) · Modify: `frontend/app/_layout.tsx`, `frontend/app/(tabs)/index.tsx`, `frontend/app/(tabs)/profil.tsx`, `frontend/src/DrawerMenu.tsx`

- [ ] Toggle `Mode Remaja` di Profil. Default mati.
- [ ] Saat aktif, tampilkan Beranda sesuai rancangan dan sembunyikan menu Simulasi.
- [ ] Uji manual keempat status, mode aktif dan mati; setelah app ditutup-buka pilihan tetap.
- [ ] Commit: `feat: teen mode`

---

## Fitur 6: Gejala dan suasana hati

**Contoh:** Clue dan Leap (ubin ikon sekali ketuk). Mulai dengan 12 item saja.
Data ini **tidak dipakai** Fiqh Engine.

### Rancangan layar

```
┌──────────────────────────────┐
│ ← Hari Ini, 11 Des           │
│ Suasana hati                 │
│ [Senang][Biasa][Sedih][Marah]│
│ Gejala                       │
│ [Nyeri perut][Pusing][Lelah] │
│ [Nyeri pinggang][Mual]       │
│ [Jerawat][Susah tidur]       │
│ [Kembung]                    │
│ Catatan [__________________] │
│          [ Simpan ]          │
└──────────────────────────────┘
```

### Task 6.1: Tabel dan endpoint

**Files:** Modify: `backend/server.py` · Test: `backend/tests/test_smoke_local.py`

**Interfaces:** Produces:
- Tabel `daily_logs(id, user_id FK users.id, date "YYYY-MM-DD", mood nullable, symptoms JSON, note nullable)`, unik `(user_id, date)`. Dibuat otomatis oleh `create_all` saat startup.
- `mood`: `senang | biasa | sedih | marah`.
- `symptoms`: `nyeri_perut, pusing, lelah, nyeri_pinggang, mual, jerawat, susah_tidur, kembung`.
- `PUT /api/daily-logs/{date}` (buat atau ganti), `GET /api/daily-logs?from=&to=`.

- [ ] Tes: simpan dua kali tanggal sama → hanya satu baris berisi nilai terakhir; gejala tak dikenal → 422; tanggal `2026-13-40` → 422; pengguna lain tidak melihatnya.
- [ ] Tes: `/api/export` memuat `daily_logs`; setelah hapus akun tidak ada baris `daily_logs` tersisa.
- [ ] FAIL → implementasi (termasuk memperbarui export dan delete dari Task 4.1) → PASS.
- [ ] Commit: `feat: daily symptom logs`

### Task 6.2: Layar

**Files:** Create: `frontend/app/gejala.tsx` · Modify: `frontend/app/(tabs)/index.tsx` (tombol `Catat gejala hari ini`)

- [ ] Buat layar; tanggal dari zona waktu ponsel (`format(new Date(), 'yyyy-MM-dd')`); isi yang sudah tersimpan dimuat kembali.
- [ ] `npx tsc --noEmit`, uji manual simpan lalu buka lagi.
- [ ] Commit: `feat: symptom logging screen`

---

## 4. Nanti (belum dirancang rinci)

| fitur | contoh | syarat sebelum dikerjakan |
| --- | --- | --- |
| Pencarian dan kategori di Panduan | Oky | konten ditinjau ahli |
| Pengingat mandi wajib dan qadha | milik sendiri | aturan disahkan (rencana induk Fase 5) |
| Tingkat aliran darah | Clue, Leap | keputusan fikih soal hubungannya dengan tamyiz |
| Pakai tanpa internet | Oky | rencana induk Fase 8 |
| Mode hamil, berbagi pasangan | Flo | reviewer medis |
| Komunitas | Flo | moderator |
