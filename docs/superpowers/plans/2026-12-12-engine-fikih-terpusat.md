# Engine Fikih Terpusat Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Semua hukum darah wanita dihitung oleh satu paket `backend/fiqh/`, satu aturan per berkas, dengan rujukan kitab dan tes.

**Architecture:** Paket Python murni (tanpa FastAPI, database, jam sistem). Catatan darah dikelompokkan per siklus, registry memilih tepat satu aturan per siklus, aturan menghasilkan segmen `[start, end)`, lalu segmen diurai menjadi status per tanggal. `server.py` hanya menerjemahkan data.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy async, hijridate, pytest; frontend Expo/React Native (TypeScript).

**Spec:** `docs/superpowers/specs/2026-12-12-engine-fikih-terpusat-design.md`

## Global Constraints

- Madzhab Syafi'i saja. Batas: haid 24 jam s.d. 15 hari; suci minimal 15 hari; nifas maksimal 60 hari.
- `backend/fiqh/` tidak mengimpor `fastapi`, `sqlalchemy`, atau `server`, dan tidak memanggil `datetime.now`.
- Respons `/analyze` dan `/simulate` mempertahankan semua field lama; hanya boleh menambah. Ejaan `ISTIHADHOH` dipertahankan.
- Setiap aturan punya `id`, `rujukan`, `penjelasan`, dan berkas tes sendiri.
- Teks hukum baru ditandai menunggu persetujuan ustadz/ustadzah sebelum rilis.
- **Jangan menjalankan** `test_muslimah_backend.py` dan `test_previous_haid_periods.py` tanpa memeriksa alamat servernya: `conftest.py` menunjuk server publik, dan tes itu membuat akun di sana. Jalankan hanya terhadap server lokal.
- Jangan pakai `git add -A` (ada `.metro-cache` dan `__pycache__` yang belum dilacak). Sebut berkasnya satu per satu.

## Review Focus

1. Dua catatan darah tumpang tindih atau ganda: digabung, jam tidak dihitung dua kali (Task 2).
2. Catatan lama lupa dihentikan lalu ada catatan baru: catatan lama ditutup di awal catatan baru (Task 2).
3. `end_time` sebelum `start_time`: ditolak dengan 422, bukan dihitung (Task 3).
4. `kebiasaan_haid_hari` 0 atau 40: ditolak dengan 422 (Task 3).
5. Darah dicatat pukul 23.00 WIB: tanggalnya mengikuti zona pengguna, bukan UTC (Task 6).

---

### Task 0: Persiapan

**Files:** Create: `backend/.venv/` (sudah diabaikan git)

- [ ] **Step 1:** Perubahan yang belum di-commit di `main` adalah dasar rencana ini. Dengan persetujuan pemilik: buat branch `feat/engine-fikih`, commit `backend/`, `frontend/app/`, `frontend/src/`, `docs/` (tanpa `__pycache__`).
- [ ] **Step 2:** Siapkan lingkungan:
```powershell
python -m venv backend\.venv; backend\.venv\Scripts\pip install fastapi==0.110.1 "pydantic>=2.6.4" email-validator pyjwt bcrypt==4.1.3 python-dotenv hijridate "sqlalchemy[asyncio]" asyncpg greenlet httpx pytest requests
```
- [ ] **Step 3:** Rekam kondisi awal:
```powershell
$env:JWT_SECRET='test-only'; backend\.venv\Scripts\python -m pytest backend/tests/test_simulation.py backend/tests/test_hijri_age.py -q
```
Expected: semua lulus. Jika ada yang gagal, catat sebelum mengubah apa pun.

---

## Tahap 1: Pindah dengan pengaman

### Task 1: Rekaman perilaku sekarang

**Files:**
- Create: `backend/tests/fiqh/__init__.py`, `backend/tests/fiqh/skenario.py`, `backend/tests/fiqh/rekam_golden.py`, `backend/tests/fiqh/golden.json`, `backend/tests/fiqh/test_golden.py`

**Interfaces:**
- Consumes: `server.analyze_cycle(logs: list[dict], user: dict, now: datetime) -> dict`
- Produces: `SKENARIO: dict[str, tuple[list[dict], dict, datetime]]`; `ringkas(hasil: dict) -> dict` berisi `current_status`, `ibadah`, `periods`, `stats` (tanpa `next_haid_estimate`, karena bergantung jam sistem).

