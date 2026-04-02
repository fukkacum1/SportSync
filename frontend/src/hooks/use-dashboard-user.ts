"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import { apiRequest } from "@/lib/api";
import type { AuthUser, StaffMembership } from "@/lib/auth";
import { getAccessToken, removeAccessToken } from "@/lib/token";

export function formatRoleLabel(role?: string) {
  if (!role) {
    return "Не назначена";
  }

  if (role === "owner") {
    return "Владелец";
  }

  if (role === "admin") {
    return "Администратор";
  }

  if (role === "coach") {
    return "Тренер";
  }

  return role;
}

type UseDashboardUserResult = {
  accessToken: string | null;
  user: AuthUser | null;
  primaryMembership: StaffMembership | null;
  clubName: string;
  roleLabel: string;
  isLoading: boolean;
  handleLogout: () => void;
};

export function useDashboardUser(): UseDashboardUserResult {
  const router = useRouter();

  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const savedToken = getAccessToken();

    if (!savedToken) {
      router.push("/login");
      return;
    }

    setAccessToken(savedToken);

    async function loadUser() {
      try {
        const response = await apiRequest<AuthUser>("/auth/me", {
          method: "GET",
          token: savedToken,
        });

        if (response.staff_memberships.length === 0) {
          router.push("/onboarding");
          return;
        }

        setUser(response);
      } catch {
        removeAccessToken();
        router.push("/login");
      } finally {
        setIsLoading(false);
      }
    }

    void loadUser();
  }, [router]);

  const primaryMembership = useMemo(
    () => user?.staff_memberships[0] ?? null,
    [user],
  );

  const clubName = primaryMembership?.club_name ?? "Клуб не назначен";
  const roleLabel = formatRoleLabel(primaryMembership?.role);

  function handleLogout() {
    removeAccessToken();
    router.push("/login");
  }

  return {
    accessToken,
    user,
    primaryMembership,
    clubName,
    roleLabel,
    isLoading,
    handleLogout,
  };
}
