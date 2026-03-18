import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useRouter } from "expo-router";
import api, { tokenStorage } from "@/services/api-client";

interface User {
  id: string;
  email: string;
  name: string | null;
}

interface AuthState {
  user: User | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name?: string) => Promise<void>;
  logout: () => Promise<void>;
  loginWithGoogle: (code: string, redirectUri: string) => Promise<void>;
  loginWithApple: (idToken: string) => Promise<void>;
}

const AuthContext = createContext<AuthState | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const router = useRouter();

  const fetchUser = useCallback(async () => {
    try {
      const { data } = await api.get("/users/me");
      setUser(data);
    } catch {
      setUser(null);
    }
  }, []);

  useEffect(() => {
    tokenStorage.getAccess().then((token) => {
      if (token) fetchUser().finally(() => setIsLoading(false));
      else setIsLoading(false);
    });
  }, []);

  const handleTokenResponse = async (data: { access_token: string; refresh_token: string }) => {
    await tokenStorage.setTokens(data.access_token, data.refresh_token);
    await fetchUser();
    router.replace("/(tabs)");
  };

  const login = async (email: string, password: string) => {
    const { data } = await api.post("/auth/login", { email, password });
    await handleTokenResponse(data);
  };

  const register = async (email: string, password: string, name?: string) => {
    const { data } = await api.post("/auth/register", { email, password, name });
    await handleTokenResponse(data);
  };

  const logout = async () => {
    const refreshToken = await tokenStorage.getRefresh();
    if (refreshToken) {
      await api.post("/auth/logout", { refresh_token: refreshToken }).catch(() => {});
    }
    await tokenStorage.clear();
    setUser(null);
    router.replace("/(auth)/login");
  };

  const loginWithGoogle = async (code: string, redirectUri: string) => {
    const { data } = await api.post("/auth/google", { code, redirect_uri: redirectUri });
    await handleTokenResponse(data);
  };

  const loginWithApple = async (idToken: string) => {
    const { data } = await api.post("/auth/apple", { code: idToken });
    await handleTokenResponse(data);
  };

  return (
    <AuthContext.Provider value={{ user, isLoading, login, register, logout, loginWithGoogle, loginWithApple }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
