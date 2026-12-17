// Tipe untuk layar simulasi. Hukumnya dihitung di backend.

export type BloodColor = 'black' | 'dark_red' | 'brown' | 'yellow' | 'spotting';

export interface SimulationRange {
  id: string;
  startDate: string; // YYYY-MM-DD
  endDate: string;   // YYYY-MM-DD
  color: BloodColor;
  eventType?: 'haid' | 'melahirkan' | 'keguguran';
}

interface FiqhPeriod {
  start: string;
  end: string;
  classification: DayStatus;
  type: string;
  color?: BloodColor;
}

export interface SimulationResult {
  current_status: DayStatus;
  ibadah: {
    shalat: 'wajib' | 'haram';
    puasa: 'wajib' | 'haram';
  };
  instruksi: string;
  periods: FiqhPeriod[];
  fiqh_explanations: string[];
  dayClassification: Record<string, DayStatus>;
  days: FiqhDay[];
  data_kurang: string[];
}

export type DayStatus = 'HAID' | 'NIFAS' | 'RAGU' | 'ISTIHADHOH' | 'SUCI';

/** Satu status per tanggal dari backend (`days`). */
export interface FiqhDay {
  date: string; // YYYY-MM-DD di zona waktu pengguna
  status: DayStatus;
  bersuci: 'tidak_shalat' | 'wudhu' | 'mandi';
  rule_id: string;
  keterangan: string; // hukum tanggal ini dari backend, ditampilkan apa adanya
}

/** Penanda teks hukum yang belum diperiksa, sama dengan MENUNGGU_USTADZAH di backend. */
export const MENUNGGU_USTADZAH = ' (Teks menunggu persetujuan ustadz/ustadzah.)';

export function petaHarian(days: FiqhDay[] | undefined): Record<string, DayStatus> {
  const m: Record<string, DayStatus> = {};
  for (const d of days || []) m[d.date] = d.status;
  return m;
}

/** Apa yang diingat tentang kebiasaan haid (field Profil di backend). */
export type Ingatan = 'ingat_semua' | 'lupa_semua' | 'ingat_qadr' | 'ingat_waktu';

export interface IngatanAdat {
  ingatan: Ingatan;
  daur_mulai?: string | null; // YYYY-MM-DD: hari ke-1 suatu daur
  daur_hari?: number | null; // panjang daur (haid + suci)
  // Hari daur (inklusif) tempat haid berada. Di layar boleh terisi sebagian; dikirim hanya bila lengkap.
  jendela?: [number | null, number | null] | null;
  qadr_hari?: number | null; // lama haid yang diingat
  hari_mulai?: number | null; // hari daur tempat haid dimulai
}

export const INGATAN_BAWAAN: IngatanAdat = { ingatan: 'ingat_semua' };

export const INGATAN_LABEL: Record<Ingatan, string> = {
  ingat_semua: 'Ingat semua',
  lupa_semua: 'Lupa semua',
  ingat_qadr: 'Ingat lamanya',
  ingat_waktu: 'Ingat tanggal mulainya',
};

/** Isian yang belum diisi untuk pilihan ingatan; kosong bila lengkap. */
export function ingatanKurang(i: IngatanAdat): string[] {
  const kurang: string[] = [];
  if (i.ingatan === 'ingat_qadr' || i.ingatan === 'ingat_waktu') {
    if (!i.daur_mulai) kurang.push('tanggal awal daur');
    if (!i.daur_hari) kurang.push('panjang daur');
  }
  if (i.ingatan === 'ingat_qadr' && !i.qadr_hari) kurang.push('lama haid');
  if (i.ingatan === 'ingat_waktu' && !i.hari_mulai) kurang.push('hari mulai haid');
  if (i.ingatan === 'ingat_qadr' && i.jendela && (i.jendela[0] == null) !== (i.jendela[1] == null)) {
    kurang.push('awal dan akhir rentang haid (isi keduanya atau kosongkan keduanya)');
  }
  return kurang;
}

/** Hanya field yang dipakai pilihan ingatan, agar sisa isian pilihan lain tidak ikut terkirim. */
export function rapikanIngatan(i: IngatanAdat): IngatanAdat {
  if (i.ingatan === 'ingat_qadr') {
    return { ingatan: i.ingatan, daur_mulai: i.daur_mulai || null, daur_hari: i.daur_hari ?? null,
      qadr_hari: i.qadr_hari ?? null,
      jendela: i.jendela && i.jendela[0] != null && i.jendela[1] != null ? [i.jendela[0], i.jendela[1]] : null };
  }
  if (i.ingatan === 'ingat_waktu') {
    return { ingatan: i.ingatan, daur_mulai: i.daur_mulai || null, daur_hari: i.daur_hari ?? null,
      hari_mulai: i.hari_mulai ?? null };
  }
  return { ingatan: i.ingatan };
}

/** Alasan penolakan dari server (422); null bila bukan penolakan masukan. */
export function alasanPenolakan(e: any): string | null {
  if (e?.response?.status !== 422) return null;
  const detail = e.response.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail)) {
    const pesan = detail.map((x: any) => {
      const msg = String(x?.msg || '').replace(/^Value error, /, '');
      const field = Array.isArray(x?.loc) ? x.loc[x.loc.length - 1] : null;
      // Galat model (loc berakhir di nama model) sudah menyebut field-nya sendiri.
      return field && typeof field === 'string' && !['body', 'ingatan_adat'].includes(field) ? `${field}: ${msg}` : msg;
    }).filter(Boolean);
    if (pesan.length) return pesan.join('\n');
  }
  return 'Isian ditolak server.';
}