- [ ] **Step 1:** Tulis skenario dengan `now` tetap: kosong; haid 6 hari; 10 jam; masih keluar 12 jam; dua darah berjeda dalam 15 hari; 19 hari satu warna (mubtada'ah dan mu'tadah); 6 hari merah tua lalu 14 hari flek; melahirkan 10 hari; nifas 70 hari; dua siklus berjeda 20 hari.
- [ ] **Step 2:** Rekam `golden.json` dari kode yang sekarang.
- [ ] **Step 3:** Tes:
```python
@pytest.mark.parametrize("nama", SKENARIO)
def test_sama_dengan_rekaman(nama):
    logs, user, now = SKENARIO[nama]
    assert ringkas(analyze_cycle(logs, user, now=now)) == GOLDEN[nama]
```
Run: `backend\.venv\Scripts\python -m pytest backend/tests/fiqh -q`. Expected: PASS.
- [ ] **Step 4:** Commit `test: rekam perilaku engine sebelum dipindah`.

### Task 2: Tipe, konstanta, dan garis waktu

**Files:**
- Create: `backend/fiqh/{__init__,types,constants,timeline}.py`, `backend/tests/fiqh/helpers.py`, `backend/tests/fiqh/test_timeline.py`

**Interfaces (Produces):**
```python
class Status(str, Enum): HAID="HAID"; NIFAS="NIFAS"; ISTIHADHAH="ISTIHADHOH"; SUCI="SUCI"; RAGU="RAGU"
class Bersuci(str, Enum): TIDAK_SHALAT="tidak_shalat"; WUDHU="wudhu"; MANDI="mandi"

@dataclass(frozen=True)
class Episode: id: str; start: datetime; end: datetime | None; color: str; event_type: str
@dataclass(frozen=True)
class Profil:
    birth_date: date | None = None
    adat_haid_hari: int = 7
    riwayat: tuple[tuple[date, date], ...] = ()
    pernah_haid: bool = False
    tz_offset_menit: int = 0
@dataclass(frozen=True)
class Siklus: episodes: tuple[Episode, ...]; start: datetime; end: datetime; masih_keluar: bool; jenis: str  # "haid" | "nifas"
@dataclass(frozen=True)
class Segmen: start: datetime; end: datetime; status: Status; type: str; rule_id: str; bersuci: Bersuci; event_id: str
@dataclass(frozen=True)
class Rujukan: kitab: str; halaman: str; url: str

def susun_siklus(episodes: list[Episode], now: datetime) -> list[Siklus]
```
`constants.py`: `MIN_HAID_JAM=24`, `MAX_HAID_HARI=15`, `MIN_SUCI_HARI=15`, `MAX_NIFAS_HARI=60`, `WARNA_KUAT={"black","dark_red"}`.

`helpers.py`: `d(n, jam=0)` = `datetime(2026,1,1,tzinfo=utc) + timedelta(days=n-1, hours=jam)`; `darah(dari, sampai, warna="dark_red", jenis="haid")` menghasilkan `Episode` untuk hari `dari..sampai` inklusif (`end = d(sampai+1)`; `sampai=None` berarti masih keluar).

- [ ] **Step 1:** Tes gagal:
```python
def test_jeda_15_hari_memisah_siklus():
    assert len(susun_siklus([darah(1, 5), darah(21, 25)], now=d(30))) == 2
def test_jeda_14_hari_satu_siklus():
    assert len(susun_siklus([darah(1, 5), darah(20, 24)], now=d(30))) == 1
def test_catatan_tumpang_tindih_digabung():
    s, = susun_siklus([darah(1, 5), darah(3, 7)], now=d(30))
    assert jam_keluar(s) == 7 * 24
def test_catatan_lupa_dihentikan_ditutup_oleh_catatan_berikutnya():
    s, = susun_siklus([darah(1, None), darah(4, 6)], now=d(30))
    assert s.end == d(7) and not s.masih_keluar
```
Tambahkan `jam_keluar(s: Siklus) -> float` di `timeline.py`. Penggabungan tumpang tindih hanya untuk warna sama; warna berbeda: catatan lebih awal dipotong di awal catatan berikutnya.
- [ ] **Step 2:** Jalankan, Expected: FAIL (`ModuleNotFoundError: fiqh`). Tambahkan `sys.path` di `backend/tests/fiqh/__init__.py` bila perlu.
- [ ] **Step 3:** Implementasi. Melahirkan/keguguran selalu membuka siklus `nifas` berisi catatan itu saja (perilaku sekarang).
- [ ] **Step 4:** PASS. Commit `feat(fiqh): tipe dan pengelompokan siklus`.

