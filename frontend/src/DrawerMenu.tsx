import React, { useEffect, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Modal,
  Animated,
  Dimensions,
  TouchableWithoutFeedback,
  ScrollView,
  Alert,
} from 'react-native';
import { useRouter, usePathname } from 'expo-router';
import { Ionicons } from '@expo/vector-icons';
import { useAuth } from './auth';
import { colors } from './theme';

type DrawerMenuProps = {
  visible: boolean;
  onClose: () => void;
};

const DRAWER_WIDTH = Math.min(320, Dimensions.get('window').width * 0.82);

export default function DrawerMenu({ visible, onClose }: DrawerMenuProps) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, signOut } = useAuth();
  const slideAnim = useRef(new Animated.Value(-DRAWER_WIDTH)).current;
  const fadeAnim = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    if (visible) {
      Animated.parallel([
        Animated.timing(slideAnim, {
          toValue: 0,
          duration: 260,
          useNativeDriver: true,
        }),
        Animated.timing(fadeAnim, {
          toValue: 1,
          duration: 260,
          useNativeDriver: true,
        }),
      ]).start();
    } else {
      Animated.parallel([
        Animated.timing(slideAnim, {
          toValue: -DRAWER_WIDTH,
          duration: 220,
          useNativeDriver: true,
        }),
        Animated.timing(fadeAnim, {
          toValue: 0,
          duration: 220,
          useNativeDriver: true,
        }),
      ]).start();
    }
  }, [visible, slideAnim, fadeAnim]);

  const handleNavigate = (path: string) => {
    onClose();
    setTimeout(() => {
      router.push(path as any);
    }, 150);
  };

  const handleLogout = () => {
    onClose();
    setTimeout(() => {
      Alert.alert('Keluar Akun', 'Apakah Anda yakin ingin keluar dari akun?', [
        { text: 'Batal', style: 'cancel' },
        {
          text: 'Keluar',
          style: 'destructive',
          onPress: async () => {
            await signOut();
            router.replace('/login');
          },
        },
      ]);
    }, 200);
  };

  const menuItems = [
    {
      id: 'beranda',
      title: 'Beranda',
      subtitle: 'Status darah & ibadah hari ini',
      icon: 'home-outline' as const,
      activeIcon: 'home' as const,
      path: '/(tabs)',
      isActive: pathname === '/' || pathname === '/(tabs)' || pathname === '/(tabs)/index',
    },
    {
      id: 'cek-usia',
      title: 'Cek Usia Hijriyah',
      subtitle: 'Hitung batas minimal haid 9 th - 16 hr',
      icon: 'moon-outline' as const,
      activeIcon: 'moon' as const,
      path: '/cek-usia',
      badge: 'BARU',
      isActive: pathname === '/cek-usia',
    },
    {
      id: 'simulasi',
      title: 'Simulasi Kasus Fikih',
      subtitle: 'Uji kasus haid & istihadhoh',
      icon: 'calculator-outline' as const,
      activeIcon: 'calculator' as const,
      path: '/simulasi',
      isActive: pathname === '/simulasi',
    },
    {
      id: 'catat',
      title: 'Catat Darah',
      subtitle: 'Mulai atau hentikan darah keluar',
      icon: 'water-outline' as const,
      activeIcon: 'water' as const,
      path: '/(tabs)/catat',
      isActive: pathname === '/(tabs)/catat',
    },
    {
      id: 'kalender',
      title: 'Kalender Siklus',
      subtitle: 'Visualisasi siklus bulanan',
      icon: 'calendar-outline' as const,
      activeIcon: 'calendar' as const,
      path: '/(tabs)/kalender',
      isActive: pathname === '/(tabs)/kalender',
    },
    {
      id: 'statistik',
      title: 'Statistik Siklus',
      subtitle: 'Riwayat dan rata-rata haid',
      icon: 'stats-chart-outline' as const,
      activeIcon: 'stats-chart' as const,
      path: '/statistik',
      isActive: pathname === '/statistik',
    },
    {
      id: 'panduan',
      title: 'Panduan Fikih',
      subtitle: 'Haid, suci, nifas & istihadhoh',
      icon: 'book-outline' as const,
      activeIcon: 'book' as const,
      path: '/(tabs)/panduan',
      isActive: pathname === '/(tabs)/panduan',
    },
    {
      id: 'profil',
      title: 'Profil Akun',
      subtitle: 'Atur data & kebiasaan haid',
      icon: 'person-outline' as const,
      activeIcon: 'person' as const,
      path: '/(tabs)/profil',
      isActive: pathname === '/(tabs)/profil',
    },
  ];

  return (
    <Modal
      transparent
      visible={visible}
      animationType="none"
      onRequestClose={onClose}
    >
      <View style={styles.modalRoot}>
        {/* Backdrop */}
        <TouchableWithoutFeedback onPress={onClose}>
          <Animated.View style={[styles.backdrop, { opacity: fadeAnim }]} />
        </TouchableWithoutFeedback>

        {/* Drawer Content */}
        <Animated.View
          style={[
            styles.drawerContainer,
            { width: DRAWER_WIDTH, transform: [{ translateX: slideAnim }] },
          ]}
        >
          {/* Header Profile Section */}
          <View style={styles.header}>
            <View style={styles.headerTop}>
              <View style={styles.avatar}>
                <Ionicons name="person" size={26} color={colors.primary} />
              </View>
              <TouchableOpacity
                onPress={onClose}
                style={styles.closeButton}
                testID="drawer-close-button"
                accessibilityLabel="Tutup Menu"
              >
                <Ionicons name="close" size={22} color={colors.textSecondary} />
              </TouchableOpacity>
            </View>

            <Text style={styles.userName} numberOfLines={1}>
              {user?.full_name || 'Muslimah'}
            </Text>
            <Text style={styles.userEmail} numberOfLines={1}>
              {user?.email || ''}
            </Text>
            <View style={styles.madzhabPill}>
              <Text style={styles.madzhabText}>Fikih Madzhab Syafi'i</Text>
            </View>
          </View>

          {/* Menu Items List */}
          <ScrollView
            style={styles.menuScroll}
            contentContainerStyle={styles.menuContent}
            showsVerticalScrollIndicator={false}
          >
            <Text style={styles.menuSectionHeader}>NAVIGASI UTAMA</Text>
            {menuItems.map((item) => {
              const active = item.isActive;
              return (
                <TouchableOpacity
                  key={item.id}
                  testID={`drawer-item-${item.id}`}
                  style={[styles.menuItem, active && styles.menuItemActive]}
                  onPress={() => handleNavigate(item.path)}
                  activeOpacity={0.7}
                >
                  <View style={[styles.menuIconCircle, active && styles.menuIconCircleActive]}>
                    <Ionicons
                      name={active ? item.activeIcon : item.icon}
                      size={20}
                      color={active ? '#fff' : colors.primary}
                    />
                  </View>
                  <View style={styles.menuTextContainer}>
                    <View style={styles.menuTitleRow}>
                      <Text style={[styles.menuTitle, active && styles.menuTitleActive]}>
                        {item.title}
                      </Text>
                      {item.badge ? (
                        <View style={styles.badge}>
                          <Text style={styles.badgeText}>{item.badge}</Text>
                        </View>
                      ) : null}
                    </View>
                    <Text style={styles.menuSubtitle} numberOfLines={1}>
                      {item.subtitle}
                    </Text>
                  </View>
                  <Ionicons
                    name="chevron-forward"
                    size={16}
                    color={active ? colors.primary : colors.textSecondary}
                  />
                </TouchableOpacity>
              );
            })}
          </ScrollView>

          {/* Drawer Footer */}
          <View style={styles.footer}>
            <TouchableOpacity
              testID="drawer-logout-button"
              style={styles.logoutButton}
              onPress={handleLogout}
              activeOpacity={0.7}
            >
              <Ionicons name="log-out-outline" size={20} color={colors.danger} />
              <Text style={styles.logoutText}>Keluar Akun</Text>
            </TouchableOpacity>

            <Text style={styles.versionText}>Muslimah Cycle • Fikih Madzhab Syafi'i</Text>
          </View>
        </Animated.View>
      </View>
    </Modal>
  );
}

