import React from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet } from 'react-native';
import { colors } from './theme';
import DateInput from './DateInput';
import { Ingatan, IngatanAdat, INGATAN_LABEL, MENUNGGU_USTADZAH, ingatanKurang } from './fiqhTypes';

const PILIHAN: Ingatan[] = ['ingat_semua', 'lupa_semua', 'ingat_qadr', 'ingat_waktu'];

const PENJELASAN: Record<Ingatan, string> = {
  ingat_semua: 'Kebiasaan (lama haid) diambil dari isian kebiasaan dan riwayat haid Anda.',
  lupa_semua:
    'Bila darah lewat 15 hari tanpa beda warna, setiap hari dihukumi ragu: tetap shalat & puasa, mandi sebelum setiap shalat fardhu. Riwayat haid yang tercatat (di Profil atau dari catatan darah) didahulukan: bila ada, Anda dihukumi menurut kebiasaan itu, bukan lupa.',
  ingat_qadr: 'Anda ingat berapa hari haid, tetapi lupa di hari ke berapa dalam daur haid itu mulai.',
  ingat_waktu: 'Anda ingat di hari ke berapa dalam daur haid mulai, tetapi lupa berapa hari lamanya.',
};

function angka(t: string): number | null {
  const n = parseInt(t, 10);
  return isNaN(n) ? null : n;
}

/** Pertanyaan "Apakah Anda ingat kebiasaan haid Anda?" dengan isian yang sesuai pilihannya. */
export default function IngatanAdatForm({
  value, onChange, testIDPrefix = 'ingatan',
}: {
  value: IngatanAdat;
  onChange: (v: IngatanAdat) => void;
  testIDPrefix?: string;
}) {
  const ubah = (sebagian: Partial<IngatanAdat>) => onChange({ ...value, ...sebagian });
  const perluDaur = value.ingatan === 'ingat_qadr' || value.ingatan === 'ingat_waktu';
  const kurang = ingatanKurang(value);
  // Dua isian yang berdiri sendiri; yang kosong disimpan null, bukan diisi tebakan.
  const awal = value.jendela ? value.jendela[0] : null;
  const akhir = value.jendela ? value.jendela[1] : null;
  const ubahJendela = (a: number | null, b: number | null) =>
    ubah({ jendela: a == null && b == null ? null : [a, b] });

  return (
    <View>
      <Text style={styles.question}>Apakah Anda ingat kebiasaan haid Anda?</Text>
      <View style={styles.chips}>
        {PILIHAN.map((p) => (
          <TouchableOpacity
            key={p}
            testID={`${testIDPrefix}-${p}`}
            style={[styles.chip, value.ingatan === p && styles.chipActive]}
            onPress={() => ubah({ ingatan: p })}
          >
            <Text style={[styles.chipText, value.ingatan === p && styles.chipTextActive]}>{INGATAN_LABEL[p]}</Text>
          </TouchableOpacity>
        ))}
      </View>
      <Text style={styles.hint}>{PENJELASAN[value.ingatan] + MENUNGGU_USTADZAH}</Text>

      {value.ingatan === 'ingat_qadr' && (
        <>
          <Text style={styles.label}>Lama haid (hari, 1-15)</Text>
          <TextInput
            testID={`${testIDPrefix}-qadr`}
            style={styles.input}
            keyboardType="number-pad"
            value={value.qadr_hari != null ? String(value.qadr_hari) : ''}
            onChangeText={(t) => ubah({ qadr_hari: angka(t) })}
          />
          <Text style={styles.label}>Haid berada di antara hari ke- ... sampai ke- ... dalam daur (opsional)</Text>
          <View style={styles.row}>
            <TextInput
              testID={`${testIDPrefix}-jendela-awal`}
              style={[styles.input, styles.half]}
              keyboardType="number-pad"
              placeholder="awal"
              value={awal != null ? String(awal) : ''}
              onChangeText={(t) => ubahJendela(angka(t), akhir)}
            />
            <TextInput
              testID={`${testIDPrefix}-jendela-akhir`}
              style={[styles.input, styles.half]}
              keyboardType="number-pad"
              placeholder="akhir"
              value={akhir != null ? String(akhir) : ''}
              onChangeText={(t) => ubahJendela(awal, angka(t))}
            />
          </View>
          <Text style={styles.hint}>Kosongkan keduanya bila tidak tahu: haid dianggap bisa di hari mana pun dalam daur.</Text>
        </>
      )}

      {value.ingatan === 'ingat_waktu' && (
        <>
          <Text style={styles.label}>Haid mulai di hari ke- berapa dalam daur</Text>
          <TextInput
            testID={`${testIDPrefix}-hari-mulai`}
            style={styles.input}
            keyboardType="number-pad"
            value={value.hari_mulai != null ? String(value.hari_mulai) : ''}
            onChangeText={(t) => ubah({ hari_mulai: angka(t) })}
          />
        </>
      )}

      {perluDaur && (
        <>
          <Text style={styles.label}>Panjang daur (haid + suci, hari, minimal 16)</Text>
          <TextInput
            testID={`${testIDPrefix}-daur-hari`}
            style={styles.input}
            keyboardType="number-pad"
            placeholder="mis. 30"
            value={value.daur_hari != null ? String(value.daur_hari) : ''}
            onChangeText={(t) => ubah({ daur_hari: angka(t) })}
          />
          <Text style={styles.label}>Tanggal hari ke-1 salah satu daur</Text>
          <DateInput
            testID={`${testIDPrefix}-daur-mulai`}
            value={value.daur_mulai || ''}
            onChange={(d) => ubah({ daur_mulai: d })}
            placeholder="Pilih tanggal"
            title="Hari ke-1 Daur"
          />
          {kurang.length > 0 && (
            <Text style={styles.warning} testID={`${testIDPrefix}-kurang`}>
              Belum diisi: {kurang.join(', ')}. Tanpa itu, ingatan sebagian tidak bisa dipakai dan hukumnya seperti lupa semua.{MENUNGGU_USTADZAH}
            </Text>
          )}
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  question: { fontSize: 14, fontWeight: '600', color: colors.text, marginTop: 14, marginBottom: 8 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  chip: {
    paddingVertical: 8, paddingHorizontal: 12, borderRadius: 16,
    borderWidth: 1, borderColor: colors.border, backgroundColor: colors.background,
  },
  chipActive: { backgroundColor: colors.primary, borderColor: colors.primary },
  chipText: { fontSize: 12, color: colors.text },
  chipTextActive: { color: '#fff', fontWeight: '600' },
  label: { fontSize: 13, fontWeight: '500', color: colors.textSecondary, marginTop: 14, marginBottom: 6 },
  hint: { fontSize: 11, color: colors.textSecondary, marginTop: 6, fontStyle: 'italic' },
  warning: { fontSize: 12, color: colors.danger, marginTop: 8 },
  input: {
    backgroundColor: colors.background, borderRadius: 14,
    paddingHorizontal: 14, paddingVertical: 12,
    fontSize: 14, color: colors.text,
    borderWidth: 1, borderColor: colors.border,
  },
  row: { flexDirection: 'row', gap: 10 },
  half: { flex: 1 },
});
