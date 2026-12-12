import {
  differenceInCalendarDays,
  parseISO,
  format,
  addDays,
  eachDayOfInterval,
  isBefore,
  isAfter,
  isSameDay,
} from 'date-fns';

export type BloodColor = 'black' | 'dark_red' | 'brown' | 'yellow' | 'spotting';

export interface SimulationRange {
  id: string;
  startDate: string; // YYYY-MM-DD
  endDate: string;   // YYYY-MM-DD
  color: BloodColor;
  eventType?: 'haid' | 'melahirkan' | 'keguguran';
}

// Backward compatibility alias
export interface SimulationLogInput {
  id: string;
  startDate: string;
  durationDays: number;
  color: BloodColor;
  eventType: 'haid' | 'melahirkan' | 'keguguran';
}

export interface FiqhPeriod {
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
  dayClassification: Record<string, 'HAID' | 'SUCI' | 'ISTIHADHOH' | 'NIFAS'>;
}

const STRONG_COLORS: BloodColor[] = ['black', 'dark_red'];
const WEAK_COLORS: BloodColor[] = ['brown', 'yellow', 'spotting'];

export function calculateLocalSimulationFromRanges(
  ranges: SimulationRange[],
  hasHistory: boolean = true,
  kebiasaanHaidHari: number = 7
): SimulationResult {
  if (!ranges || ranges.length === 0) {
    return {
      current_status: 'SUCI',
      ibadah: { shalat: 'wajib', puasa: 'wajib' },
      instruksi: 'Belum ada darah yang diinput pada kalender. Kasus berada dalam keadaan suci.',
      periods: [],
      fiqh_explanations: ['Tidak ada pendarahan yang tercatat.'],
      dayClassification: {},
    };
  }

  // Sort ranges by startDate
  const sorted = [...ranges].sort((a, b) => a.startDate.localeCompare(b.startDate));

  const intervals = sorted.map((r) => {
    const start = parseISO(r.startDate);
    const end = parseISO(r.endDate);
    const durationDays = differenceInCalendarDays(end, start) + 1;
    return {
      id: r.id,
      start,
      end,
      color: r.color,
      eventType: r.eventType || 'haid',
      durationDays: Math.max(1, durationDays),
    };
  });

  const periods: FiqhPeriod[] = [];
  const fiqh_explanations: string[] = [];

  // Group intervals by cycle (gap >= 15 days = new cycle)
  const groups: (typeof intervals)[] = [];
  let curGroup: typeof intervals = [];

  for (const item of intervals) {
    if (curGroup.length === 0) {
      curGroup.push(item);
      continue;
    }
    const lastItem = curGroup[curGroup.length - 1];
    const gapDays = differenceInCalendarDays(item.start, lastItem.end) - 1;

    if (gapDays >= 15) {
      groups.push(curGroup);
      curGroup = [item];
    } else {
      curGroup.push(item);
    }
  }
  if (curGroup.length > 0) {
    groups.push(curGroup);
  }

  for (const group of groups) {
    const first = group[0];
    const firstStart = first.start;
    const lastEnd = group.reduce((max, cur) => (isAfter(cur.end, max) ? cur.end : max), first.end);

    const spanDays = differenceInCalendarDays(lastEnd, firstStart) + 1;
    const totalBleedingDays = group.reduce((sum, cur) => sum + cur.durationDays, 0);

    const strongItems = group.filter((g) => STRONG_COLORS.includes(g.color));
    const weakItems = group.filter((g) => WEAK_COLORS.includes(g.color));
    const hasTamyiz = strongItems.length > 0 && weakItems.length > 0;

    // Check if under 24 hours (0 days)
    if (totalBleedingDays < 1) {
      periods.push({
        start: format(firstStart, 'yyyy-MM-dd'),
        end: format(lastEnd, 'yyyy-MM-dd'),
        classification: 'ISTIHADHOH',
        type: 'kurang_24jam',
      });
      fiqh_explanations.push(
        'Dihukumi ISTIHADHOH (darah penyakit) karena total akumulasi keluarnya darah kurang dari 24 jam (batas minimal sahnya haid menurut Madzhab Syafi\'i).'
      );
      continue;
    }

    // Check if within 15 days window
    if (spanDays <= 15) {
      if (group.length > 1) {
        // Discontinuous bleeding (Qaul Sahab)
        periods.push({
          start: format(firstStart, 'yyyy-MM-dd'),
          end: format(lastEnd, 'yyyy-MM-dd'),
          classification: 'HAID',
          type: 'qaul_sahab',
        });
        fiqh_explanations.push(
          'Dihukumi HAID secara menyeluruh berdasarkan Qaul Sahab (pendapat mu\'tamad Madzhab Syafi\'i), karena darah dan hari-hari bersih di antaranya berada dalam rentang maksimal 15 hari dan total darah mencapai minimal 24 jam.'
        );
      } else {
        periods.push({
          start: format(firstStart, 'yyyy-MM-dd'),
          end: format(lastEnd, 'yyyy-MM-dd'),
          classification: 'HAID',
          type: 'haid_normal',
        });
        fiqh_explanations.push(
          `Dihukumi HAID selama ${spanDays} hari karena total darah mencapai minimal 24 jam dan tidak melebihi batas maksimal 15 hari.`
        );
      }
    } else {
      // Exceeds 15 days -> Mustahadhah
      if (hasTamyiz) {
        const strongStart = strongItems.reduce(
          (min, cur) => (isBefore(cur.start, min) ? cur.start : min),
          strongItems[0].start
        );
        const strongEnd = strongItems.reduce(
          (max, cur) => (isAfter(cur.end, max) ? cur.end : max),
          strongItems[0].end
        );
        const strongDays = differenceInCalendarDays(strongEnd, strongStart) + 1;

        if (strongDays >= 1 && strongDays <= 15) {
          periods.push({
            start: format(strongStart, 'yyyy-MM-dd'),
            end: format(strongEnd, 'yyyy-MM-dd'),
            classification: 'HAID',
            type: 'mumayyizah_haid',
          });

          if (isBefore(firstStart, strongStart)) {
            periods.push({
              start: format(firstStart, 'yyyy-MM-dd'),
              end: format(addDays(strongStart, -1), 'yyyy-MM-dd'),
              classification: 'ISTIHADHOH',
              type: 'darah_lemah',
            });
          }
          if (isAfter(lastEnd, strongEnd)) {
            periods.push({
              start: format(addDays(strongEnd, 1), 'yyyy-MM-dd'),
              end: format(lastEnd, 'yyyy-MM-dd'),
              classification: 'ISTIHADHOH',
              type: 'darah_lemah',
            });
          }

          fiqh_explanations.push(
            `Kategori Mustahadhah Mumayyizah: Pendarahan melebihi 15 hari (${spanDays} hari). Darah kuat (${strongDays} hari) ditetapkan sebagai HAID, sedangkan darah lemah sisanya dihukumi ISTIHADHOH.`
          );
        } else {
          const haidDays = hasHistory ? kebiasaanHaidHari : 1;
          const haidEnd = addDays(firstStart, haidDays - 1);

          periods.push({
            start: format(firstStart, 'yyyy-MM-dd'),
            end: format(haidEnd, 'yyyy-MM-dd'),
            classification: 'HAID',
            type: hasHistory ? 'mutadah' : 'mubtadaah',
          });
          if (isAfter(lastEnd, haidEnd)) {
            periods.push({
              start: format(addDays(haidEnd, 1), 'yyyy-MM-dd'),
              end: format(lastEnd, 'yyyy-MM-dd'),
              classification: 'ISTIHADHOH',
              type: 'lewat_15hari',
            });
          }
          fiqh_explanations.push(
            `Kategori ${hasHistory ? "Mu'tadah Ghairu Mumayyizah" : "Mubtada'ah Ghairu Mumayyizah"}: Karena pendarahan > 15 hari dan syarat tamyiz tidak terpenuhi, maka haid ditetapkan ${haidDays} hari (kebiasaan) dan sisanya adalah ISTIHADHOH.`
          );
        }
      } else {
        const haidDays = hasHistory ? kebiasaanHaidHari : 1;
        const haidEnd = addDays(firstStart, haidDays - 1);

        periods.push({
          start: format(firstStart, 'yyyy-MM-dd'),
          end: format(haidEnd, 'yyyy-MM-dd'),
          classification: 'HAID',
          type: hasHistory ? 'mutadah' : 'mubtadaah',
        });
        if (isAfter(lastEnd, haidEnd)) {
          periods.push({
            start: format(addDays(haidEnd, 1), 'yyyy-MM-dd'),
            end: format(lastEnd, 'yyyy-MM-dd'),
            classification: 'ISTIHADHOH',
            type: 'lewat_15hari',
          });
        }
        fiqh_explanations.push(
          `Kategori ${hasHistory ? "Mu'tadah Ghairu Mumayyizah" : "Mubtada'ah Ghairu Mumayyizah"}: Pendarahan melebihi 15 hari (${spanDays} hari) dengan darah satu warna. Haid dikembalikan ke ${haidDays} hari (${hasHistory ? 'kebiasaan bulan lalu' : '1 hari 1 malam'}), sisanya dihukumi ISTIHADHOH.`
        );
      }
    }
  }

  // Build dayClassification map (yyyy-MM-dd)
  const dayClassification: Record<string, 'HAID' | 'SUCI' | 'ISTIHADHOH' | 'NIFAS'> = {};
  for (const p of periods) {
    const start = parseISO(p.start);
    const end = parseISO(p.end);
    const days = eachDayOfInterval({ start, end });
    for (const d of days) {
      const key = format(d, 'yyyy-MM-dd');
      dayClassification[key] = p.classification;
    }
  }

  const hasHaid = periods.some((p) => p.classification === 'HAID');
  const hasIstihadhoh = periods.some((p) => p.classification === 'ISTIHADHOH');
  let current_status: 'HAID' | 'SUCI' | 'ISTIHADHOH' | 'NIFAS' = 'SUCI';

  if (hasHaid && !hasIstihadhoh) {
    current_status = 'HAID';
  } else if (hasIstihadhoh) {
    current_status = 'ISTIHADHOH';
  }

  const ibadah = {
    shalat: current_status === 'HAID' ? ('haram' as const) : ('wajib' as const),
    puasa: current_status === 'HAID' ? ('haram' as const) : ('wajib' as const),
  };

  const instruksi =
    current_status === 'HAID'
      ? 'Status kasus adalah HAID. Haram mendirikan shalat dan puasa. Setelah darah berhenti, wajib mandi bersuci (janabat).'
      : current_status === 'ISTIHADHOH'
      ? 'Status kasus terdapat ISTIHADHOH (darah penyakit). Tetap wajib mendirikan shalat dan puasa. Bersihkan area kewanitaan, gunakan pembalut, dan berwudhu setiap kali masuk waktu shalat.'
      : 'Status kasus SUCI. Wajib menunaikan ibadah shalat dan puasa seperti biasa.';

  return {
    current_status,
    ibadah,
    instruksi,
    periods,
    fiqh_explanations,
    dayClassification,
  };
}

// Retain legacy function mapping for compatibility
export function calculateLocalSimulation(
  logs: SimulationLogInput[],
  hasHistory: boolean = true,
  kebiasaanHaidHari: number = 7
): SimulationResult {
  const ranges: SimulationRange[] = (logs || []).map((l) => ({
    id: l.id,
    startDate: l.startDate,
    endDate: format(addDays(parseISO(l.startDate), Math.max(1, l.durationDays) - 1), 'yyyy-MM-dd'),
    color: l.color,
    eventType: l.eventType,
  }));
  return calculateLocalSimulationFromRanges(ranges, hasHistory, kebiasaanHaidHari);
}
