"use client";

import { useEffect, useMemo, useState } from "react";

import { PageErrorBanner, PageLoadingScreen } from "@/components/page-state";
import { ProductShell } from "@/components/product-shell";
import { useDashboardUser } from "@/hooks/use-dashboard-user";
import { apiRequest } from "@/lib/api";
import type {
  AthleteGroupAssignmentItem,
  AthleteItem,
  GroupItem,
} from "@/lib/academy";
import type { AttendanceRecordItem, TrainingSessionItem } from "@/lib/attendance";

type AttendanceStatusValue =
  | "присутствовал"
  | "отсутствовал"
  | "уважительная причина";

type AttendanceRecordCreatePayload = {
  training_session_id: number;
  athlete_id: number;
  marked_by_staff_membership_id: number;
  status: AttendanceStatusValue;
  notes?: string | null;
};

type AttendanceRecordUpdatePayload = {
  status: AttendanceStatusValue;
  marked_by_staff_membership_id: number;
  notes?: string | null;
};

type TrainingSessionStatusValue = "planned" | "completed" | "canceled";

type TrainingSessionStatusUpdatePayload = {
  status: TrainingSessionStatusValue;
};

const STATUS_OPTIONS: Array<{
  value: AttendanceStatusValue;
  label: string;
  compactLabel: string;
}> = [
  { value: "присутствовал", label: "Присутствовал", compactLabel: "✓" },
  { value: "отсутствовал", label: "Отсутствовал", compactLabel: "×" },
  { value: "уважительная причина", label: "Уважительная причина", compactLabel: "У" },
];

function formatDate(dateString?: string | null) {
  if (!dateString) {
    return "—";
  }

  return new Date(dateString).toLocaleDateString("ru-RU", {
    day: "2-digit",
    month: "long",
  });
}

