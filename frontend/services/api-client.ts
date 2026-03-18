import axios, { AxiosInstance, InternalAxiosRequestConfig } from "axios";
import * as SecureStore from "expo-secure-store";

const BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://localhost:8000";

const KEYS = {
  accessToken: "access_token",
  refreshToken: "refresh_token",
} as const;

export const tokenStorage = {
  async getAccess() { return SecureStore.getItemAsync(KEYS.accessToken); },
  async getRefresh() { return SecureStore.getItemAsync(KEYS.refreshToken); },
  async setTokens(access: string, refresh: string) {
    await SecureStore.setItemAsync(KEYS.accessToken, access);
    await SecureStore.setItemAsync(KEYS.refreshToken, refresh);
  },
  async clear() {
    await SecureStore.deleteItemAsync(KEYS.accessToken);
    await SecureStore.deleteItemAsync(KEYS.refreshToken);
  },
};

const api: AxiosInstance = axios.create({ baseURL: BASE_URL });

// Attach access token to every request
api.interceptors.request.use(async (config: InternalAxiosRequestConfig) => {
  const token = await tokenStorage.getAccess();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Auto-refresh on 401
let isRefreshing = false;
let refreshQueue: Array<(token: string) => void> = [];

api.interceptors.response.use(
  (r) => r,
  async (error) => {
    const original = error.config;
    if (error.response?.status !== 401 || original._retry) throw error;
    original._retry = true;

    if (isRefreshing) {
      return new Promise((resolve) => {
        refreshQueue.push((token) => {
          original.headers.Authorization = `Bearer ${token}`;
          resolve(api(original));
        });
      });
    }

    isRefreshing = true;
    try {
      const refreshToken = await tokenStorage.getRefresh();
      if (!refreshToken) throw new Error("No refresh token");

      const { data } = await axios.post(`${BASE_URL}/auth/refresh`, { refresh_token: refreshToken });
      await tokenStorage.setTokens(data.access_token, data.refresh_token);

      refreshQueue.forEach((cb) => cb(data.access_token));
      refreshQueue = [];
      original.headers.Authorization = `Bearer ${data.access_token}`;
      return api(original);
    } catch {
      await tokenStorage.clear();
      throw error;
    } finally {
      isRefreshing = false;
    }
  }
);

export default api;
