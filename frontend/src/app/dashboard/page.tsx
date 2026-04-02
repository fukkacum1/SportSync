"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { PageErrorBanner, PageLoadingScreen } from "@/components/page-state";
import { ProductShell } from "@/components/product-shell";
import { useDashboardUser } from "@/hooks/use-dashboard-user";
import { apiRequest } from "@/lib/api";
import type {
  AthleteItem,
  GroupItem,
} from "@/lib/academy";
import type { TrainingSessionItem } from "@/lib/attendance";
import type { AthleteDocumentItem } from "@/lib/documents";
import type { BranchItem, HallItem } from "@/lib/organization";
import type { StaffInvitation, StaffMembershipItem } from "@/lib/staff";

function formatDate(value?: string | null) {
  if (!value) {
    return "—";
  }

  return new Date(value).toLocaleDateString("ru-RU", {
    day: "2-digit",
    month: "long",
  });
}

function formatTime(value?: string | null) {
  if (!value) {
    return "—";
  }

  return value.slice(0, 5);
}

function isToday(dateString?: string | null) {
  if (!dateString) {
    return false;
  }

  const today = new Date();
  const target = new Date(dateString);

  return (
    today.getFullYear() === target.getFullYear() &&
    today.getMonth() === target.getMonth() &&
    today.getDate() === target.getDate()
  );
}

function getSessionTimestamp(session: TrainingSessionItem) {
  return new Date(`${session.session_date}T${session.start_time}`).getTime();
}

function getDocumentTone(status?: string | null) {
  if (status === "expired") {
    return "bg-rose-50 text-rose-700";
  }

  if (status === "expiring_soon") {
    return "bg-amber-50 text-amber-700";
  }

  if (status === "valid") {
    return "bg-emerald-50 text-emerald-700";
  }

  return "bg-[#edf3ff] text-[var(--accent)]";
}

function getDocumentLabel(status?: string | null) {
  if (status === "expired") {
    return "Просрочен";
  }

  if (status === "expiring_soon") {
    return "Истекает скоро";
  }

  if (status === "valid") {
    return "Актуален";
  }

  if (status === "no_expiry") {
    return "Без срока";
  }

  return "Неизвестно";
}

