import axios from 'axios';
import * as SecureStore from 'expo-secure-store';
import { Platform } from 'react-native';

const BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

const TOKEN_KEY = 'muslimah_cycle_token';

async function saveTokenStorage(value: string | null) {
  if (Platform.OS === 'web') {
    if (value === null) localStorage.removeItem(TOKEN_KEY);
    else localStorage.setItem(TOKEN_KEY, value);
  } else {
    if (value === null) await SecureStore.deleteItemAsync(TOKEN_KEY);
    else await SecureStore.setItemAsync(TOKEN_KEY, value);
  }
}

async function getTokenStorage(): Promise<string | null> {
  if (Platform.OS === 'web') return localStorage.getItem(TOKEN_KEY);
  return await SecureStore.getItemAsync(TOKEN_KEY);
}

export const api = axios.create({
  baseURL: `${BASE_URL}/api`,
  timeout: 90000,
});

let currentToken: string | null = null;

export async function loadToken() {
  currentToken = await getTokenStorage();
  return currentToken;
}

export async function setToken(token: string | null) {
  currentToken = token;
  await saveTokenStorage(token);
}

api.interceptors.request.use((config) => {
  if (currentToken) {
    config.headers.Authorization = `Bearer ${currentToken}`;
  }
  return config;
});

/** Selisih zona waktu perangkat dari UTC dalam menit, agar backend memberi tanggal lokal. */
export function tzOffsetMenit(): number {
  return -new Date().getTimezoneOffset();
}
