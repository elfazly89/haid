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
  classification: 'HAID' | 'SUCI' | 'ISTIHADHOH' | 'NIFAS';
  type: string;
  color?: BloodColor;
}

export interface SimulationResult {
  current_status: 'HAID' | 'SUCI' | 'ISTIHADHOH' | 'NIFAS';
  ibadah: {
    shalat: 'wajib' | 'haram';
    puasa: 'wajib' | 'haram';
  };
  instruksi: string;
  periods: FiqhPeriod[];
  fiqh_explanations: string[];
  dayClassification: Record<string, DayStatus>;
}

export type DayStatus = 'HAID' | 'NIFAS' | 'RAGU' | 'ISTIHADHOH' | 'SUCI';

/** Satu status per tanggal dari backend (`days`). */
export interface FiqhDay {
  date: string; // YYYY-MM-DD di zona waktu pengguna
  status: DayStatus;
  bersuci: 'tidak_shalat' | 'wudhu' | 'mandi';
  rule_id: string;
}

export function petaHarian(days: FiqhDay[] | undefined): Record<string, DayStatus> {
  const m: Record<string, DayStatus> = {};
  for (const d of days || []) m[d.date] = d.status;
  return m;
}
