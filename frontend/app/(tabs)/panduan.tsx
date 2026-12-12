import React, { useState } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { colors } from '../../src/theme';
import HeaderBack from '../../src/HeaderBack';

type Guide = {
  id: string;
  title: string;
  short: string;
  content: string[];
};

const GUIDES: Guide[] = [
  {
    id: 'haid',
    title: 'Haid (Menstruasi)',
    short: 'Darah alami wanita dewasa',
    content: [
      'Haid adalah darah yang keluar dari rahim wanita dalam kondisi sehat, bukan karena melahirkan atau sakit.',
      'Syarat sah haid:',
      '• Usia minimal: genap 9 tahun Hijriyah dikurangi 15 hari (kurang dari 16 hari). (Teks menunggu persetujuan ustadz/ustadzah.)',
      '• Minimal keluar: 24 jam (sehari semalam) — boleh tidak terus-menerus.',
      '• Maksimal masa haid: 15 hari 15 malam.',
      'Selama haid: HARAM shalat, puasa, thawaf, menyentuh & membaca Al-Qur\'an, masuk masjid, dan bersetubuh.',
      'Setelah darah berhenti: wajib mandi besar (mandi wajib) sebelum kembali ibadah.',
    ],
  },
  {
    id: 'suci',
    title: 'Masa Suci',
    short: 'Pemisah antara dua siklus',
    content: [
      'Masa suci minimal adalah 15 hari 15 malam antara dua siklus haid.',
      'Tidak ada batas maksimal masa suci.',
      'Selama masa suci, wajib menunaikan shalat & puasa seperti biasa.',
      'Jika darah keluar lagi sebelum 15 hari sejak haid sebelumnya berhenti, maka darah tersebut DIANGGAP MASIH SATU SIKLUS HAID (Qaul Sahab) atau istihadhoh tergantung kondisi.',
    ],
  },
  {
    id: 'qaul-sahab',
    title: 'Qaul Sahab (Hari Bersih di Tengah Haid)',
    short: 'Madzhab Syafi\'i — masa kering tetap haid',
    content: [
      'Qaul Sahab adalah pendapat dalam Madzhab Syafi\'i: jika dalam rentang 15 hari sejak darah pertama, ada darah keluar lalu berhenti lalu keluar lagi, maka SELURUH HARI tersebut (termasuk masa kering di tengahnya) DIHITUNG SEBAGAI HAID.',
      'Syarat penerapan:',
      '• Total jam darah keluar minimal 24 jam.',
      '• Seluruh rentang waktu tidak lebih dari 15 hari.',
      'Aplikasi ini sudah otomatis menghitung berdasarkan kaidah ini.',
    ],
  },
  {
    id: 'nifas',
    title: 'Nifas',
    short: 'Darah setelah melahirkan/keguguran',
    content: [
      'Nifas adalah darah yang keluar setelah rahim kosong (selesai melahirkan/keguguran).',
      'Batasan nifas:',
      '• Minimal: 1 tetes (lakhdhah).',
      '• Kebiasaan umum: ~40 hari.',
      '• Maksimal: 60 hari sejak darah pertama keluar sesudah melahirkan.',
      'Jika darah melewati 60 hari (menunggu persetujuan ustadz/ustadzah):',
      '• Bila darah bisa dibedakan kuat-lemahnya dan darah kuat tidak lebih dari 60 hari: darah kuat = nifas, darah lemah sesudahnya istihadhoh.',
      '• Bila tidak bisa dibedakan dan punya kebiasaan nifas: nifas dikembalikan ke lama nifas kelahiran sebelumnya.',
      '• Bila tidak bisa dibedakan dan belum punya kebiasaan nifas: nifasnya hanya sesaat sejak darah pertama keluar.',
      '• Darah di luar nifas itu istihadhoh, kecuali yang ditetapkan sebagai haid sesudah suci 15 hari.',
      'Selama nifas: hukum sama seperti haid (haram shalat, puasa, dll). Setelah berhenti: wajib mandi besar.',
    ],
  },
  {
    id: 'istihadhoh',
    title: 'Istihadhoh (Darah Penyakit)',
    short: 'Darah di luar haid & nifas',
    content: [
      'Istihadhoh adalah darah yang keluar bukan karena haid/nifas sah, melainkan karena penyakit/rusak.',
      'Wanita Istihadhoh TETAP WAJIB shalat & puasa, dengan cara:',
      '• Bersihkan area & ganti pembalut tiap mau shalat.',
      '• Berwudhu setiap masuk waktu shalat (wudhu hanya untuk 1 waktu shalat).',
      '• Segera shalat setelah wudhu, jangan ditunda.',
      'Kasus istihadhoh: darah < 24 jam, darah > 15 hari, darah < 15 hari sejak haid sebelumnya selesai, dll.',
    ],
  },
  {
    id: 'mumayyizah',
    title: '7 Keadaan Mustahadhah',
    short: 'Klasifikasi wanita istihadhoh',
    content: [
      'Jika darah melewati 15 hari, wanita digolongkan menjadi 7 keadaan:',
      '',
      '1. MUBTADA\'AH MUMAYYIZAH (haid pertama + bisa bedakan warna):',
      '   Haid = durasi darah yang lebih kuat, syarat min 24 jam & max 15 hari.',
      '   Kuat-lemahnya relatif dalam satu siklus: hitam > merah tua > merah > coklat > kuning > keruh/flek. Merah tua dihukumi kuat bila sesudahnya coklat, tetapi lemah bila sebelumnya hitam. (Teks menunggu persetujuan ustadz/ustadzah.)',
      '',
      '2. MUBTADA\'AH GHAIRU MUMAYYIZAH (haid pertama + warna sama):',
      '   Haid = 1 hari 1 malam (24 jam pertama). Sisanya istihadhoh.',
      '',
      '3. MU\'TADAH MUMAYYIZAH (ada riwayat + bisa bedakan warna):',
      '   Sama seperti #1, ikuti darah kuat.',
      '',
      '4. MU\'TADAH GHAIRU MUMAYYIZAH (ada riwayat + warna sama):',
      '   Haid = kebiasaan bulan sebelumnya. Sisanya istihadhoh.',
      '',
      '5. MUTAHAYYIRAH (ada riwayat + warna sama + lupa lama dan waktu kebiasaan):',
      '   Setiap hari adalah hari RAGU (mungkin haid, mungkin suci). Tetap shalat fardhu & puasa Ramadhan, tetapi seperti orang haid dalam jima\', menyentuh mushaf, membaca Al-Qur\'an di luar shalat, dan berdiam di masjid. Mandi sebelum setiap shalat fardhu.',
      '',
      '6. INGAT LAMANYA, LUPA WAKTUNYA (tahu panjang & awal daur):',
      '   Hari yang pasti masuk haid = haid; hari yang pasti di luar = suci (istihadhoh); selainnya hari RAGU. Di hari ragu yang haidnya mungkin baru berhenti: mandi sebelum setiap shalat fardhu; selain itu wudhu. Hari pertama yang yakin suci sesudahnya: mandi sekali.',
      '',
      '7. INGAT WAKTU MULAINYA, LUPA LAMANYA (tahu panjang & awal daur):',
      '   Sehari semalam sejak awal itu haid yakin; sesudahnya sampai hari ke-15 sejak awal itu hari RAGU (mandi sebelum setiap shalat fardhu); selebihnya suci, dengan mandi sekali di hari pertamanya.',
      '',
      'Isi kebiasaan yang Anda ingat di Profil ("Apakah Anda ingat kebiasaan haid Anda?"). Keadaan 5-7 menunggu persetujuan ustadz/ustadzah.',
      '',
      'Aplikasi ini secara otomatis menentukan kategori berdasarkan data Anda.',
    ],
  },
  {
    id: 'niat-mandi',
    title: 'Niat Mandi Wajib (Haid & Nifas)',
    short: 'Lafadz niat & tata cara mandi besar',
    content: [
      'Mandi wajib wajib dilakukan setelah haid atau nifas berhenti, sebelum kembali shalat & puasa.',
      '',
      '✦ NIAT MANDI WAJIB SETELAH HAID',
      'Arab: نَوَيْتُ الْغُسْلَ لِرَفْعِ حَدَثِ الْحَيْضِ فَرْضًا ِللهِ تَعَالَى',
      'Latin: Nawaitul ghusla liraf\'i hadatsil haidhi fardhal lillaahi ta\'aalaa.',
      'Arti: "Saya niat mandi wajib untuk menghilangkan hadats haid, fardhu karena Allah Ta\'ala."',
      '',
      '✦ NIAT MANDI WAJIB SETELAH NIFAS',
      'Arab: نَوَيْتُ الْغُسْلَ لِرَفْعِ حَدَثِ النِّفَاسِ فَرْضًا ِللهِ تَعَالَى',
      'Latin: Nawaitul ghusla liraf\'i hadatsin nifaasi fardhal lillaahi ta\'aalaa.',
      'Arti: "Saya niat mandi wajib untuk menghilangkan hadats nifas, fardhu karena Allah Ta\'ala."',
      '',
      '✦ TATA CARA MANDI WAJIB',
      '1. Membaca niat di dalam hati bersamaan basuhan pertama.',
      '2. Mencuci kedua tangan 3x.',
      '3. Membersihkan kemaluan & kotoran.',
      '4. Berwudhu sempurna seperti wudhu shalat.',
      '5. Menyiram kepala 3x sambil meratakan air ke pangkal rambut.',
      '6. Mengguyur seluruh tubuh, dimulai dari sisi kanan, lalu kiri.',
      '7. Memastikan air mencapai seluruh kulit & lipatan tubuh.',
      '',
      'Setelah mandi wajib, Anda kembali suci dan wajib menunaikan shalat & puasa.',
    ],
  },
  {
    id: 'flek',
    title: 'Flek (Kudrah & Shufrah)',
    short: 'Bercak coklat & kuning',
    content: [
      'Kudrah = flek coklat. Shufrah = flek kuning. Keduanya lebih lemah daripada hitam dan merah (kuat-lemah warna selalu dibandingkan dalam satu siklus). (Teks menunggu persetujuan ustadz/ustadzah.)',
      'Hukum flek:',
      '• Jika flek keluar dalam rentang 15 hari sejak darah kuat pertama: DIHITUNG HAID.',
      '• Jika flek keluar di masa suci & belum genap 24 jam: ISTIHADHOH (tetap shalat, cukup wudhu).',
      '• Flek jelang haid (sebelum darah kuat) yang belum capai 24 jam: ISTIHADHOH.',
      '• Flek setelah haid berhenti (di luar 15 hari): ISTIHADHOH.',
    ],
  },
];