export default function DashboardOverviewPage() {
  const {
    accessToken,
    user,
    primaryMembership,
    clubName,
    roleLabel,
    isLoading: isAuthLoading,
    handleLogout,
  } = useDashboardUser();

  const [branches, setBranches] = useState<BranchItem[]>([]);
  const [halls, setHalls] = useState<HallItem[]>([]);
  const [groups, setGroups] = useState<GroupItem[]>([]);
  const [athletes, setAthletes] = useState<AthleteItem[]>([]);
  const [documents, setDocuments] = useState<AthleteDocumentItem[]>([]);
  const [sessions, setSessions] = useState<TrainingSessionItem[]>([]);
  const [memberships, setMemberships] = useState<StaffMembershipItem[]>([]);
  const [invitations, setInvitations] = useState<StaffInvitation[]>([]);
  const [pageError, setPageError] = useState("");
  const [isPageLoading, setIsPageLoading] = useState(true);

  const canManageStaff =
    primaryMembership?.role === "owner" || primaryMembership?.role === "admin";

  useEffect(() => {
    if (isAuthLoading) {
      return;
    }

    if (!accessToken || !primaryMembership) {
      return;
    }

    async function loadPage() {
      try {
        const [
          branchesResponse,
          hallsResponse,
          groupsResponse,
          athletesResponse,
          documentsResponse,
          sessionsResponse,
        ] = await Promise.all([
          apiRequest<BranchItem[]>(
            `/management/branches?club_id=${primaryMembership.club_id}&active_only=true`,
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<HallItem[]>("/management/halls?active_only=true", {
            method: "GET",
            token: accessToken,
          }),
          apiRequest<GroupItem[]>("/management/groups?active_only=true", {
            method: "GET",
            token: accessToken,
          }),
          apiRequest<AthleteItem[]>(
            `/management/athletes?club_id=${primaryMembership.club_id}&active_only=true`,
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<AthleteDocumentItem[]>(
            "/management/athlete-documents?current_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<TrainingSessionItem[]>(
            "/management/training-sessions?active_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
        ]);

        setBranches(branchesResponse);
        setHalls(hallsResponse);
        setGroups(groupsResponse);
        setAthletes(athletesResponse);
        setDocuments(documentsResponse);
        setSessions(sessionsResponse);

        if (canManageStaff) {
          try {
            const [membershipsResponse, invitationsResponse] = await Promise.all([
              apiRequest<StaffMembershipItem[]>(
                `/management/staff-memberships?club_id=${primaryMembership.club_id}&active_only=true`,
                {
                  method: "GET",
                  token: accessToken,
                },
              ),
              apiRequest<StaffInvitation[]>(
                `/staff-invitations?club_id=${primaryMembership.club_id}&active_only=true`,
                {
                  method: "GET",
                  token: accessToken,
                },
              ),
            ]);

            setMemberships(membershipsResponse);
            setInvitations(invitationsResponse);
          } catch (staffLoadError) {
            if (staffLoadError instanceof Error) {
              setPageError(staffLoadError.message);
            } else {
              setPageError("Не удалось загрузить блок сотрудников");
            }
          }
        }
      } catch (loadError) {
        if (loadError instanceof Error) {
          setPageError(loadError.message);
        } else {
          setPageError("Не удалось загрузить обзор");
        }
      } finally {
        setIsPageLoading(false);
      }
    }

    void loadPage();
  }, [accessToken, canManageStaff, isAuthLoading, primaryMembership]);

  const sortedSessions = useMemo(
    () => [...sessions].sort((left, right) => getSessionTimestamp(left) - getSessionTimestamp(right)),
    [sessions],
  );

  const todaySessions = useMemo(
    () => sortedSessions.filter((session) => isToday(session.session_date)),
    [sortedSessions],
  );

  const upcomingSessions = useMemo(() => sortedSessions.slice(0, 6), [sortedSessions]);

  const expiredDocumentsCount = useMemo(
    () => documents.filter((item) => item.document_status === "expired").length,
    [documents],
  );

  const expiringSoonDocumentsCount = useMemo(
    () => documents.filter((item) => item.document_status === "expiring_soon").length,
    [documents],
  );

  const pendingInvitationsCount = useMemo(
    () =>
      invitations.filter((item) => item.status === "pending" && item.is_active).length,
    [invitations],
  );

  const activeStaffCount = useMemo(
    () => memberships.filter((item) => item.is_active).length,
    [memberships],
  );

  const plannedSessionsCount = useMemo(
    () => sessions.filter((item) => item.status === "planned").length,
    [sessions],
  );

  const completedSessionsCount = useMemo(
    () => sessions.filter((item) => item.status === "completed").length,
    [sessions],
  );

  const documentsNeedingAttention = useMemo(
    () =>
      documents
        .filter(
          (item) =>
            item.document_status === "expired" ||
            item.document_status === "expiring_soon",
        )
        .slice(0, 5),
    [documents],
  );

  if (isAuthLoading || isPageLoading) {
    return <PageLoadingScreen message="Загружаем обзор клуба..." />;
  }

  if (!user || !primaryMembership) {
    return null;
  }

  return (
    <ProductShell
      userName={user.full_name}
      clubName={clubName}
      roleLabel={roleLabel}
      pageEyebrow="Обзор"
      pageTitle="Пульс клуба и ключевые зоны внимания"
      pageDescription="Здесь собрана общая картина по клубу: структура, спортсмены, занятия на сегодня, документы и команда."
      stats={[
        { label: "Спортсмены", value: String(athletes.length) },
        { label: "Группы", value: String(groups.length) },
        { label: "Сегодня занятий", value: String(todaySessions.length) },
      ]}
      onLogout={handleLogout}
    >
      <PageErrorBanner message={pageError} />

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Link
          href="/dashboard/organization"
          className="rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] transition hover:-translate-y-0.5 hover:bg-white"
        >
          <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
            Организация
          </div>
          <div className="mt-2 text-xl font-semibold">Филиалы и залы</div>
          <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
            {branches.length} филиалов и {halls.length} залов.
          </p>
        </Link>

        <Link
          href="/dashboard/academy"
          className="rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] transition hover:-translate-y-0.5 hover:bg-white"
        >
          <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
            Академия
          </div>
          <div className="mt-2 text-xl font-semibold">Группы и спортсмены</div>
          <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
            {groups.length} групп и {athletes.length} спортсменов.
          </p>
        </Link>

        <Link
          href="/dashboard/attendance"
          className="rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] transition hover:-translate-y-0.5 hover:bg-white"
        >
          <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
            Посещаемость
          </div>
          <div className="mt-2 text-xl font-semibold">Занятия и отметки</div>
          <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
            {plannedSessionsCount} активных и {completedSessionsCount} завершённых занятий.
          </p>
        </Link>

        <Link
          href="/dashboard/documents"
          className="rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] transition hover:-translate-y-0.5 hover:bg-white"
        >
          <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
            Документы
          </div>
          <div className="mt-2 text-xl font-semibold">Контроль сроков</div>
          <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
            {expiredDocumentsCount + expiringSoonDocumentsCount} документов требуют внимания.
          </p>
        </Link>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.02fr_0.98fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Сводка
              </div>
              <div className="mt-2 text-2xl font-semibold">Оперативная картина</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {clubName}
            </div>
          </div>

          <div className="mt-5 grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
              <div className="text-xs text-[var(--muted-dark)]">Филиалы</div>
              <div className="mt-2 text-2xl font-semibold">{branches.length}</div>
            </div>

            <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
              <div className="text-xs text-[var(--muted-dark)]">Залы</div>
              <div className="mt-2 text-2xl font-semibold">{halls.length}</div>
            </div>

            <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
              <div className="text-xs text-[var(--muted-dark)]">Группы</div>
              <div className="mt-2 text-2xl font-semibold">{groups.length}</div>
            </div>

            <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
              <div className="text-xs text-[var(--muted-dark)]">Спортсмены</div>
              <div className="mt-2 text-2xl font-semibold">{athletes.length}</div>
            </div>

            <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
              <div className="text-xs text-[var(--muted-dark)]">Занятия сегодня</div>
              <div className="mt-2 text-2xl font-semibold">{todaySessions.length}</div>
            </div>

            <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
              <div className="text-xs text-[var(--muted-dark)]">Твоя роль</div>
              <div className="mt-2 text-lg font-semibold">{roleLabel}</div>
            </div>
          </div>
        </section>

        <section className="grid-surface-dark rounded-[32px] bg-gradient-to-br from-[#0c1631] via-[#1744a6] to-[#7ba7ff] p-5 text-white shadow-[0_24px_60px_rgba(23,68,166,0.24)] md:p-6">
          <div className="text-xs uppercase tracking-[0.16em] text-white/72">
            Фокус на сегодня
          </div>

          <div className="mt-5 grid gap-3">
            <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Документы</div>
              <div className="mt-2 text-lg font-semibold">
                {expiredDocumentsCount} просрочено, {expiringSoonDocumentsCount} истекает скоро
              </div>
            </div>

            <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Расписание</div>
              <div className="mt-2 text-lg font-semibold">
                {plannedSessionsCount} занятий в работе, {completedSessionsCount} завершено
              </div>
            </div>

            <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Команда</div>
              <div className="mt-2 text-lg font-semibold">
                {canManageStaff
                  ? `${activeStaffCount} сотрудников, ${pendingInvitationsCount} приглашений ждут ответа`
                  : "Управление сотрудниками доступно владельцу и администратору"}
              </div>
            </div>
          </div>
        </section>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.04fr_0.96fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Занятия
              </div>
              <div className="mt-2 text-2xl font-semibold">Сегодня и ближайшие</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {upcomingSessions.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {upcomingSessions.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Занятия пока не найдены.
              </div>
            ) : (
              upcomingSessions.map((session) => (
                <div
                  key={session.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">{session.activity_name}</div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {session.group_name ?? "Группа не указана"} ·{" "}
                        {session.hall_name ?? "Зал не указан"}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      {session.status_label}
                    </span>
                  </div>

                  <div className="mt-3 grid gap-3 md:grid-cols-3">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Дата
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {formatDate(session.session_date)}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Время
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {formatTime(session.start_time)} - {formatTime(session.end_time)}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Отметок
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {session.attendance_records_count}
                      </div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        <section className="grid gap-4">
          <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
            <div className="flex items-center justify-between gap-4">
              <div>
                <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                  Документы
                </div>
                <div className="mt-2 text-2xl font-semibold">Требуют внимания</div>
              </div>

              <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                {documentsNeedingAttention.length}
              </div>
            </div>

            <div className="mt-5 space-y-3">
              {documentsNeedingAttention.length === 0 ? (
                <div className="rounded-[22px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-5 text-sm text-[var(--muted-dark)]">
                  Просроченных и срочно истекающих документов сейчас нет.
                </div>
              ) : (
                documentsNeedingAttention.map((document) => (
                  <div
                    key={document.id}
                    className="flex items-center justify-between gap-4 rounded-[22px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-4"
                  >
                    <div>
                      <div className="text-sm font-semibold">
                        {document.athlete_full_name ?? "Спортсмен не указан"}
                      </div>
                      <div className="mt-1 text-xs text-[var(--muted-dark)]">
                        {document.original_filename}
                      </div>
                    </div>

                    <span
                      className={`rounded-full px-3 py-1 text-xs font-semibold ${getDocumentTone(
                        document.document_status,
                      )}`}
                    >
                      {getDocumentLabel(document.document_status)}
                    </span>
                  </div>
                ))
              )}
            </div>
          </section>

          <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
            <div className="flex items-center justify-between gap-4">
              <div>
                <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                  Команда
                </div>
                <div className="mt-2 text-2xl font-semibold">Сотрудники и доступ</div>
              </div>

              <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                {canManageStaff ? activeStaffCount : roleLabel}
              </div>
            </div>

            {canManageStaff ? (
              <div className="mt-5 grid gap-3 md:grid-cols-2">
                <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
                  <div className="text-xs text-[var(--muted-dark)]">Активные сотрудники</div>
                  <div className="mt-2 text-2xl font-semibold">{activeStaffCount}</div>
                </div>

                <div className="rounded-[20px] bg-[#f7faff] px-4 py-4">
                  <div className="text-xs text-[var(--muted-dark)]">Ожидают принятия</div>
                  <div className="mt-2 text-2xl font-semibold">{pendingInvitationsCount}</div>
                </div>
              </div>
            ) : (
              <div className="mt-5 rounded-[22px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-5 text-sm leading-6 text-[var(--muted-dark)]">
                Ты заходишь как {roleLabel.toLowerCase()}. Управление сотрудниками доступно владельцу клуба и администратору, но остальные разделы обзора работают в обычном режиме.
              </div>
            )}
          </section>
        </section>
      </section>
    </ProductShell>
  );
}