### Task 3: Aturan, registry, dan sambungan ke server

**Files:**
- Create: `backend/fiqh/{registry,engine,tamyiz}.py`, `backend/fiqh/rules/{__init__,haid_biasa,nifas,mubtadaah_mumayyizah,mubtadaah_ghairu_mumayyizah,mutadah_mumayyizah,mutadah_ghairu_mumayyizah}.py`, satu `backend/tests/fiqh/test_<aturan>.py` per aturan
- Modify: `backend/server.py:267-600` (ganti isi `classify_*` dengan panggilan engine), `backend/server.py:127-200` (validasi)

**Interfaces (Produces):**
```python
class Aturan(Protocol):
    id: str; rujukan: tuple[Rujukan, ...]; penjelasan: str
    def berlaku(self, s: Siklus, p: Profil) -> bool: ...
    def hitung(self, s: Siklus, p: Profil) -> list[Segmen]: ...
def pilih(s: Siklus, p: Profil) -> Aturan        # LookupError bila jumlah yang berlaku != 1
def cari_tamyiz(s: Siklus) -> tuple[datetime, datetime] | None   # tamyiz.py
@dataclass(frozen=True)
class Hasil: segmen: list[Segmen]; penjelasan: list[str]; rujukan: list[Rujukan]; data_kurang: list[str]
def evaluate(episodes: list[Episode], profil: Profil, now: datetime) -> Hasil
```
`evaluate` meneruskan "sudah pernah haid" dari siklus sebelumnya ke siklus berikutnya (`dataclasses.replace(profil, pernah_haid=True)`). `data_kurang` berisi `"birth_date"` bila kosong. Rujukan: *Mughni al-Muhtaj* 1/285-289, `https://shamela.ws/book/11444/201` s.d. `/205`.

- [ ] **Step 1:** Tes gagal per aturan, misalnya:
```python
def test_mubtadaah_ghairu_haid_sehari_semalam():
    h = evaluate([darah(1, 20)], Profil(), now=d(40))
    assert [(s.status, s.start, s.end) for s in h.segmen] == [
        (Status.HAID, d(1), d(2)), (Status.ISTIHADHAH, d(2), d(21))]
def test_tepat_satu_aturan():
    for eps in ([darah(1, 6)], [darah(1, 20)], [darah(1, 6, "black"), darah(7, 20, "spotting")]):
        for p in (Profil(), Profil(pernah_haid=True)):
            for s in susun_siklus(eps, d(40)):
                pilih(s, p)
```
- [ ] **Step 2:** FAIL, lalu implementasi dengan **meniru persis** `classify_haid_cycle` dan `classify_nifas`, termasuk `type` lama (`haid_aktif`, `haid_selesai`, `kurang_24jam`, `mumayyizah_haid`, `darah_lemah`, `mutadah`, `mubtadaah`, `lewat_15hari`, `melahirkan`, `keguguran`, `nifas_lewat`). Registry berupa daftar tersurat.
- [ ] **Step 3:** `analyze_cycle` memanggil `evaluate` lalu mengubah segmen menjadi `periods`. Di `server.py`, `kebiasaan_haid_hari: int = Field(7, ge=1, le=15)`; `BloodLogCreate`, `BloodLogUpdate`, dan `SimulationLogItem` menolak `end_time < start_time`. Tambahkan tes `TestClient` `/api/simulate` untuk kedua penolakan itu (422), dan untuk `kebiasaan_haid_hari` 0 serta 40 (422). Tambahkan tes batas: 23 jam `ISTIHADHOH`, 24 jam `HAID`, 15 hari `HAID`, 16 hari mustahadhah. `update_log` membandingkan dengan `start_time` tersimpan.
- [ ] **Step 4:** Run `backend\.venv\Scripts\python -m pytest backend/tests/fiqh backend/tests/test_simulation.py backend/tests/test_hijri_age.py -q`. Expected: semua PASS, **golden tidak diubah**.
- [ ] **Step 5:** Commit `refactor(fiqh): pindahkan hukum ke paket fiqh`.