const styles = StyleSheet.create({
  modalRoot: {
    flex: 1,
    flexDirection: 'row',
  },
  backdrop: {
    ...StyleSheet.absoluteFillObject,
    backgroundColor: 'rgba(0, 0, 0, 0.45)',
  },
  drawerContainer: {
    height: '100%',
    backgroundColor: colors.surface,
    borderTopRightRadius: 20,
    borderBottomRightRadius: 20,
    shadowColor: '#000',
    shadowOpacity: 0.25,
    shadowRadius: 15,
    shadowOffset: { width: 4, height: 0 },
    elevation: 16,
    display: 'flex',
    flexDirection: 'column',
    overflow: 'hidden',
  },
  header: {
    paddingTop: 48,
    paddingHorizontal: 20,
    paddingBottom: 18,
    backgroundColor: colors.background,
    borderBottomWidth: 1,
    borderBottomColor: colors.border,
  },
  headerTop: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  avatar: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: '#EBE5F0',
    alignItems: 'center',
    justifyContent: 'center',
    borderWidth: 1.5,
    borderColor: colors.primary,
  },
  closeButton: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.surface,
    alignItems: 'center',
    justifyContent: 'center',
  },
  userName: {
    fontSize: 18,
    fontWeight: '700',
    color: colors.text,
  },
  userEmail: {
    fontSize: 12,
    color: colors.textSecondary,
    marginTop: 2,
  },
  madzhabPill: {
    alignSelf: 'flex-start',
    backgroundColor: '#F3EDF7',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
    marginTop: 10,
  },
  madzhabText: {
    fontSize: 11,
    color: colors.primaryDark,
    fontWeight: '600',
  },
  menuScroll: {
    flex: 1,
  },
  menuContent: {
    paddingVertical: 12,
    paddingHorizontal: 12,
  },
  menuSectionHeader: {
    fontSize: 11,
    fontWeight: '700',
    color: colors.textSecondary,
    letterSpacing: 1,
    paddingHorizontal: 10,
    marginBottom: 8,
    marginTop: 4,
  },
  menuItem: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    paddingHorizontal: 10,
    borderRadius: 12,
    marginBottom: 4,
  },
  menuItemActive: {
    backgroundColor: '#F3EDF7',
  },
  menuIconCircle: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: colors.background,
    alignItems: 'center',
    justifyContent: 'center',
  },
  menuIconCircleActive: {
    backgroundColor: colors.primary,
  },
  menuTextContainer: {
    flex: 1,
    marginLeft: 12,
  },
  menuTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  menuTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: colors.text,
  },
  menuTitleActive: {
    color: colors.primaryDark,
    fontWeight: '700',
  },
  badge: {
    backgroundColor: colors.primary,
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 8,
    marginLeft: 6,
  },
  badgeText: {
    fontSize: 9,
    fontWeight: '700',
    color: '#fff',
  },
  menuSubtitle: {
    fontSize: 11,
    color: colors.textSecondary,
    marginTop: 1,
  },
  footer: {
    padding: 16,
    borderTopWidth: 1,
    borderTopColor: colors.border,
    backgroundColor: colors.surface,
  },
  logoutButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
    borderRadius: 10,
    backgroundColor: '#FDECEA',
    marginBottom: 10,
  },
  logoutText: {
    fontSize: 14,
    fontWeight: '600',
    color: colors.danger,
    marginLeft: 8,
  },
  versionText: {
    fontSize: 10,
    color: colors.textSecondary,
    textAlign: 'center',
  },
});

