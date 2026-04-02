"use client";

import { FormEvent, useEffect, useState } from "react";

import { PageErrorBanner, PageLoadingScreen } from "@/components/page-state";
import { ProductShell } from "@/components/product-shell";
import { useDashboardUser } from "@/hooks/use-dashboard-user";
import { apiRequest } from "@/lib/api";
import type {
  BranchCreatePayload,
  BranchItem,
  HallCreatePayload,
  HallItem,
} from "@/lib/organization";

function formatDate(dateString?: string | null) {
  if (!dateString) {
    return "—";
  }

  return new Date(dateString).toLocaleDateString("ru-RU", {
    day: "2-digit",
    month: "long",
    year: "numeric",
  });
}

export default function DashboardOrganizationPage() {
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
  const [pageError, setPageError] = useState("");
  const [isPageLoading, setIsPageLoading] = useState(true);

  const [isCreatingBranch, setIsCreatingBranch] = useState(false);
  const [isCreatingHall, setIsCreatingHall] = useState(false);

  const [branchForm, setBranchForm] = useState({
    name: "",
    address: "",
    working_hours: "",
    contact_phone: "",
  });

  const [hallForm, setHallForm] = useState({
    branch_id: "",
    name: "",
    capacity: "",
    description: "",
  });

  const canManageOrganization =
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
        const [branchesResponse, hallsResponse] = await Promise.all([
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
        ]);

        setBranches(branchesResponse);
        setHalls(hallsResponse);

        if (branchesResponse.length > 0) {
          setHallForm((current) => ({
            ...current,
            branch_id: current.branch_id || String(branchesResponse[0].id),
          }));
        }
      } catch (loadError) {
        if (loadError instanceof Error) {
          setPageError(loadError.message);
        } else {
          setPageError("Не удалось загрузить филиалы и залы");
        }
      } finally {
        setIsPageLoading(false);
      }
    }

    void loadPage();
  }, [accessToken, isAuthLoading, primaryMembership]);

  async function handleCreateBranch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !primaryMembership || !canManageOrganization) {
      setPageError("Недостаточно прав для создания филиала");
      return;
    }

    setPageError("");
    setIsCreatingBranch(true);

    try {
      const payload: BranchCreatePayload = {
        club_id: primaryMembership.club_id,
        name: branchForm.name.trim(),
        address: branchForm.address.trim(),
        working_hours: branchForm.working_hours.trim() || null,
        contact_phone: branchForm.contact_phone.trim() || null,
      };

      const createdBranch = await apiRequest<BranchItem>("/management/branches", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify(payload),
      });

      setBranches((current) => [createdBranch, ...current]);
      setHallForm((current) => ({
        ...current,
        branch_id: current.branch_id || String(createdBranch.id),
      }));
      setBranchForm({
        name: "",
        address: "",
        working_hours: "",
        contact_phone: "",
      });
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать филиал");
      }
    } finally {
      setIsCreatingBranch(false);
    }
  }

  async function handleCreateHall(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !canManageOrganization) {
      setPageError("Недостаточно прав для создания зала");
      return;
    }

    setPageError("");
    setIsCreatingHall(true);

    try {
      const payload: HallCreatePayload = {
        branch_id: Number(hallForm.branch_id),
        name: hallForm.name.trim(),
        capacity: hallForm.capacity ? Number(hallForm.capacity) : null,
        description: hallForm.description.trim() || null,
      };

      const createdHall = await apiRequest<HallItem>("/management/halls", {
        method: "POST",
        token: accessToken,
        body: JSON.stringify(payload),
      });

      setHalls((current) => [createdHall, ...current]);
      setHallForm((current) => ({
        ...current,
        name: "",
        capacity: "",
        description: "",
      }));
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать зал");
      }
    } finally {
      setIsCreatingHall(false);
    }
  }

  if (isAuthLoading || isPageLoading) {
    return <PageLoadingScreen message="Загружаем организацию..." />;
  }

  if (!user || !primaryMembership) {
    return null;
  }

  return (
    <ProductShell
      userName={user.full_name}
      clubName={clubName}
      roleLabel={roleLabel}
      pageEyebrow="Организация"
      pageTitle="Филиалы и залы клуба"
      pageDescription="Базовый организационный слой продукта: филиалы, залы и первичная структура, на которой дальше строятся академия и расписание."
      stats={[
        { label: "Филиалы", value: String(branches.length) },
        { label: "Залы", value: String(halls.length) },
        { label: "Твоя роль", value: roleLabel },
      ]}
      onLogout={handleLogout}
    >
      <PageErrorBanner message={pageError} />

      {canManageOrganization ? (
        <section className="grid gap-4 xl:grid-cols-2">
          <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              Создание филиала
            </div>
            <div className="mt-2 text-2xl font-semibold">Новый филиал</div>

            <form onSubmit={handleCreateBranch} className="mt-5 space-y-4">
              <div>
                <label className="mb-2 block text-sm font-medium">Название филиала</label>
                <input
                  value={branchForm.name}
                  onChange={(event) =>
                    setBranchForm((current) => ({
                      ...current,
                      name: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="Центральный филиал"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Адрес</label>
                <input
                  value={branchForm.address}
                  onChange={(event) =>
                    setBranchForm((current) => ({
                      ...current,
                      address: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="Москва, ул. Пушкина, д. 10"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Часы работы</label>
                <input
                  value={branchForm.working_hours}
                  onChange={(event) =>
                    setBranchForm((current) => ({
                      ...current,
                      working_hours: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="09:00 - 21:00"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Контактный телефон</label>
                <input
                  value={branchForm.contact_phone}
                  onChange={(event) =>
                    setBranchForm((current) => ({
                      ...current,
                      contact_phone: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="+7 999 111 22 33"
                />
              </div>

              <button
                type="submit"
                disabled={isCreatingBranch}
                className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
              >
                {isCreatingBranch ? "Создаём..." : "Создать филиал"}
              </button>
            </form>
          </section>

          <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              Создание зала
            </div>
            <div className="mt-2 text-2xl font-semibold">Новый зал</div>

            <form onSubmit={handleCreateHall} className="mt-5 space-y-4">
              <div>
                <label className="mb-2 block text-sm font-medium">Филиал</label>
                <select
                  value={hallForm.branch_id}
                  onChange={(event) =>
                    setHallForm((current) => ({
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
                <label className="mb-2 block text-sm font-medium">Название зала</label>
                <input
                  value={hallForm.name}
                  onChange={(event) =>
                    setHallForm((current) => ({
                      ...current,
                      name: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="Зал А"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Вместимость</label>
                <input
                  type="number"
                  min="1"
                  value={hallForm.capacity}
                  onChange={(event) =>
                    setHallForm((current) => ({
                      ...current,
                      capacity: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="20"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Описание</label>
                <textarea
                  value={hallForm.description}
                  onChange={(event) =>
                    setHallForm((current) => ({
                      ...current,
                      description: event.target.value,
                    }))
                  }
                  className="min-h-28 w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="Короткое описание зала"
                />
              </div>

              <button
                type="submit"
                disabled={isCreatingHall || branches.length === 0}
                className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
              >
                {isCreatingHall ? "Создаём..." : "Создать зал"}
              </button>
            </form>
          </section>
        </section>
      ) : (
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-6 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
          <div className="text-sm font-semibold">Режим просмотра</div>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-[var(--muted-dark)]">
            Тренер может просматривать организационную структуру, но создание филиалов
            и залов доступно только владельцу клуба и администратору.
          </p>
        </section>
      )}

      <section className="grid gap-4 xl:grid-cols-[1.02fr_0.98fr]">
        <div className="grid-surface-dark rounded-[32px] bg-gradient-to-br from-[#2f6bff] via-[#5b8dff] to-[#dce8ff] p-5 text-white shadow-[0_24px_60px_rgba(47,107,255,0.22)] md:p-6">
          <div className="flex items-center justify-between">
            <div className="text-lg font-semibold">Организационная структура</div>
            <div className="rounded-full bg-white/18 px-3 py-1 text-xs font-medium text-white">
              Живые данные
            </div>
          </div>

          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <div className="rounded-[22px] bg-white/14 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Филиалы</div>
              <div className="mt-2 text-2xl font-semibold">{branches.length}</div>
            </div>

            <div className="rounded-[22px] bg-white/14 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Залы</div>
              <div className="mt-2 text-2xl font-semibold">{halls.length}</div>
            </div>

            <div className="rounded-[22px] bg-white/14 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Текущая роль</div>
              <div className="mt-2 text-lg font-semibold">{roleLabel}</div>
            </div>
          </div>

          <p className="mt-5 max-w-2xl text-sm leading-7 text-white/82">
            Это фундамент для остального продукта: филиалы влияют на направления,
            группы, расписание, залы и дополнительные тренировки.
          </p>
        </div>

        <div className="grid gap-4">
          <div className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              Что внутри модуля
            </div>

            <div className="mt-4 grid gap-3 md:grid-cols-2">
              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Филиалы</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Адреса, контакты и базовая операционная структура клуба.
                </div>
              </div>

              <div className="rounded-[22px] bg-[#f7faff] px-4 py-4">
                <div className="text-sm font-semibold">Залы</div>
                <div className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                  Конкретные тренировочные пространства внутри филиалов.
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
                Филиалы
              </div>
              <div className="mt-2 text-2xl font-semibold">Список филиалов</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {branches.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {branches.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Пока филиалов нет.
              </div>
            ) : (
              branches.map((branch) => (
                <div
                  key={branch.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">{branch.name}</div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {branch.address}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      #{branch.id}
                    </span>
                  </div>

                  <div className="mt-3 grid gap-3 md:grid-cols-2">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Часы работы
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {branch.working_hours ?? "Не указаны"}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Телефон
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {branch.contact_phone ?? "Не указан"}
                      </div>
                    </div>
                  </div>

                  <div className="mt-3 text-sm text-[var(--muted-dark)]">
                    Создан: {formatDate(branch.created_at)}
                  </div>
                </div>
              ))
            )}
          </div>
        </section>

        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Залы
              </div>
              <div className="mt-2 text-2xl font-semibold">Список залов</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {halls.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {halls.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Пока залов нет.
              </div>
            ) : (
              halls.map((hall) => (
                <div
                  key={hall.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">{hall.name}</div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {hall.branch_name ?? "Филиал не указан"}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      #{hall.id}
                    </span>
                  </div>

                  <div className="mt-3 grid gap-3 md:grid-cols-2">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Вместимость
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {hall.capacity ?? "Не указана"}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Клуб
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {hall.club_name ?? clubName}
                      </div>
                    </div>
                  </div>

                  <p className="mt-3 text-sm leading-6 text-[var(--muted-dark)]">
                    {hall.description || "Описание пока не добавлено."}
                  </p>
                </div>
              ))
            )}
          </div>
        </section>
      </section>
    </ProductShell>
  );
}