function formatBirthDate(dateString?: string | null) {
  if (!dateString) {
    return "—";
  }

  return new Date(dateString).toLocaleDateString("ru-RU", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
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

function pickDefaultSession(sessions: TrainingSessionItem[]) {
  return (
    sessions.find(
      (session) => isToday(session.session_date) && session.status === "planned",
    ) ??
    sessions.find((session) => session.status === "planned") ??
    sessions[0] ??
    null
  );
}

function getAttendanceTone(status?: string | null) {
  if (status === "присутствовал") {
    return "bg-emerald-50 text-emerald-700";
  }

  if (status === "отсутствовал") {
    return "bg-rose-50 text-rose-700";
  }

  if (status === "уважительная причина") {
    return "bg-amber-50 text-amber-700";
  }

  return "bg-[#edf3ff] text-[var(--accent)]";
}

function getActionButtonClassName(
  option: AttendanceStatusValue,
  currentStatus?: string | null,
) {
  const isActive = currentStatus === option;

  if (option === "присутствовал") {
    return isActive
      ? "border-emerald-200 bg-emerald-50 text-emerald-700"
      : "border-[var(--light-line)] bg-white text-emerald-700 hover:bg-emerald-50";
  }

  if (option === "отсутствовал") {
    return isActive
      ? "border-rose-200 bg-rose-50 text-rose-700"
      : "border-[var(--light-line)] bg-white text-rose-700 hover:bg-rose-50";
  }

  return isActive
    ? "border-amber-200 bg-amber-50 text-amber-700"
    : "border-[var(--light-line)] bg-white text-amber-700 hover:bg-amber-50";
}

export default function DashboardAttendancePage() {
  const {
    accessToken,
    user,
    primaryMembership,
    clubName,
    roleLabel,
    isLoading: isAuthLoading,
    handleLogout,
  } = useDashboardUser();

  const [groups, setGroups] = useState<GroupItem[]>([]);
  const [sessions, setSessions] = useState<TrainingSessionItem[]>([]);
  const [records, setRecords] = useState<AttendanceRecordItem[]>([]);
  const [athletes, setAthletes] = useState<AthleteItem[]>([]);
  const [assignments, setAssignments] = useState<AthleteGroupAssignmentItem[]>([]);

  const [selectedGroupId, setSelectedGroupId] = useState("");
  const [selectedSessionId, setSelectedSessionId] = useState("");

  const [pageError, setPageError] = useState("");
  const [isPageLoading, setIsPageLoading] = useState(true);
  const [actionAthleteId, setActionAthleteId] = useState<number | null>(null);
  const [actionSessionId, setActionSessionId] = useState<number | null>(null);
  const [isMarkingAllPresent, setIsMarkingAllPresent] = useState(false);

  const canManageAllGroups =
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
          groupsResponse,
          sessionsResponse,
          recordsResponse,
          athletesResponse,
          assignmentsResponse,
        ] = await Promise.all([
          apiRequest<GroupItem[]>("/management/groups?active_only=true", {
            method: "GET",
            token: accessToken,
          }),
          apiRequest<TrainingSessionItem[]>(
            "/management/training-sessions?active_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<AttendanceRecordItem[]>(
            "/management/attendance-records?active_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<AthleteItem[]>(
            `/management/athletes?club_id=${primaryMembership.club_id}&active_only=true`,
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<AthleteGroupAssignmentItem[]>(
            "/management/athlete-group-assignments?active_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
        ]);

        setGroups(groupsResponse);
        setSessions(sessionsResponse);
        setRecords(recordsResponse);
        setAthletes(athletesResponse);
        setAssignments(assignmentsResponse);
      } catch (loadError) {
        if (loadError instanceof Error) {
          setPageError(loadError.message);
        } else {
          setPageError("Не удалось загрузить посещаемость");
        }
      } finally {
        setIsPageLoading(false);
      }
    }

    void loadPage();
  }, [accessToken, isAuthLoading, primaryMembership]);

  const athleteMap = useMemo(
    () => new Map(athletes.map((athlete) => [athlete.id, athlete])),
    [athletes],
  );

  const availableGroups = useMemo(() => {
    const sortedGroups = [...groups].sort((left, right) =>
      left.name.localeCompare(right.name, "ru"),
    );

    if (canManageAllGroups || !primaryMembership) {
      return sortedGroups;
    }

    const coachGroupIds = new Set(
      sessions
        .filter(
          (session) =>
            session.conducted_by_staff_membership_id === primaryMembership.id,
        )
        .map((session) => session.group_id),
    );

    return sortedGroups.filter((group) => coachGroupIds.has(group.id));
  }, [canManageAllGroups, groups, primaryMembership, sessions]);

  useEffect(() => {
    if (availableGroups.length === 0) {
      setSelectedGroupId("");
      return;
    }

    const groupStillAvailable = availableGroups.some(
      (group) => String(group.id) === selectedGroupId,
    );

    if (!groupStillAvailable) {
      setSelectedGroupId(String(availableGroups[0].id));
    }
  }, [availableGroups, selectedGroupId]);

  const selectedGroup = useMemo(
    () => availableGroups.find((group) => group.id === Number(selectedGroupId)) ?? null,
    [availableGroups, selectedGroupId],
  );

  const groupSessions = useMemo(
    () =>
      sessions
        .filter((session) => session.group_id === Number(selectedGroupId))
        .sort((left, right) => getSessionTimestamp(right) - getSessionTimestamp(left)),
    [selectedGroupId, sessions],
  );

  useEffect(() => {
    if (groupSessions.length === 0) {
      setSelectedSessionId("");
      return;
    }

    const sessionStillAvailable = groupSessions.some(
      (session) => String(session.id) === selectedSessionId,
    );

    if (!sessionStillAvailable) {
      const defaultSession = pickDefaultSession(groupSessions);
      setSelectedSessionId(defaultSession ? String(defaultSession.id) : "");
    }
  }, [groupSessions, selectedSessionId]);

  const selectedSession = useMemo(
    () => groupSessions.find((session) => session.id === Number(selectedSessionId)) ?? null,
    [groupSessions, selectedSessionId],
  );

  const selectedSessionRecords = useMemo(
    () =>
      records.filter(
        (record) => record.training_session_id === Number(selectedSessionId),
      ),
    [records, selectedSessionId],
  );

  const selectedSessionRecordMap = useMemo(
    () => new Map(selectedSessionRecords.map((record) => [record.athlete_id, record])),
    [selectedSessionRecords],
  );

  const rosterReferenceDate = selectedSession?.session_date ?? new Date().toISOString().slice(0, 10);

  const selectedGroupRoster = useMemo(() => {
    if (!selectedGroup) {
      return [];
    }

    const athleteIds = new Set<number>();

    assignments.forEach((assignment) => {
      const isSameGroup = assignment.group_id === selectedGroup.id;
      const startsBeforeReference = assignment.start_date <= rosterReferenceDate;
      const endsAfterReference =
        !assignment.end_date || assignment.end_date >= rosterReferenceDate;

      if (isSameGroup && startsBeforeReference && endsAfterReference) {
        athleteIds.add(assignment.athlete_id);
      }
    });

    return Array.from(athleteIds)
      .map((athleteId) => athleteMap.get(athleteId) ?? null)
      .filter((athlete): athlete is AthleteItem => athlete !== null)
      .sort((left, right) => left.full_name.localeCompare(right.full_name, "ru"));
  }, [assignments, athleteMap, rosterReferenceDate, selectedGroup]);

  const markedCount = selectedSessionRecords.length;
  const waitingCount = Math.max(selectedGroupRoster.length - markedCount, 0);
  const completionPercent =
    selectedGroupRoster.length === 0
      ? 0
      : Math.round((markedCount / selectedGroupRoster.length) * 100);

  const todaySessionsCount = useMemo(
    () => sessions.filter((session) => isToday(session.session_date)).length,
    [sessions],
  );

  const presentCount = useMemo(
    () =>
      selectedSessionRecords.filter((record) => record.status === "присутствовал")
        .length,
    [selectedSessionRecords],
  );

  const absentCount = useMemo(
    () =>
      selectedSessionRecords.filter((record) => record.status === "отсутствовал")
        .length,
    [selectedSessionRecords],
  );

  const excusedCount = useMemo(
    () =>
      selectedSessionRecords.filter(
        (record) => record.status === "уважительная причина",
      ).length,
    [selectedSessionRecords],
  );

  const recentGroupSessions = useMemo(() => groupSessions.slice(0, 6), [groupSessions]);

  function incrementSessionAttendanceCount(sessionId: number) {
    setSessions((current) =>
      current.map((session) =>
        session.id === sessionId
          ? {
              ...session,
              attendance_records_count: session.attendance_records_count + 1,
            }
          : session,
      ),
    );
  }

  async function handleMarkAttendance(
    athleteId: number,
    status: AttendanceStatusValue,
  ) {
    if (!accessToken || !primaryMembership) {
      setPageError("Нет доступа к сохранению посещаемости");
      return;
    }

    if (!selectedSession) {
      setPageError("Сначала выбери занятие для этой группы");
      return;
    }

    if (selectedSession.status === "canceled") {
      setPageError("Для отменённого занятия посещаемость менять нельзя");
      return;
    }

    if (selectedSession.status === "completed") {
      setPageError("Занятие уже завершено");
      return;
    }

    const existingRecord = selectedSessionRecordMap.get(athleteId) ?? null;

    setPageError("");
    setActionAthleteId(athleteId);

    try {
      if (existingRecord) {
        const payload: AttendanceRecordUpdatePayload = {
          status,
          marked_by_staff_membership_id: primaryMembership.id,
          notes: existingRecord.notes ?? null,
        };

        const updatedRecord = await apiRequest<AttendanceRecordItem>(
          `/management/attendance-records/${existingRecord.id}`,
          {
            method: "PATCH",
            token: accessToken,
            body: JSON.stringify(payload),
          },
        );

        setRecords((current) =>
          current.map((item) => (item.id === existingRecord.id ? updatedRecord : item)),
        );
      } else {
        const payload: AttendanceRecordCreatePayload = {
          training_session_id: selectedSession.id,
          athlete_id: athleteId,
          marked_by_staff_membership_id: primaryMembership.id,
          status,
          notes: null,
        };

        const createdRecord = await apiRequest<AttendanceRecordItem>(
          "/management/attendance-records",
          {
            method: "POST",
            token: accessToken,
            body: JSON.stringify(payload),
          },
        );

        setRecords((current) => [createdRecord, ...current]);
        incrementSessionAttendanceCount(selectedSession.id);
      }
    } catch (actionError) {
      if (actionError instanceof Error) {
        setPageError(actionError.message);
      } else {
        setPageError("Не удалось сохранить отметку посещаемости");
      }
    } finally {
      setActionAthleteId(null);
    }
  }

  async function handleMarkAllPresent() {
    if (!accessToken || !primaryMembership) {
      setPageError("Нет доступа к массовой отметке");
      return;
    }

    if (!selectedSession) {
      setPageError("Сначала выбери занятие");
      return;
    }

    if (selectedSession.status !== "planned") {
      setPageError("Массовая отметка доступна только для активного занятия");
      return;
    }

    const athletesToMark = selectedGroupRoster.filter(
      (athlete) => !selectedSessionRecordMap.has(athlete.id),
    );

    if (athletesToMark.length === 0) {
      return;
    }

    setPageError("");
    setIsMarkingAllPresent(true);

    try {
      for (const athlete of athletesToMark) {
        const payload: AttendanceRecordCreatePayload = {
          training_session_id: selectedSession.id,
          athlete_id: athlete.id,
          marked_by_staff_membership_id: primaryMembership.id,
          status: "присутствовал",
          notes: null,
        };

        const createdRecord = await apiRequest<AttendanceRecordItem>(
          "/management/attendance-records",
          {
            method: "POST",
            token: accessToken,
            body: JSON.stringify(payload),
          },
        );

        setRecords((current) => [createdRecord, ...current]);
        incrementSessionAttendanceCount(selectedSession.id);
      }
    } catch (actionError) {
      if (actionError instanceof Error) {
        setPageError(actionError.message);
      } else {
        setPageError("Не удалось массово отметить посещаемость");
      }
    } finally {
      setIsMarkingAllPresent(false);
    }
  }

  async function handleUpdateSessionStatus(
    session: TrainingSessionItem,
    status: TrainingSessionStatusValue,
  ) {
    if (!accessToken) {
      setPageError("Нет доступа к изменению статуса занятия");
      return;
    }

    setPageError("");
    setActionSessionId(session.id);

    try {
      const payload: TrainingSessionStatusUpdatePayload = { status };

      const updatedSession = await apiRequest<TrainingSessionItem>(
        `/management/training-sessions/${session.id}/status`,
        {
          method: "PATCH",
          token: accessToken,
          body: JSON.stringify(payload),
        },
      );

      setSessions((current) =>
        current.map((item) => (item.id === session.id ? updatedSession : item)),
      );
    } catch (actionError) {
      if (actionError instanceof Error) {
        setPageError(actionError.message);
      } else {
        setPageError("Не удалось обновить статус занятия");
      }
    } finally {
      setActionSessionId(null);
    }
  }

  if (isAuthLoading || isPageLoading) {
    return <PageLoadingScreen message="Загружаем посещаемость..." />;
  }

  if (!user || !primaryMembership) {
    return null;
  }

  return (
    <ProductShell
      userName={user.full_name}
      clubName={clubName}
      roleLabel={roleLabel}
      pageEyebrow="Посещаемость"
      pageTitle="Журнал посещаемости по группе"
      pageDescription="Сначала видна таблица состава группы, а уже ниже идут сводка, статус занятия и дополнительные блоки."
      stats={[
        { label: "Доступных групп", value: String(availableGroups.length) },
        { label: "Занятий", value: String(sessions.length) },
        { label: "Сегодня", value: String(todaySessionsCount) },
      ]}
      onLogout={handleLogout}
    >
      <PageErrorBanner message={pageError} />

      <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
        <div className="flex flex-col gap-5">
          <div className="flex flex-col gap-4 xl:flex-row xl:items-start xl:justify-between">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Таблица посещаемости
              </div>
              <div className="mt-2 text-2xl font-semibold">Состав группы</div>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-[var(--muted-dark)]">
                Логику берём из журнала: сначала список спортсменов, затем быстрые действия по каждому.
              </p>
            </div>

            <div className="grid gap-3 sm:grid-cols-2 xl:min-w-[440px]">
              <div>
                <label className="mb-2 block text-sm font-medium">
                  {canManageAllGroups ? "Группа" : "Занятие"}
                </label>

                {canManageAllGroups ? (
                  <select
                    value={selectedGroupId}
                    onChange={(event) => setSelectedGroupId(event.target.value)}
                    className="w-full rounded-[18px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 text-sm outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  >
                    <option value="">Выбери группу</option>
                    {availableGroups.map((group) => (
                      <option key={group.id} value={group.id}>
                        {group.name}
                      </option>
                    ))}
                  </select>
                ) : (
                  <select
                    value={selectedSessionId}
                    onChange={(event) => setSelectedSessionId(event.target.value)}
                    className="w-full rounded-[18px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 text-sm outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  >
                    <option value="">Выбери занятие</option>
                    {groupSessions.map((session) => (
                      <option key={session.id} value={session.id}>
                        {formatDate(session.session_date)} · {formatTime(session.start_time)}
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {canManageAllGroups ? (
                <div>
                  <label className="mb-2 block text-sm font-medium">Занятие</label>
                  <select
                    value={selectedSessionId}
                    onChange={(event) => setSelectedSessionId(event.target.value)}
                    className="w-full rounded-[18px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 text-sm outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  >
                    <option value="">Выбери занятие</option>
                    {groupSessions.map((session) => (
                      <option key={session.id} value={session.id}>
                        {formatDate(session.session_date)} · {formatTime(session.start_time)}
                      </option>
                    ))}
                  </select>
                </div>
              ) : (
                <div>
                  <label className="mb-2 block text-sm font-medium">Мои группы</label>
                  <div className="flex min-h-[50px] flex-wrap gap-2 rounded-[18px] border border-[var(--light-line)] bg-[#fbfcff] p-2">
                    {availableGroups.length === 0 ? (
                      <div className="px-2 py-1 text-sm text-[var(--muted-dark)]">
                        Группы не найдены
                      </div>
                    ) : (
                      availableGroups.map((group) => {
                        const isActive = String(group.id) === selectedGroupId;

                        return (
                          <button
                            key={group.id}
                            type="button"
                            onClick={() => setSelectedGroupId(String(group.id))}
                            className={`rounded-full px-3 py-2 text-xs font-semibold transition ${
                              isActive
                                ? "bg-[#edf3ff] text-[var(--accent)]"
                                : "bg-white text-[var(--muted-dark)] hover:bg-[#f3f7ff]"
                            }`}
                          >
                            {group.name}
                          </button>
                        );
                      })
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>

          {selectedGroup ? (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                  Группа: {selectedGroup.name}
                </div>

                <div className="rounded-full bg-[#f7faff] px-3 py-1 text-xs font-semibold text-[var(--text-dark)]">
                  Спортсменов: {selectedGroupRoster.length}
                </div>

                <div className="rounded-full bg-[#f7faff] px-3 py-1 text-xs font-semibold text-[var(--text-dark)]">
                  Отмечены: {markedCount}
                </div>

                <div className="rounded-full bg-[#f7faff] px-3 py-1 text-xs font-semibold text-[var(--text-dark)]">
                  Осталось: {waitingCount}
                </div>
              </div>

              {!selectedSession ? (
                <div className="rounded-[22px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-4 text-sm leading-6 text-[var(--muted-dark)]">
                  Для выбранной группы ещё не выбрано занятие. Таблица состава уже видна, но отметки станут доступны после выбора занятия.
                </div>
              ) : null}

              <div className="overflow-hidden rounded-[28px] border border-[var(--light-line)] bg-[#f8fbff]">
                <div className="overflow-x-auto">
                  <table className="min-w-[980px] w-full">
                    <thead className="bg-[#f1f6ff]">
                      <tr className="text-left text-[11px] uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                        <th className="px-4 py-4 font-medium">Спортсмен</th>
                        <th className="px-4 py-4 font-medium text-center">
                          Присутствовал
                        </th>
                        <th className="px-4 py-4 font-medium text-center">
                          Отсутствовал
                        </th>
                        <th className="px-4 py-4 font-medium text-center">
                          Уважительная причина
                        </th>
                        <th className="px-4 py-4 font-medium">Текущий статус</th>
                        <th className="px-4 py-4 font-medium">Отметил</th>
                      </tr>
                    </thead>

                    <tbody>
                      {selectedGroupRoster.length === 0 ? (
                        <tr className="bg-white">
                          <td
                            colSpan={6}
                            className="border-t border-[var(--light-line)] px-4 py-8 text-center text-sm text-[var(--muted-dark)]"
                          >
                            В этой группе пока нет активного состава.
                          </td>
                        </tr>
                      ) : (
                        selectedGroupRoster.map((athlete, index) => {
                          const record =
                            selectedSessionRecordMap.get(athlete.id) ?? null;
                          const isBusy = actionAthleteId === athlete.id;
                          const isDisabled =
                            !selectedSession ||
                            selectedSession.status !== "planned" ||
                            isMarkingAllPresent;

                          return (
                            <tr
                              key={athlete.id}
                              className={`transition hover:bg-[#f5f9ff] ${
                                index % 2 === 0 ? "bg-white" : "bg-[#fbfdff]"
                              }`}
                            >
                              <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                                <div>
                                  <div className="text-sm font-semibold text-[var(--text-dark)]">
                                    {athlete.full_name}
                                  </div>
                                  <div className="mt-1 text-xs text-[var(--muted-dark)]">
                                    Дата рождения: {formatBirthDate(athlete.birth_date)}
                                  </div>
                                </div>
                              </td>

                              {STATUS_OPTIONS.map((option) => (
                                <td
                                  key={option.value}
                                  className="border-t border-[var(--light-line)] px-4 py-4 text-center align-top"
                                >
                                  <button
                                    type="button"
                                    title={option.label}
                                    onClick={() =>
                                      void handleMarkAttendance(athlete.id, option.value)
                                    }
                                    disabled={isBusy || isDisabled}
                                    className={`inline-flex h-11 w-11 items-center justify-center rounded-2xl border text-sm font-semibold transition ${getActionButtonClassName(
                                      option.value,
                                      record?.status ?? null,
                                    )} disabled:cursor-not-allowed disabled:opacity-60`}
                                  >
                                    {isBusy ? "…" : option.compactLabel}
                                  </button>
                                </td>
                              ))}

                              <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                                <span
                                  className={`inline-flex rounded-full px-3 py-1 text-xs font-semibold ${getAttendanceTone(
                                    record?.status ?? null,
                                  )}`}
                                >
                                  {record?.status ?? "не отмечен"}
                                </span>
                              </td>

                              <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                                <div className="text-sm text-[var(--text-dark)]">
                                  {record?.marked_by_staff_full_name ?? "—"}
                                </div>
                              </td>
                            </tr>
                          );
                        })
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
                <div className="max-w-2xl text-sm leading-6 text-[var(--muted-dark)]">
                  {selectedSession
                    ? selectedSession.status === "planned"
                      ? waitingCount > 0
                        ? "Можно быстро отметить всю группу как присутствующую, а затем точечно исправить исключения."
                        : "Все спортсмены уже отмечены. Занятие можно завершить."
                      : "Занятие не активно для редактирования. При необходимости его можно вернуть в работу."
                    : "Сначала выбери занятие, чтобы включить быстрые действия и изменение статусов."}
                </div>

                <div className="flex flex-wrap gap-2">
                  {selectedSession?.status === "planned" ? (
                    <>
                      <button
                        type="button"
                        onClick={() => void handleMarkAllPresent()}
                        disabled={
                          isMarkingAllPresent ||
                          actionSessionId === selectedSession.id ||
                          waitingCount === 0
                        }
                        className="rounded-full bg-emerald-50 px-4 py-2 text-xs font-semibold text-emerald-700 transition hover:bg-emerald-100 disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        {isMarkingAllPresent ? "Отмечаем..." : "Отметить всех присутствовали"}
                      </button>

                      <button
                        type="button"
                        onClick={() =>
                          void handleUpdateSessionStatus(selectedSession, "completed")
                        }
                        disabled={
                          actionSessionId === selectedSession.id || waitingCount > 0
                        }
                        className="rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold text-[var(--accent)] transition hover:bg-[#dfeaff] disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        {actionSessionId === selectedSession.id
                          ? "Обновляем..."
                          : "Завершить занятие"}
                      </button>

                      <button
                        type="button"
                        onClick={() =>
                          void handleUpdateSessionStatus(selectedSession, "canceled")
                        }
                        disabled={actionSessionId === selectedSession.id}
                        className="rounded-full border border-red-100 bg-red-50 px-4 py-2 text-xs font-semibold text-red-600 transition hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        Отменить занятие
                      </button>
                    </>
                  ) : selectedSession ? (
                    <button
                      type="button"
                      onClick={() =>
                        void handleUpdateSessionStatus(selectedSession, "planned")
                      }
                      disabled={actionSessionId === selectedSession.id}
                      className="rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold text-[var(--accent)] transition hover:bg-[#dfeaff] disabled:cursor-not-allowed disabled:opacity-70"
                    >
                      {actionSessionId === selectedSession.id
                        ? "Обновляем..."
                        : "Вернуть в работу"}
                    </button>
                  ) : null}
                </div>
              </div>
            </>
          ) : (
            <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
              {canManageAllGroups
                ? "Выбери группу, чтобы открыть журнал посещаемости."
                : "Для этого тренера пока не найдено групп с занятиями."}
            </div>
          )}
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-[0.96fr_1.04fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Текущее занятие
              </div>
              <div className="mt-2 text-2xl font-semibold">Контекст и статус</div>
            </div>

            {selectedSession ? (
              <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                {selectedSession.status_label}
              </span>
            ) : null}
          </div>

          {selectedSession ? (
            <div className="mt-5 space-y-4">
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4">
                <div className="text-sm font-semibold">{selectedSession.activity_name}</div>
                <div className="mt-2 text-sm text-[var(--muted-dark)]">
                  {selectedSession.group_name ?? "Группа не указана"} ·{" "}
                  {selectedSession.hall_name ?? "Зал не указан"}
                </div>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Дата
                  </div>
                  <div className="mt-1 text-sm font-medium">
                    {formatDate(selectedSession.session_date)}
                  </div>
                </div>

                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Время
                  </div>
                  <div className="mt-1 text-sm font-medium">
                    {formatTime(selectedSession.start_time)} -{" "}
                    {formatTime(selectedSession.end_time)}
                  </div>
                </div>

                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Отмечены
                  </div>
                  <div className="mt-1 text-sm font-medium">{markedCount}</div>
                </div>

                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Прогресс
                  </div>
                  <div className="mt-1 text-sm font-medium">{completionPercent}%</div>
                </div>
              </div>

              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="flex items-center justify-between gap-4">
                  <div className="text-sm font-semibold text-[var(--text-dark)]">
                    Готовность отметок
                  </div>
                  <div className="text-sm font-semibold text-[var(--accent)]">
                    {completionPercent}%
                  </div>
                </div>

                <div className="mt-3 h-3 rounded-full bg-[#dde7fb]">
                  <div
                    className="h-3 rounded-full bg-[var(--accent)] transition-all"
                    style={{ width: `${completionPercent}%` }}
                  />
                </div>
              </div>
            </div>
          ) : (
            <div className="mt-5 rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
              Выбери занятие, чтобы увидеть его состояние и управлять закрытием.
            </div>
          )}
        </section>

        <section className="grid gap-4 md:grid-cols-3">
          <div className="grid-surface-light rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Присутствовали</div>
            <div className="mt-2 text-2xl font-semibold text-[var(--text-dark)]">
              {presentCount}
            </div>
          </div>

          <div className="grid-surface-light rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Отсутствовали</div>
            <div className="mt-2 text-2xl font-semibold text-[var(--text-dark)]">
              {absentCount}
            </div>
          </div>

          <div className="grid-surface-light rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Уважительная причина</div>
            <div className="mt-2 text-2xl font-semibold text-[var(--text-dark)]">
              {excusedCount}
            </div>
          </div>
        </section>
      </section>

      <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
        <div className="flex items-center justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              История группы
            </div>
            <div className="mt-2 text-2xl font-semibold">Последние занятия</div>
          </div>

          <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
            {recentGroupSessions.length}
          </div>
        </div>

        <div className="mt-5 space-y-4">
          {recentGroupSessions.length === 0 ? (
            <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
              У этой группы пока нет занятий.
            </div>
          ) : (
            recentGroupSessions.map((session) => (
              <div
                key={session.id}
                className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="text-sm font-semibold">{session.activity_name}</div>
                    <div className="mt-1 text-sm text-[var(--muted-dark)]">
                      {formatDate(session.session_date)} ·{" "}
                      {formatTime(session.start_time)} - {formatTime(session.end_time)}
                    </div>
                  </div>

                  <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                    {session.status_label}
                  </span>
                </div>

                <div className="mt-3 text-sm text-[var(--muted-dark)]">
                  {session.hall_name ?? "Зал не указан"} · отметок:{" "}
                  {session.attendance_records_count}
                </div>
              </div>
            ))
          )}
        </div>
      </section>
    </ProductShell>
  );
}