### Task 4: Statistik terpisah dan hapus salinan frontend

**Files:**
- Create: `backend/stats.py`, `backend/tests/fiqh/test_stats.py`
- Delete: `frontend/src/fiqhSimulation.ts`; Create: `frontend/src/fiqhTypes.ts` (hanya tipe `BloodColor`, `SimulationRange`, `SimulationResult`)
- Modify: `frontend/app/simulasi.tsx:35-39,223-266`, `backend/server.py` (`estimate_next_haid`, statistik)

**Interfaces (Produces):** `perkiraan_haid_berikutnya(segmen: list[Segmen], riwayat, now: datetime) -> datetime | None`; `rata_lama_haid(segmen, riwayat, cadangan: int) -> tuple[float, int]`.

- [ ] **Step 1:** Tes: haid mulai `d(1)`, `now=d(10)` menghasilkan `d(29)`; `now=d(40)` menghasilkan `None`.
- [ ] **Step 2:** Implementasi, pindahkan dari `server.py`, golden tetap PASS.
- [ ] **Step 3:** Di `simulasi.tsx`, hapus fallback. Di `catch`: `setResult(null)` dan tampilkan "Simulasi butuh koneksi ke server. Periksa internet lalu coba lagi." dengan pola `Alert`/`window.alert` yang sudah dipakai di berkas itu.
- [ ] **Step 4:** `cd frontend; npx tsc --noEmit`. Expected: tidak ada error baru. Commit `refactor: satu sumber hukum di backend`.

---

## Tahap 2: Perbaiki yang salah

Setiap task di tahap ini: tulis tes, lihat FAIL, perbaiki, lihat PASS. Bila golden berubah, jalankan `rekam_golden.py`, baca diff-nya, dan sebutkan alasannya di pesan commit.

### Task 5: Status simulasi pada tanggal darah terakhir

**Files:** Modify `backend/server.py` (`simulate`); Test `backend/tests/test_simulation.py`

- [ ] **Step 1:** Tes: darah `2026-01-01` s.d. `2026-01-06` dikirim hari ini, `current_status == "HAID"` dan `ibadah.shalat == "haram"`.
- [ ] **Step 2:** Status diambil dari segmen yang memuat saat terakhir darah (`max_end - 1 detik`), bukan dari `now`. Catatan tanpa `end_time` tetap dinilai pada `now`.
- [ ] **Step 3:** PASS, commit `fix: status simulasi kasus lampau`.

### Task 6: Status per tanggal dari engine

**Files:** Create `backend/fiqh/harian.py`, `backend/tests/fiqh/test_harian.py`; Modify `backend/server.py` (`/analyze?tz_offset_menit=`, `SimulationRequest.tz_offset_menit`), `frontend/app/simulasi.tsx:211-255`, `frontend/app/(tabs)/kalender.tsx:28-60`, `frontend/app/(tabs)/index.tsx:35`

**Interfaces (Produces):** `@dataclass Hari: tanggal: date; status: Status; bersuci: Bersuci; rule_id: str`; `ke_harian(segmen: list[Segmen], tz_offset_menit: int) -> list[Hari]`; `Hasil.hari`. API menambah `days: [{date, status, bersuci, rule_id}]`.

