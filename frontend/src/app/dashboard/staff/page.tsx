"use client";

import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { ProductShell } from "@/components/product-shell";
import { apiRequest } from "@/lib/api";
import type { AuthUser } from "@/lib/auth";
import type {
  StaffInvitation,
  StaffInvitationCreatePayload,
  StaffMembershipItem,
  StaffRoleValue,
} from "@/lib/staff";
import { getAccessToken, removeAccessToken } from "@/lib/token";

function formatRole(role?: string) {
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

function formatInvitationStatus(status?: string) {
  if (!status) {
    return "Неизвестно";
  }

  if (status === "pending") {
    return "Ожидает принятия";
  }

  if (status === "accepted") {
    return "Принято";
  }

  if (status === "revoked") {
    return "Отозвано";
  }

  if (status === "expired") {
    return "Истекло";
  }

  return status;
}

function formatDate(dateString?: string | null) {
  if (!dateString) {
    return "—";
  }

  return new Date(dateString).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "long",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function DashboardStaffPage() {
  const router = useRouter();

  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AuthUser | null>(null);
  const [memberships, setMemberships] = useState<StaffMembershipItem[]>([]);
  const [invitations, setInvitations] = useState<StaffInvitation[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [pageError, setPageError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [actionInvitationId, setActionInvitationId] = useState<number | null>(null);
  const [copiedInvitationId, setCopiedInvitationId] = useState<number | null>(null);

  const [inviteForm, setInviteForm] = useState<{
    email: string;
    role: StaffRoleValue;
  }>({
    email: "",
    role: "coach",
  });

  useEffect(() => {
    const savedToken = getAccessToken();

    if (!savedToken) {
      router.push("/login");
      return;
    }

    setToken(savedToken);

    async function loadPage() {
      try {
        const currentUser = await apiRequest<AuthUser>("/auth/me", {
          method: "GET",
          token: savedToken,
        });

        if (currentUser.staff_memberships.length === 0) {
          router.push("/onboarding");
          return;
        }

        setUser(currentUser);

        const primaryMembership = currentUser.staff_memberships[0];
        if (!primaryMembership) {
          router.push("/onboarding");
          return;
        }

        if (
          primaryMembership.role !== "owner" &&
          primaryMembership.role !== "admin"
        ) {
          setIsLoading(false);
          return;
        }

        const [staffInvitations, staffMemberships] = await Promise.all([
          apiRequest<StaffInvitation[]>(
            `/staff-invitations?club_id=${primaryMembership.club_id}&active_only=true`,
            {
              method: "GET",
              token: savedToken,
            },
          ),
          apiRequest<StaffMembershipItem[]>(
            `/management/staff-memberships?club_id=${primaryMembership.club_id}&active_only=true`,
            {
              method: "GET",
              token: savedToken,
            },
          ),
        ]);

        setInvitations(staffInvitations);
        setMemberships(staffMemberships);
      } catch (loadError) {
        if (loadError instanceof Error) {
          setPageError(loadError.message);
        } else {
          setPageError("Не удалось загрузить сотрудников и приглашения");
        }
      } finally {
        setIsLoading(false);
      }
    }

    void loadPage();
  }, [router]);

  async function handleCreateInvitation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!token || !user) {
      setPageError("Нет доступа к токену или профилю пользователя");
      return;
    }

    const primaryMembership = user.staff_memberships[0];
    if (!primaryMembership) {
      setPageError("Не найдено membership текущего пользователя");
      return;
    }

    setPageError("");
    setIsSubmitting(true);

    try {
      const payload: StaffInvitationCreatePayload = {
        club_id: primaryMembership.club_id,
        email: inviteForm.email.trim(),
        role: inviteForm.role,
      };

      const createdInvitation = await apiRequest<StaffInvitation>(
        "/staff-invitations",
        {
          method: "POST",
          token,
          body: JSON.stringify(payload),
        },
      );

      setInvitations((current) => [createdInvitation, ...current]);
      setInviteForm({
        email: "",
        role: primaryMembership.role === "owner" ? "admin" : "coach",
      });
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать приглашение");
      }
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleRevokeInvitation(invitationId: number) {
    if (!token) {
      setPageError("Нет access token");
      return;
    }

    setPageError("");
    setActionInvitationId(invitationId);

    try {
      const updatedInvitation = await apiRequest<StaffInvitation>(
        `/staff-invitations/${invitationId}/revoke`,
        {
          method: "POST",
          token,
        },
      );

      setInvitations((current) =>
        current.map((item) =>
          item.id === invitationId ? updatedInvitation : item,
        ),
      );
    } catch (revokeError) {
      if (revokeError instanceof Error) {
        setPageError(revokeError.message);
      } else {
        setPageError("Не удалось отозвать приглашение");
      }
    } finally {
      setActionInvitationId(null);
    }
  }

  async function handleCopyInvitationLink(
    invitationId: number,
    link: string | null,
  ) {
    if (!link) {
      setPageError("Для этого приглашения ссылка пока не доступна");
      return;
    }

    try {
      await navigator.clipboard.writeText(link);
      setCopiedInvitationId(invitationId);
    } catch {
      setPageError("Не удалось скопировать ссылку");
    }
  }

  if (isLoading) {
    return (
      <main className="min-h-screen bg-[#f4f8ff] px-6 py-8 md:px-8">
        <div className="mx-auto max-w-7xl">
          <div className="rounded-[30px] border border-[var(--light-line)] bg-white/88 px-8 py-6 text-[var(--text-dark)] shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            Загружаем сотрудников и приглашения...
          </div>
        </div>
      </main>
    );
  }

  if (!user) {
    return null;
  }

  const primaryMembership = user.staff_memberships[0];
  const clubName = primaryMembership?.club_name ?? "Клуб не назначен";
  const roleLabel = formatRole(primaryMembership?.role);
  const canManageStaff =
    primaryMembership?.role === "owner" || primaryMembership?.role === "admin";

  const availableRoles: StaffRoleValue[] =
    primaryMembership?.role === "owner" ? ["admin", "coach"] : ["coach"];

  const activeInvitationsCount = invitations.filter(
    (item) => item.status === "pending" && item.is_active,
  ).length;

  const activeStaffCount = memberships.filter((item) => item.is_active).length;

  if (!canManageStaff) {
    return (
      <ProductShell
        userName={user.full_name}
        clubName={clubName}
        roleLabel={roleLabel}
        pageEyebrow="Сотрудники"
        pageTitle="У тебя нет доступа к управлению командой"
        pageDescription="Этот раздел доступен только владельцу клуба и администратору. Для тренера здесь будет закрытая зона."
        stats={[
          { label: "Клуб", value: clubName },
          { label: "Текущая роль", value: roleLabel },
          { label: "Раздел", value: "Сотрудники" },
        ]}
        activeItem="Сотрудники"
        onLogout={() => {
          removeAccessToken();
          router.push("/login");
        }}
      >
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-6 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
          <div className="text-sm font-semibold">Доступ ограничен</div>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-[var(--muted-dark)]">
            Сейчас backend защищает этот раздел по ролям. Когда пользователь имеет
            роль тренера, данные сотрудников и приглашений не открываются.
          </p>
        </section>
      </ProductShell>
    );
  }

  return (
    <ProductShell
      userName={user.full_name}
      clubName={clubName}
      roleLabel={roleLabel}
      pageEyebrow="Команда клуба"
      pageTitle="Сотрудники и приглашения"
      pageDescription="Приглашай администраторов и тренеров, следи за активными приглашениями и контролируй состав команды клуба."
      stats={[
        { label: "Активные сотрудники", value: String(activeStaffCount) },
        { label: "Активные приглашения", value: String(activeInvitationsCount) },
        { label: "Твоя роль", value: roleLabel },
      ]}
      activeItem="Сотрудники"
      onLogout={() => {
        removeAccessToken();
        router.push("/login");
      }}
    >
      {pageError ? (
        <section className="rounded-[24px] border border-red-100 bg-red-50 px-5 py-4 text-sm text-red-600">
          {pageError}
        </section>
      ) : null}

      <section className="grid gap-4 xl:grid-cols-[0.92fr_1.08fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Новое приглашение
              </div>
              <div className="mt-2 text-2xl font-semibold">
                Добавить сотрудника в команду
              </div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              Управление
            </div>
          </div>

          <p className="mt-4 text-sm leading-7 text-[var(--muted-dark)]">
            Владелец может приглашать администраторов и тренеров. Администратор
            может приглашать только тренеров. Backend уже валидирует эти ограничения.
          </p>

          <form onSubmit={handleCreateInvitation} className="mt-6 space-y-4">
            <div>
              <label className="mb-2 block text-sm font-medium">Email сотрудника</label>
              <input
                type="email"
                value={inviteForm.email}
                onChange={(event) =>
                  setInviteForm((current) => ({
                    ...current,
                    email: event.target.value,
                  }))
                }
                className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                placeholder="coach@sportsync.dev"
                required
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">Роль</label>
              <select
                value={inviteForm.role}
                onChange={(event) =>
                  setInviteForm((current) => ({
                    ...current,
                    role: event.target.value as StaffRoleValue,
                  }))
                }
                className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
              >
                {availableRoles.map((role) => (
                  <option key={role} value={role}>
                    {formatRole(role)}
                  </option>
                ))}
              </select>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
            >
              {isSubmitting ? "Создаём приглашение..." : "Отправить приглашение"}
            </button>
          </form>
        </section>

        <section className="grid gap-4 md:grid-cols-2">
          <div className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              Правила ролей
            </div>

            <div className="mt-4 space-y-3">
              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Владелец</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Полный контроль клуба, приглашений и ролей сотрудников.
                </div>
              </div>

              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Администратор</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Может просматривать сотрудников и приглашать только тренеров.
                </div>
              </div>

              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Тренер</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Работает в своей тренировочной зоне и не управляет командой клуба.
                </div>
              </div>
            </div>
          </div>

          <div className="grid-surface-dark rounded-[32px] bg-gradient-to-br from-[#0c1631] via-[#1744a6] to-[#7ba7ff] p-5 text-white shadow-[0_24px_60px_rgba(23,68,166,0.24)] md:p-6">
            <div className="text-xs uppercase tracking-[0.16em] text-white/72">
              Сводка команды
            </div>

            <div className="mt-5 grid gap-3">
              <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
                <div className="text-xs text-white/72">Сотрудников в клубе</div>
                <div className="mt-2 text-2xl font-semibold">{activeStaffCount}</div>
              </div>

              <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
                <div className="text-xs text-white/72">Приглашений ожидают принятия</div>
                <div className="mt-2 text-2xl font-semibold">{activeInvitationsCount}</div>
              </div>

              <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
                <div className="text-xs text-white/72">Текущий клуб</div>
                <div className="mt-2 text-lg font-semibold">{clubName}</div>
              </div>
            </div>
          </div>
        </section>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.08fr_0.92fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Приглашения
              </div>
              <div className="mt-2 text-2xl font-semibold">Актуальные приглашения</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {invitations.length} всего
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {invitations.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Пока приглашений нет. Первое приглашение можно создать через форму слева.
              </div>
            ) : (
              invitations.map((invitation) => (
                <div
                  key={invitation.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                    <div>
                      <div className="text-sm font-semibold">{invitation.email}</div>
                      <div className="mt-2 flex flex-wrap gap-2">
                        <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                          {formatRole(invitation.role)}
                        </span>
                        <span className="rounded-full bg-[#f3f7ff] px-3 py-1 text-xs font-semibold text-[var(--muted-dark)]">
                          {formatInvitationStatus(invitation.status)}
                        </span>
                      </div>
                    </div>

                    {invitation.status === "pending" && invitation.is_active ? (
                      <button
                        onClick={() => void handleRevokeInvitation(invitation.id)}
                        disabled={actionInvitationId === invitation.id}
                        className="rounded-full border border-[var(--light-line)] bg-white px-4 py-2 text-sm font-medium text-[var(--text-dark)] transition hover:bg-[#f5f8ff] disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        {actionInvitationId === invitation.id
                          ? "Отзываем..."
                          : "Отозвать"}
                      </button>
                    ) : null}
                  </div>

                  <div className="mt-4 grid gap-3 md:grid-cols-2">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Пригласил
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {invitation.invited_by_full_name ?? "—"}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Истекает
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {formatDate(invitation.expires_at)}
                      </div>
                    </div>
                  </div>

                  {invitation.invitation_link ? (
                    <div className="mt-4 rounded-[18px] border border-[var(--light-line)] bg-white px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Ссылка приглашения
                      </div>
                      <div className="mt-2 break-all text-xs leading-6 text-[var(--muted-dark)]">
                        {invitation.invitation_link}
                      </div>

                      <button
                        onClick={() =>
                          void handleCopyInvitationLink(
                            invitation.id,
                            invitation.invitation_link,
                          )
                        }
                        className="mt-3 rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold text-[var(--accent)] transition hover:bg-[#dfeaff]"
                      >
                        {copiedInvitationId === invitation.id
                          ? "Ссылка скопирована"
                          : "Скопировать ссылку"}
                      </button>
                    </div>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </section>

        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Сотрудники клуба
              </div>
              <div className="mt-2 text-2xl font-semibold">Текущая команда</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {memberships.length} всего
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {memberships.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Сотрудники пока не добавлены.
              </div>
            ) : (
              memberships.map((membership) => (
                <div
                  key={membership.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">
                        {membership.user_full_name ?? "Без имени"}
                      </div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {membership.user_email ?? "Без email"}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      {membership.role_label}
                    </span>
                  </div>

                  <div className="mt-4 grid gap-3">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Телефон
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {membership.user_phone ?? "Не указан"}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Статус
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {membership.is_active ? "Активен" : "Неактивен"}
                      </div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>
      </section>
    </ProductShell>
  );
}
