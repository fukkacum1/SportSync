"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { apiRequest } from "@/lib/api";
import type { AuthUser } from "@/lib/auth";
import type {
  StaffInvitationAcceptResponse,
  StaffInvitationPublic,
} from "@/lib/staff";
import { getAccessToken } from "@/lib/token";

function formatRole(role?: string) {
  if (!role) {
    return "Неизвестная роль";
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

function formatStatus(status?: string) {
  if (!status) {
    return "Неизвестно";
  }

  if (status === "pending") {
    return "Ожидает принятия";
  }

  if (status === "accepted") {
    return "Уже принято";
  }

  if (status === "revoked") {
    return "Отозвано";
  }

  if (status === "expired") {
    return "Истекло";
  }

  return status;
}

function formatDate(dateString?: string) {
  if (!dateString) {
    return "—";
  }

  return new Date(dateString).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function InvitationPage() {
  const params = useParams<{ token: string }>();
  const router = useRouter();

  const tokenFromRoute = useMemo(() => {
    const raw = params?.token;
    return Array.isArray(raw) ? raw[0] : raw;
  }, [params]);

  const [invitation, setInvitation] = useState<StaffInvitationPublic | null>(null);
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isAccepting, setIsAccepting] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!tokenFromRoute) {
      setError("Токен приглашения не найден");
      setIsLoading(false);
      return;
    }

    async function loadData() {
      try {
        const invitationResponse = await apiRequest<StaffInvitationPublic>(
          `/staff-invitations/by-token/${tokenFromRoute}`,
          {
            method: "GET",
          },
        );

        setInvitation(invitationResponse);

        const accessToken = getAccessToken();
        if (accessToken) {
          try {
            const me = await apiRequest<AuthUser>("/auth/me", {
              method: "GET",
              token: accessToken,
            });
            setCurrentUser(me);
          } catch {
            setCurrentUser(null);
          }
        }
      } catch (loadError) {
        if (loadError instanceof Error) {
          setError(loadError.message);
        } else {
          setError("Не удалось загрузить приглашение");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadData();
  }, [tokenFromRoute]);

  async function handleAcceptInvitation() {
    if (!tokenFromRoute) {
      setError("Токен приглашения не найден");
      return;
    }

    const accessToken = getAccessToken();
    if (!accessToken) {
      router.push(`/login?next=${encodeURIComponent(`/invite/${tokenFromRoute}`)}`);
      return;
    }

    setError("");
    setIsAccepting(true);

    try {
      await apiRequest<StaffInvitationAcceptResponse>(
        `/staff-invitations/by-token/${tokenFromRoute}/accept`,
        {
          method: "POST",
          token: accessToken,
        },
      );

      router.push("/dashboard");
    } catch (acceptError) {
      if (acceptError instanceof Error) {
        setError(acceptError.message);
      } else {
        setError("Не удалось принять приглашение");
      }
    } finally {
      setIsAccepting(false);
    }
  }

  if (isLoading) {
    return (
      <main className="min-h-screen bg-[#f4f8ff] px-6 py-8 md:px-8">
        <div className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-5xl items-center justify-center">
          <div className="rounded-[30px] border border-[var(--light-line)] bg-white/88 px-8 py-6 text-[var(--text-dark)] shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            Проверяем приглашение...
          </div>
        </div>
      </main>
    );
  }

  if (!invitation) {
    return (
      <main className="min-h-screen bg-[#f4f8ff] px-6 py-8 md:px-8">
        <div className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-5xl items-center justify-center">
          <div className="rounded-[30px] border border-red-100 bg-red-50 px-8 py-6 text-red-600">
            {error || "Приглашение не найдено"}
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#f4f8ff] px-6 py-6 text-[var(--text-dark)] md:px-8">
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute left-[-10%] top-[-8%] h-72 w-72 rounded-full bg-[rgba(47,107,255,0.14)] blur-[110px]" />
        <div className="absolute right-[-8%] top-[10%] h-80 w-80 rounded-full bg-[rgba(115,154,255,0.16)] blur-[130px]" />
      </div>

      <div className="relative mx-auto max-w-6xl">
        <header className="flex items-center justify-between rounded-[28px] border border-[var(--light-line)] bg-white/82 px-5 py-4 shadow-[0_18px_40px_rgba(10,24,56,0.08)] backdrop-blur md:px-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#edf3ff] text-sm font-semibold text-[var(--accent)]">
              S
            </div>
            <div>
              <div className="text-sm font-semibold tracking-[0.18em]">SPORTSYNC</div>
              <div className="text-xs text-[var(--muted-dark)]">Приглашение в клуб</div>
            </div>
          </Link>

          <div className="rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--accent)]">
            Invite
          </div>
        </header>

        <section className="mt-6 grid gap-6 lg:grid-cols-[0.92fr_1.08fr]">
          <section className="grid-surface-dark overflow-hidden rounded-[36px] bg-gradient-to-br from-[#0c1631] via-[#1744a6] to-[#7ba7ff] p-8 text-white shadow-[0_30px_80px_rgba(23,68,166,0.24)] md:p-10">
            <div className="inline-flex rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-medium uppercase tracking-[0.18em] text-white/80">
              Приглашение сотрудника
            </div>

            <h1 className="mt-5 text-4xl font-semibold leading-[1.02] md:text-5xl">
              Тебя пригласили в команду клуба.
            </h1>

            <p className="mt-5 max-w-xl text-sm leading-7 text-white/80 md:text-base">
              Этот экран связывает приглашение из backend с реальным пользовательским
              сценарием на фронте: просмотр, авторизация и принятие приглашения.
            </p>

            <div className="mt-7 space-y-3">
              <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
                <div className="text-xs text-white/70">Клуб</div>
                <div className="mt-2 text-lg font-semibold">
                  {invitation.club_name ?? "Без названия"}
                </div>
              </div>

              <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
                <div className="text-xs text-white/70">Роль</div>
                <div className="mt-2 text-lg font-semibold">
                  {formatRole(invitation.role)}
                </div>
              </div>

              <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
                <div className="text-xs text-white/70">Статус</div>
                <div className="mt-2 text-lg font-semibold">
                  {formatStatus(invitation.status)}
                </div>
              </div>
            </div>
          </section>

          <section className="grid-surface-light rounded-[36px] border border-[var(--light-line)] bg-white/88 p-6 shadow-[0_24px_60px_rgba(10,24,56,0.08)] backdrop-blur md:p-8 lg:p-10">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-medium uppercase tracking-[0.18em] text-[var(--muted-dark)]">
                  Детали приглашения
                </div>
                <h2 className="mt-2 text-3xl font-semibold md:text-4xl">
                  Принять участие в команде
                </h2>
              </div>

              <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                {formatRole(invitation.role)}
              </div>
            </div>

            <div className="mt-6 space-y-4">
              <div className="rounded-[24px] bg-[#f7faff] px-4 py-4">
                <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                  Email приглашения
                </div>
                <div className="mt-2 text-sm font-semibold">{invitation.email}</div>
              </div>

              <div className="rounded-[24px] bg-[#f7faff] px-4 py-4">
                <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                  Действует до
                </div>
                <div className="mt-2 text-sm font-semibold">
                  {formatDate(invitation.expires_at)}
                </div>
              </div>

              <div className="rounded-[24px] bg-[#f7faff] px-4 py-4">
                <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                  Состояние
                </div>
                <div className="mt-2 text-sm font-semibold">
                  {invitation.can_be_accepted
                    ? "Можно принять"
                    : "Сейчас принять нельзя"}
                </div>
              </div>
            </div>

            {currentUser ? (
              <div className="mt-6 rounded-[24px] border border-[var(--light-line)] bg-white px-4 py-4">
                <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                  Ты авторизован как
                </div>
                <div className="mt-2 text-sm font-semibold">{currentUser.full_name}</div>
                <div className="mt-1 text-sm text-[var(--muted-dark)]">
                  {currentUser.email}
                </div>
              </div>
            ) : (
              <div className="mt-6 rounded-[24px] border border-[var(--light-line)] bg-white px-4 py-4">
                <div className="text-sm font-semibold">Нужна авторизация</div>
                <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Чтобы принять приглашение, нужно войти в существующий аккаунт
                  или зарегистрироваться на тот email, который указан в приглашении.
                </p>

                <div className="mt-4 flex flex-col gap-3 sm:flex-row">
                  <Link
                    href={`/login?next=${encodeURIComponent(`/invite/${tokenFromRoute}`)}`}
                    className="inline-flex items-center justify-center rounded-full bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)]"
                  >
                    Войти
                  </Link>

                  <Link
                    href={`/register?next=${encodeURIComponent(`/invite/${tokenFromRoute}`)}`}
                    className="inline-flex items-center justify-center rounded-full border border-[var(--light-line)] bg-white px-5 py-3 text-sm font-semibold text-[var(--text-dark)] transition hover:bg-[#f5f8ff]"
                  >
                    Зарегистрироваться
                  </Link>
                </div>
              </div>
            )}

            {error ? (
              <div className="mt-6 rounded-[20px] border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-600">
                {error}
              </div>
            ) : null}

            <button
              onClick={() => void handleAcceptInvitation()}
              disabled={!invitation.can_be_accepted || isAccepting}
              className="mt-6 w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
            >
              {isAccepting ? "Принимаем приглашение..." : "Принять приглашение"}
            </button>
          </section>
        </section>
      </div>
    </main>
  );
}