- [ ] **Step 1:** Tes:
```python
def test_akhir_eksklusif():
    h = evaluate([darah(1, 5)], Profil(), now=d(30))
    assert [x.tanggal.day for x in h.hari] == [1, 2, 3, 4, 5]
def test_tanggal_ikut_zona_pengguna():
    e = Episode("a", datetime(2026,1,1,16,tzinfo=utc), datetime(2026,1,3,16,tzinfo=utc), "dark_red", "haid")
    h = evaluate([e], Profil(tz_offset_menit=420), now=d(30))
    assert h.hari[0].tanggal == date(2026, 1, 1) and h.hari[-1].tanggal == date(2026, 1, 3)
def test_setiap_tanggal_tepat_satu_status():
    h = evaluate([darah(1, 20), darah(40, 44)], Profil(), now=d(60))
    tgl = [x.tanggal for x in h.hari]
    assert tgl == [tgl[0] + timedelta(days=i) for i in range(len(tgl))]
```
- [ ] **Step 2:** Implementasi: satu baris per tanggal dari segmen pertama sampai terakhir; celah = `SUCI`. Bila satu tanggal kena dua segmen, urutan prioritas: `NIFAS`, `HAID`, `RAGU`, `ISTIHADHOH`, `SUCI`.
- [ ] **Step 3:** Frontend membaca `days` (tidak lagi `eachDayOfInterval` atas `periods`) dan mengirim `tz_offset_menit = -new Date().getTimezoneOffset()`.
- [ ] **Step 4:** Tes PASS, `npx tsc --noEmit`, lalu di browser: simulasi tanggal 1-5 mewarnai tepat 5 hari. Commit `fix: kalender kelebihan satu hari`.

### Task 7: Tamyiz relatif

**Files:** Modify `backend/fiqh/tamyiz.py`, `constants.py`; Test `backend/tests/fiqh/test_tamyiz.py`

- [ ] **Step 1:** Tes: coklat 1-5 lalu kuning 6-20 menghasilkan haid 1-5. Hitam 1-6 lalu merah 7-25 menghasilkan haid 1-6. Merah tua 1-10, flek 11-16, dan darah masih keluar (lemah baru 6 hari) tidak diubah hukumnya sebelum lewat 15 hari total. Hitam 1-10, flek 11-18, hitam 19-25 bukan tamyiz (lemah kurang dari 15 hari padahal darah berlanjut).
- [ ] **Step 2:** `PERINGKAT_WARNA = {"black":5,"dark_red":4,"brown":3,"yellow":2,"spotting":1}`. Darah kuat = peringkat tertinggi yang muncul dalam siklus. Syarat: 24 jam ≤ kuat ≤ 15 hari; bila darah lemah disusul darah kuat lagi, lemah di antaranya ≥ 15 hari.
- [ ] **Step 3:** PASS, commit `fix: tamyiz membandingkan warna secara relatif`.

### Task 8: Adat dan pengulangan tiap daur

**Files:** Create `backend/fiqh/adat.py`; Modify `rules/{mutadah_ghairu_mumayyizah,mubtadaah_ghairu_mumayyizah,mutadah_mumayyizah}.py`, `engine.py`; Test `backend/tests/fiqh/test_adat.py`

**Interfaces (Produces):** `@dataclass Adat: haid_hari: float; suci_hari: float; mulai: date | None`; `adat_terakhir(profil: Profil, segmen_sebelumnya: list[Segmen]) -> Adat`.

Urutan sumber lama haid: haid sah terakhir di log, lalu `riwayat` terakhir, lalu `adat_haid_hari`. `suci_hari` dari jarak dua haid terakhir, cadangan `30 - haid_hari`. Haid yang sah cukup sekali untuk menjadi adat.

- [ ] **Step 1:** Tes: `riwayat` 5 hari lalu darah 20 hari satu warna menghasilkan haid 5 hari. Mubtada'ah darah 70 hari menghasilkan haid hari ke-1, 31, 61. Mu'tadah adat 7 hari / suci 23 darah 70 hari menghasilkan haid 1-7, 31-37, 61-67. Adat mulai tanggal 5 dan darah mulai tanggal 1 selama 25 hari menghasilkan haid tanggal 5-11. Adat 5 hari, haid tanggal 1-5 lalu lemah, lalu kuat di hari 26-30: keduanya haid.
- [ ] **Step 2:** Implementasi. Mumayyizah: daur tanpa tamyiz kembali ke adat yang dibentuk tamyiz sebelumnya. Rujukan *Mughni* 1/287-289.
- [ ] **Step 3:** PASS, commit `fix: adat dari haid terakhir dan diulang tiap daur`.

### Task 9: Nifas

