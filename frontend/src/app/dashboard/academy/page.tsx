"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { PageErrorBanner, PageLoadingScreen } from "@/components/page-state";
import { ProductShell } from "@/components/product-shell";
import { useDashboardUser } from "@/hooks/use-dashboard-user";
import { apiRequest } from "@/lib/api";
import type {
  AthleteCreatePayload,
  AthleteGroupAssignmentCreatePayload,
  AthleteGroupAssignmentItem,
  AthleteItem,
  BranchItem,
  DirectionCreatePayload,
  DirectionItem,
  GroupCreatePayload,
  GroupItem,
} from "@/lib/academy";

function formatDateLabel(dateString?: string | null) {
  if (!dateString) {
    return "—";
  }

  return new Date(dateString).toLocaleDateString("ru-RU", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
}

export default function DashboardAcademyPage() {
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
  const [directions, setDirections] = useState<DirectionItem[]>([]);
  const [groups, setGroups] = useState<GroupItem[]>([]);
  const [athletes, setAthletes] = useState<AthleteItem[]>([]);
  const [assignments, setAssignments] = useState<AthleteGroupAssignmentItem[]>([]);
  const [pageError, setPageError] = useState("");
  const [isPageLoading, setIsPageLoading] = useState(true);

  const [isCreatingDirection, setIsCreatingDirection] = useState(false);
  const [isCreatingGroup, setIsCreatingGroup] = useState(false);
  const [isCreatingAthlete, setIsCreatingAthlete] = useState(false);
  const [isCreatingAssignment, setIsCreatingAssignment] = useState(false);

  const [directionForm, setDirectionForm] = useState({
    branch_id: "",
    name: "",
    description: "",
  });

  const [groupForm, setGroupForm] = useState({
    direction_id: "",
    name: "",
    min_age: "6",
    max_age: "12",
    capacity: "12",
    description: "",
  });

  const [athleteForm, setAthleteForm] = useState({
    full_name: "",
    birth_date: "",
    notes: "",
  });

  const [assignmentForm, setAssignmentForm] = useState({
    athlete_id: "",
    group_id: "",
    start_date: new Date().toISOString().slice(0, 10),
  });

  const canManageAcademy =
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
          directionsResponse,
          groupsResponse,
          athletesResponse,
          assignmentsResponse,
        ] = await Promise.all([
          apiRequest<BranchItem[]>(
            `/management/branches?club_id=${primaryMembership.club_id}&active_only=true`,
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<DirectionItem[]>("/management/directions?active_only=true", {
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
          apiRequest<AthleteGroupAssignmentItem[]>(
            "/management/athlete-group-assignments?active_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
        ]);

        setBranches(branchesResponse);
        setDirections(directionsResponse);
        setGroups(groupsResponse);
        setAthletes(athletesResponse);
        setAssignments(assignmentsResponse);

        if (branchesResponse.length > 0) {
          setDirectionForm((current) => ({
            ...current,
            branch_id: current.branch_id || String(branchesResponse[0].id),
          }));
        }

        if (directionsResponse.length > 0) {
          setGroupForm((current) => ({
            ...current,
            direction_id: current.direction_id || String(directionsResponse[0].id),
          }));
        }

        if (groupsResponse.length > 0) {
          setAssignmentForm((current) => ({
            ...current,
            group_id: current.group_id || String(groupsResponse[0].id),
          }));
        }

        if (athletesResponse.length > 0) {
          setAssignmentForm((current) => ({
            ...current,
            athlete_id: current.athlete_id || String(athletesResponse[0].id),
          }));
        }
      } catch (loadError) {
        if (loadError instanceof Error) {
          setPageError(loadError.message);
        } else {
          setPageError("Не удалось загрузить данные академии");
        }
      } finally {
        setIsPageLoading(false);
      }
    }

    void loadPage();
  }, [accessToken, isAuthLoading, primaryMembership]);

  const branchCount = useMemo(() => {
    const ids = new Set(
      directions
        .map((item) => item.branch_id)
        .filter((value): value is number => typeof value === "number"),
    );
    return ids.size;
  }, [directions]);

  async function handleCreateDirection(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !canManageAcademy) {
      setPageError("Недостаточно прав для создания направления");
      return;
    }

    setPageError("");
    setIsCreatingDirection(true);

    try {
      const payload: DirectionCreatePayload = {
        branch_id: Number(directionForm.branch_id),
        name: directionForm.name.trim(),
        description: directionForm.description.trim() || null,
      };

      const createdDirection = await apiRequest<DirectionItem>(
        "/management/directions",
        {
          method: "POST",
          token: accessToken,
          body: JSON.stringify(payload),
        },
      );

      setDirections((current) => [createdDirection, ...current]);
      setGroupForm((current) => ({
        ...current,
        direction_id: current.direction_id || String(createdDirection.id),
      }));
      setDirectionForm((current) => ({
        ...current,
        name: "",
        description: "",
      }));
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать направление");
      }
    } finally {
      setIsCreatingDirection(false);
    }
  }

  async function handleCreateGroup(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !canManageAcademy) {
      setPageError("Недостаточно прав для создания группы");
      return;
    }

    setPageError("");
    setIsCreatingGroup(true);

    try {
      const payload: GroupCreatePayload = {
        direction_id: Number(groupForm.direction_id),
        name: groupForm.name.trim(),
        min_age: Number(groupForm.min_age),
        max_age: Number(groupForm.max_age),
        capacity: Number(groupForm.capacity),
        description: groupForm.description.trim() || null,
      };

      const createdGroup = await apiRequest<GroupItem>("/management/groups", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify(payload),
      });

      setGroups((current) => [createdGroup, ...current]);
      setAssignmentForm((current) => ({
        ...current,
        group_id: current.group_id || String(createdGroup.id),
      }));
      setGroupForm((current) => ({
        ...current,
        name: "",
        description: "",
      }));
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать группу");
      }
    } finally {
      setIsCreatingGroup(false);
    }
  }

  async function handleCreateAthlete(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !primaryMembership || !canManageAcademy) {
      setPageError("Недостаточно прав для создания спортсмена");
      return;
    }

    setPageError("");
    setIsCreatingAthlete(true);

    try {
      const payload: AthleteCreatePayload = {
        club_id: primaryMembership.club_id,
        full_name: athleteForm.full_name.trim(),
        birth_date: athleteForm.birth_date,
        notes: athleteForm.notes.trim() || null,
      };

      const createdAthlete = await apiRequest<AthleteItem>("/management/athletes", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify(payload),
      });

      setAthletes((current) => [createdAthlete, ...current]);
      setAssignmentForm((current) => ({
        ...current,
        athlete_id: current.athlete_id || String(createdAthlete.id),
      }));
      setAthleteForm({
        full_name: "",
        birth_date: "",
        notes: "",
      });
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать спортсмена");
      }
    } finally {
      setIsCreatingAthlete(false);
    }
  }

  async function handleCreateAssignment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !canManageAcademy) {
      setPageError("Недостаточно прав для привязки спортсмена");
      return;
    }

    setPageError("");
    setIsCreatingAssignment(true);

    try {
      const payload: AthleteGroupAssignmentCreatePayload = {
        athlete_id: Number(assignmentForm.athlete_id),
        group_id: Number(assignmentForm.group_id),
        start_date: assignmentForm.start_date,
      };

      const createdAssignment = await apiRequest<AthleteGroupAssignmentItem>(
        "/management/athlete-group-assignments",
        {
          method: "POST",
          token: accessToken,
          body: JSON.stringify(payload),
        },
      );

      setAssignments((current) => [createdAssignment, ...current]);
      setAssignmentForm((current) => ({
        ...current,
        start_date: new Date().toISOString().slice(0, 10),
      }));
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать привязку спортсмена к группе");
      }
    } finally {
      setIsCreatingAssignment(false);
    }
  }

  if (isAuthLoading || isPageLoading) {
    return <PageLoadingScreen message="Загружаем академию..." />;
  }

  if (!user || !primaryMembership) {
    return null;
  }

  return (
    <ProductShell
      userName={user.full_name}
      clubName={clubName}
      roleLabel={roleLabel}
      pageEyebrow="Академия"
      pageTitle="Структура направлений, групп и спортсменов"
      pageDescription="Здесь собирается спортивная структура клуба: направления, группы, карточки спортсменов и активные привязки к группам."
      stats={[
        { label: "Направления", value: String(directions.length) },
        { label: "Группы", value: String(groups.length) },
        { label: "Спортсмены", value: String(athletes.length) },
      ]}
      onLogout={handleLogout}
    >
      <PageErrorBanner message={pageError} />

      {canManageAcademy ? (
          <section className="grid items-start gap-4 md:grid-cols-2">
            <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Создание направления
              </div>
              <div className="mt-2 text-2xl font-semibold">Новое направление</div>

              <form onSubmit={handleCreateDirection} className="mt-5 space-y-4">
                <div>
                  <label className="mb-2 block text-sm font-medium">Филиал</label>
                  <select
                    value={directionForm.branch_id}
                    onChange={(event) =>
                      setDirectionForm((current) => ({
                        ...current,
                        branch_id: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    required
                  >
                    <option value="">Выбери филиал</option>
                    {branches.map((branch) => (
                      <option key={branch.id} value={branch.id}>
                        {branch.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Название</label>
                  <input
                    value={directionForm.name}
                    onChange={(event) =>
                      setDirectionForm((current) => ({
                        ...current,
                        name: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="Художественная гимнастика"
                    required
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Описание</label>
                  <textarea
                    value={directionForm.description}
                    onChange={(event) =>
                      setDirectionForm((current) => ({
                        ...current,
                        description: event.target.value,
                      }))
                    }
                    className="min-h-28 w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="Короткое описание направления"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isCreatingDirection || branches.length === 0}
                  className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
                >
                  {isCreatingDirection ? "Создаём..." : "Создать направление"}
                </button>
              </form>
            </section>

            <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Создание группы
              </div>
              <div className="mt-2 text-2xl font-semibold">Новая группа</div>

              <form onSubmit={handleCreateGroup} className="mt-5 space-y-4">
                <div>
                  <label className="mb-2 block text-sm font-medium">Направление</label>
                  <select
                    value={groupForm.direction_id}
                    onChange={(event) =>
                      setGroupForm((current) => ({
                        ...current,
                        direction_id: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    required
                  >
                    <option value="">Выбери направление</option>
                    {directions.map((direction) => (
                      <option key={direction.id} value={direction.id}>
                        {direction.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Название группы</label>
                  <input
                    value={groupForm.name}
                    onChange={(event) =>
                      setGroupForm((current) => ({
                        ...current,
                        name: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="Junior A"
                    required
                  />
                </div>

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
                  <div>
                    <label className="mb-2 block text-sm font-medium">Мин. возраст</label>
                    <input
                      type="number"
                      min="0"
                      value={groupForm.min_age}
                      onChange={(event) =>
                        setGroupForm((current) => ({
                          ...current,
                          min_age: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      required
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">Макс. возраст</label>
                    <input
                      type="number"
                      min="0"
                      value={groupForm.max_age}
                      onChange={(event) =>
                        setGroupForm((current) => ({
                          ...current,
                          max_age: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      required
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">Вместимость</label>
                    <input
                      type="number"
                      min="1"
                      value={groupForm.capacity}
                      onChange={(event) =>
                        setGroupForm((current) => ({
                          ...current,
                          capacity: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      required
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Описание</label>
                  <textarea
                    value={groupForm.description}
                    onChange={(event) =>
                      setGroupForm((current) => ({
                        ...current,
                        description: event.target.value,
                      }))
                    }
                    className="min-h-28 w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="Короткое описание группы"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isCreatingGroup || directions.length === 0}
                  className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
                >
                  {isCreatingGroup ? "Создаём..." : "Создать группу"}
                </button>
              </form>
            </section>

            <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Создание спортсмена
              </div>
              <div className="mt-2 text-2xl font-semibold">Новая карточка</div>

              <form onSubmit={handleCreateAthlete} className="mt-5 space-y-4">
                <div>
                  <label className="mb-2 block text-sm font-medium">ФИО</label>
                  <input
                    value={athleteForm.full_name}
                    onChange={(event) =>
                      setAthleteForm((current) => ({
                        ...current,
                        full_name: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="Иванова София"
                    required
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Дата рождения</label>
                  <input
                    type="date"
                    value={athleteForm.birth_date}
                    onChange={(event) =>
                      setAthleteForm((current) => ({
                        ...current,
                        birth_date: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    required
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Комментарий</label>
                  <textarea
                    value={athleteForm.notes}
                    onChange={(event) =>
                      setAthleteForm((current) => ({
                        ...current,
                        notes: event.target.value,
                      }))
                    }
                    className="min-h-32 w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="Дополнительные заметки по спортсмену"
                  />
                </div>

                <button
                  type="submit"
                  disabled={isCreatingAthlete}
                  className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
                >
                  {isCreatingAthlete ? "Создаём..." : "Создать спортсмена"}
                </button>
              </form>
            </section>

            <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Привязка к группе
              </div>
              <div className="mt-2 text-2xl font-semibold">Назначить спортсмена</div>

              <form onSubmit={handleCreateAssignment} className="mt-5 space-y-4">
                <div>
                  <label className="mb-2 block text-sm font-medium">Спортсмен</label>
                  <select
                    value={assignmentForm.athlete_id}
                    onChange={(event) =>
                      setAssignmentForm((current) => ({
                        ...current,
                        athlete_id: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    required
                  >
                    <option value="">Выбери спортсмена</option>
                    {athletes.map((athlete) => (
                      <option key={athlete.id} value={athlete.id}>
                        {athlete.full_name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Группа</label>
                  <select
                    value={assignmentForm.group_id}
                    onChange={(event) =>
                      setAssignmentForm((current) => ({
                        ...current,
                        group_id: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    required
                  >
                    <option value="">Выбери группу</option>
                    {groups.map((group) => (
                      <option key={group.id} value={group.id}>
                        {group.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Дата начала</label>
                  <input
                    type="date"
                    value={assignmentForm.start_date}
                    onChange={(event) =>
                      setAssignmentForm((current) => ({
                        ...current,
                        start_date: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    required
                  />
                </div>

                <button
                  type="submit"
                  disabled={isCreatingAssignment || athletes.length === 0 || groups.length === 0}
                  className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
                >
                  {isCreatingAssignment ? "Назначаем..." : "Привязать спортсмена"}
                </button>
              </form>
            </section>
          </section>
        ) : (
          <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-6 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-sm font-semibold">Режим просмотра</div>
            <p className="mt-3 max-w-2xl text-sm leading-7 text-[var(--muted-dark)]">
              Тренер может просматривать данные академии, но создание направлений,
              групп, спортсменов и привязок доступно только владельцу клуба и администратору.
            </p>
          </section>
        )}


      <section className="grid gap-4 xl:grid-cols-[1.02fr_0.98fr]">
        <div className="grid-surface-dark rounded-[32px] bg-gradient-to-br from-[#2f6bff] via-[#5b8dff] to-[#dce8ff] p-5 text-white shadow-[0_24px_60px_rgba(47,107,255,0.22)] md:p-6">
          <div className="flex items-center justify-between">
            <div className="text-lg font-semibold">Структура академии</div>
            <div className="rounded-full bg-white/18 px-3 py-1 text-xs font-medium text-white">
              Живые данные
            </div>
          </div>

          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <div className="rounded-[22px] bg-white/14 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Филиалы в структуре</div>
              <div className="mt-2 text-2xl font-semibold">{branchCount}</div>
            </div>

            <div className="rounded-[22px] bg-white/14 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Активные привязки</div>
              <div className="mt-2 text-2xl font-semibold">{assignments.length}</div>
            </div>

            <div className="rounded-[22px] bg-white/14 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Текущая роль</div>
              <div className="mt-2 text-lg font-semibold">{roleLabel}</div>
            </div>
          </div>

          <p className="mt-5 max-w-2xl text-sm leading-7 text-white/82">
            Теперь этот экран не только читает данные из backend, но и позволяет
            управлять основными сущностями академии прямо из интерфейса.
          </p>
        </div>

        <div className="grid gap-4">
          <div className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              Что внутри модуля
            </div>

            <div className="mt-4 grid gap-3 md:grid-cols-2">
              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Направления</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Создаются внутри филиалов клуба и определяют верхний уровень структуры.
                </div>
              </div>

              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Группы</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Привязаны к направлениям, содержат возрастные рамки и вместимость.
                </div>
              </div>

              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Спортсмены</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Создаются внутри клуба и потом получают групповую привязку.
                </div>
              </div>

              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Привязки</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Показывают, какие спортсмены уже находятся в конкретных группах.
                </div>
              </div>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
              <div className="text-xs text-[var(--muted-dark)]">Клуб</div>
              <div className="mt-2 text-lg font-semibold">{clubName}</div>
            </div>

            <div className="rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
              <div className="text-xs text-[var(--muted-dark)]">Доступ</div>
              <div className="mt-2 text-lg font-semibold">{roleLabel}</div>
            </div>
          </div>
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-2">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Направления
              </div>
              <div className="mt-2 text-2xl font-semibold">Список направлений</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {directions.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {directions.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Пока направлений нет.
              </div>
            ) : (
              directions.map((direction) => (
                <div
                  key={direction.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">{direction.name}</div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {direction.branch_name ?? "Филиал не указан"}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      #{direction.id}
                    </span>
                  </div>

                  <p className="mt-3 text-sm leading-6 text-[var(--muted-dark)]">
                    {direction.description || "Описание пока не добавлено."}
                  </p>
                </div>
              ))
            )}
          </div>
        </section>

        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Группы
              </div>
              <div className="mt-2 text-2xl font-semibold">Список групп</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {groups.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {groups.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Пока групп нет.
              </div>
            ) : (
              groups.map((group) => (
                <div
                  key={group.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">{group.name}</div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {group.direction_name ?? "Направление не указано"}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      {group.capacity} мест
                    </span>
                  </div>

                  <div className="mt-3 grid gap-3 md:grid-cols-2">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Возраст
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {group.min_age}–{group.max_age} лет
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Филиал
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {group.branch_name ?? "Не указан"}
                      </div>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </section>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.06fr_0.94fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Спортсмены
              </div>
              <div className="mt-2 text-2xl font-semibold">Карточки спортсменов</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {athletes.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {athletes.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Пока спортсменов нет.
              </div>
            ) : (
              athletes.map((athlete) => (
                <div
                  key={athlete.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">{athlete.full_name}</div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        Дата рождения: {formatDateLabel(athlete.birth_date)}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      #{athlete.id}
                    </span>
                  </div>

                  <p className="mt-3 text-sm leading-6 text-[var(--muted-dark)]">
                    {athlete.notes || "Комментарий пока не добавлен."}
                  </p>
                </div>
              ))
            )}
          </div>
        </section>

        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Привязки
              </div>
              <div className="mt-2 text-2xl font-semibold">Активные назначения</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {assignments.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {assignments.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Активных привязок пока нет.
              </div>
            ) : (
              assignments.map((assignment) => (
                <div
                  key={assignment.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="text-sm font-semibold">
                    {assignment.athlete_full_name ?? "Спортсмен не указан"}
                  </div>

                  <div className="mt-2 rounded-[18px] bg-[#f7faff] px-4 py-3">
                    <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                      Группа
                    </div>
                    <div className="mt-1 text-sm font-medium">
                      {assignment.group_name ?? "Группа не указана"}
                    </div>
                  </div>

                  <div className="mt-3 text-sm text-[var(--muted-dark)]">
                    Начало: {formatDateLabel(assignment.start_date)}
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