export default function PanduanScreen() {
  const router = useRouter();
  const [expanded, setExpanded] = useState<string | null>(null);

  return (
    <SafeAreaView style={styles.safe} edges={['top']}>
      <HeaderBack title="Panduan Fikih" subtitle="Ringkasan kaidah Madzhab Syafi'i" />
      <ScrollView contentContainerStyle={styles.scroll}>

        {/* Simulasi Card */}
        <TouchableOpacity
          testID="simulasi-panduan-button"
          style={styles.simulasiCard}
          onPress={() => router.push('/simulasi')}
          activeOpacity={0.8}
        >
          <View style={styles.simulasiIconCircle}>
            <Ionicons name="calculator-outline" size={24} color={colors.primary} />
          </View>
          <View style={{ flex: 1, marginLeft: 12 }}>
            <Text style={styles.simulasiTitle}>Simulasi Kasus Fikih</Text>
            <Text style={styles.simulasiDesc}>
              Praktikkan dan uji kasus haid, suci, atau istihadhoh dengan kalender geser interaktif.
            </Text>
          </View>
          <Ionicons name="chevron-forward" size={20} color={colors.primary} />
        </TouchableOpacity>

        {GUIDES.map((g) => {
          const isOpen = expanded === g.id;
          return (
            <TouchableOpacity
              key={g.id}
              testID={`guide-${g.id}`}
              activeOpacity={0.7}
              style={[styles.card, isOpen && styles.cardOpen]}
              onPress={() => setExpanded(isOpen ? null : g.id)}
            >
              <View style={styles.cardHeader}>
                <View style={{ flex: 1 }}>
                  <Text style={styles.cardTitle}>{g.title}</Text>
                  <Text style={styles.cardShort}>{g.short}</Text>
                </View>
                <Ionicons
                  name={isOpen ? 'chevron-up' : 'chevron-down'}
                  size={20}
                  color={colors.primary}
                />
              </View>
              {isOpen && (
                <View style={styles.cardBody}>
                  {g.content.map((line, idx) => (
                    <Text key={idx} style={styles.cardLine}>{line}</Text>
                  ))}
                </View>
              )}
            </TouchableOpacity>
          );
        })}

        <View style={styles.disclaimerCard}>
          <Ionicons name="information-circle" size={20} color={colors.primary} />
          <Text style={styles.disclaimerText}>
            Panduan ini bersifat ringkasan. Untuk kasus rumit, mohon rujuk kitab fikih
            (Fath al-Qarib, al-Muhadzdzab, dll) atau konsultasikan dengan ustadzah/ahli ilmu.
          </Text>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: colors.background },
  scroll: { padding: 20, paddingBottom: 40 },
  title: { fontSize: 26, fontWeight: '600', color: colors.text },
  subtitle: { fontSize: 13, color: colors.textSecondary, marginTop: 4, marginBottom: 20 },

  card: {
    backgroundColor: colors.surface, borderRadius: 20, padding: 16,
    marginBottom: 10, borderWidth: 1, borderColor: colors.border,
  },
  cardOpen: { borderColor: colors.primaryLight },
  cardHeader: { flexDirection: 'row', alignItems: 'center' },
  cardTitle: { fontSize: 15, fontWeight: '600', color: colors.text },
  cardShort: { fontSize: 12, color: colors.textSecondary, marginTop: 2 },
  cardBody: { marginTop: 14, paddingTop: 14, borderTopWidth: 1, borderTopColor: colors.border },
  cardLine: { fontSize: 13, color: colors.text, lineHeight: 22, marginBottom: 6 },

  disclaimerCard: {
    flexDirection: 'row', gap: 10,
    backgroundColor: colors.primaryLight + '40', padding: 14, borderRadius: 16, marginTop: 20,
  },
  disclaimerText: { flex: 1, fontSize: 12, color: colors.text, lineHeight: 18 },

  simulasiCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderRadius: 20,
    padding: 16,
    marginBottom: 20,
    borderWidth: 1.5,
    borderColor: colors.primaryLight,
    shadowColor: colors.shadow,
    shadowOpacity: 0.8,
    shadowRadius: 12,
    shadowOffset: { width: 0, height: 4 },
    elevation: 3,
  },
  simulasiIconCircle: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: colors.primaryLight + '50',
    alignItems: 'center',
    justifyContent: 'center',
  },
  simulasiTitle: {
    fontSize: 14,
    fontWeight: '700',
    color: colors.text,
  },
  simulasiDesc: {
    fontSize: 12,
    color: colors.textSecondary,
    marginTop: 2,
    lineHeight: 16,
  },
});