**Files:** Modify `timeline.py`, `rules/nifas.py`; Create `rules/nifas_lewat_60.py`, `backend/tests/fiqh/test_nifas.py`

- [ ] **Step 1:** Tes: melahirkan hari 1-10 lalu darah hari 14-18 semuanya `NIFAS`, hari 11-13 juga `NIFAS`. Darah hari 26 setelah nifas berhenti hari 10 (jeda 15 hari) adalah `HAID`. Darah hari 1-70 tanpa tamyiz, belum pernah nifas: `NIFAS` hanya sesaat (`end = start + 1 menit`), sisanya bukan nifas. Sama, dengan nifas sebelumnya 40 hari: `NIFAS` 40 hari. Hitam 1-30 lalu flek 31-70: `NIFAS` 1-30.
- [ ] **Step 2:** Implementasi: catatan haid yang mulai dalam 60 hari sejak lahir dengan jeda < 15 hari masuk siklus nifas. Lewat 60 hari: tamyiz (kuat ≤ 60), lalu adat nifas dari catatan melahirkan sebelumnya, lalu sesaat; setelahnya suci selama `suci_hari` adat (cadangan 29) lalu haid menurut adat (cadangan 1 hari). Rujukan *Raudhah* 1/178 (`https://shamela.ws/book/499/176`), *Majmu'* 2/531 (`https://shamela.ws/book/2186/1059`). Baca kedua halaman itu dan halaman sesudahnya sebelum menulis aturan.
- [ ] **Step 3:** PASS, commit `fix: nifas susulan dan nifas lewat 60 hari`.

### Task 10: Satu batas usia haid

**Files:** Create `backend/fiqh/usia.py`, `rules/usia_haid.py`, `backend/tests/fiqh/test_usia.py`; Modify `server.py` (`is_eligible_haid`, `calculate_hijri_age_and_threshold`, teks penjelasan), `backend/tests/test_hijri_age.py`

**Interfaces (Produces):** `tanggal_genap_9_hijriyah(lahir: date) -> date`; `tanggal_boleh_haid(lahir: date) -> date` = genap 9 tahun dikurangi **15** hari (kurang dari 16 hari; menunggu ustadzah).

- [ ] **Step 1:** Tes: pada `genap - 16 hari` belum boleh; `genap - 15 hari` boleh. `POST /logs` dan `/check-hijri-age` sepakat di kedua tanggal.
- [ ] **Step 2:** Keduanya memakai `usia.py`; hapus `MIN_USIA_HAID_DAYS`. `usia_haid` berlaku bila siklus haid mulai sebelum tanggal boleh: `ISTIHADHOH`, `type="belum_usia"`; aturan lain mengecualikannya. `POST /logs` tetap menolak 422 seperti sekarang.
- [ ] **Step 3:** PASS, commit `fix: satu batas usia haid berbasis hijriyah`.

---

## Tahap 3: Mustahadhah yang lupa adat (nomor 5-7)

### Task 11: Aturan ihtiyath di engine

**Files:** Create `backend/fiqh/ihtiyath.py`, `rules/{mutahayyirah,ingat_qadr_lupa_waktu,ingat_waktu_lupa_qadr}.py`, tiga berkas tes; Modify `types.py`, `registry.py`, `rules/mutadah_ghairu_mumayyizah.py`

**Interfaces (Produces):** `Profil` mendapat `ingatan: str = "ingat_semua"` (`ingat_semua|lupa_semua|ingat_qadr|ingat_waktu`), `daur_mulai: date | None`, `daur_hari: int | None`, `jendela: tuple[int, int] | None`, `qadr_hari: int | None`, `hari_mulai: int | None`.
```python
def klasifikasi(kandidat: list[tuple[int, int]], daur: int) -> list[tuple[Status, Bersuci]]
# kandidat = (hari_awal, hari_akhir) inklusif, berbasis 1
```
Hari di semua kandidat: `HAID`. Di tidak satu pun: `SUCI`. Selainnya: `RAGU`, dengan `MANDI` bila `hari-1` adalah `hari_akhir` salah satu kandidat, selain itu `WUDHU`.

- [ ] **Step 1:** Tes dari *Mughni* 1/293 (`https://shamela.ws/book/11444/209`):
```python
def test_ingat_qadr():
    r = klasifikasi([(a, a+4) for a in range(2, 7)], 30)
    assert [s for s, _ in r] == [SUCI] + [RAGU]*4 + [HAID] + [RAGU]*4 + [SUCI]*20
    assert [b for _, b in r[1:5]] == [WUDHU]*4 and [b for _, b in r[6:10]] == [MANDI]*4
def test_ingat_waktu():
    r = klasifikasi([(1, n) for n in range(1, 16)], 30)
    assert [s for s, _ in r] == [HAID] + [RAGU]*14 + [SUCI]*15
    assert all(b == MANDI for _, b in r[1:15])
def test_ingat_qadr_tanpa_daur_dianggap_lupa_semua():
    h = evaluate([darah(1, 20)], Profil(pernah_haid=True, ingatan="ingat_qadr", qadr_hari=5), now=d(40))
    assert {x.status for x in h.hari} == {Status.RAGU} and "daur" in h.data_kurang
```
- [ ] **Step 2:** Implementasi. `lupa_semua`: semua hari `RAGU` + `MANDI`. Tiga aturan ini hanya berlaku bila mustahadhah, tanpa tamyiz, pernah haid; aturan mu'tadah ghairu dibatasi `ingat_semua`. Penjelasan `mutahayyirah` menyebut: dilarang jima', menyentuh mushaf, membaca Al-Qur'an di luar shalat; tetap shalat dan puasa; ada khilaf soal qadha shalat (*Mughni* 1/289-291).
- [ ] **Step 3:** PASS, commit `feat(fiqh): mutahayyirah dan ihtiyath`.

### Task 12: Simpan ingatan adat dan tampilkan hari ragu

**Files:** Modify `backend/server.py` (model, kolom, `ibadah` untuk `RAGU`), `frontend/src/{auth.tsx,theme.ts,fiqhTypes.ts}`, `frontend/app/(tabs)/{profil,kalender,index,panduan}.tsx`, `frontend/app/simulasi.tsx`; Test `backend/tests/test_simulation.py`

- [ ] **Step 1:** Tes: `/simulate` dengan `ingatan="lupa_semua"` dan darah 20 hari mengembalikan `current_status == "RAGU"`, `ibadah.shalat == "wajib"`.
- [ ] **Step 2:** Kolom `users.ingatan_adat` (JSON). `create_all` tidak mengubah tabel lama, jadi `init_db` menjalankan `ALTER TABLE users ADD COLUMN IF NOT EXISTS ingatan_adat JSON`. `UserProfileUpdate` dan `SimulationRequest` menerima field `Profil` dari Task 11.
- [ ] **Step 3:** UI: pertanyaan "Apakah Anda ingat kebiasaan haid Anda?" (ingat semua / lupa semua / ingat lamanya / ingat tanggal mulainya) dengan isian yang sesuai; warna `colors.status.RAGU` di kalender dan legenda; kartu Beranda untuk `RAGU`; Panduan memperbarui "4 Kategori" menjadi 7 keadaan dan teks nifas lewat 60 hari.
- [ ] **Step 4:** `npx tsc --noEmit`, coba di browser, commit `feat: tampilan mustahadhah yang lupa adat`.

### Task 13: Daftar periksa untuk ustadzah dan panduan menambah hukum

**Files:** Create `backend/fiqh/README.md`, `backend/fiqh/cetak_aturan.py`; Modify `docs/superpowers/plans/2026-12-11-roadmap-fitur-muslimah-cycle.md`

- [ ] **Step 1:** `cetak_aturan.py` mencetak `id`, `penjelasan`, `rujukan` semua aturan di registry sebagai markdown. Tes: setiap aturan punya rujukan dan penjelasan tidak kosong.
- [ ] **Step 2:** `README.md` memuat empat langkah "Menambah hukum baru" dari spec dan tabel "Perlu keputusan ustadz/ustadzah".
- [ ] **Step 3:** Di roadmap, ganti "Fiqh Engine tidak diubah" dengan rujukan ke paket `backend/fiqh/`.
- [ ] **Step 4:** Jalankan seluruh tes lokal, commit `docs: panduan aturan fikih`.
