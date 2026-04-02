"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { PageErrorBanner, PageLoadingScreen } from "@/components/page-state";
import { ProductShell } from "@/components/product-shell";
import { useDashboardUser } from "@/hooks/use-dashboard-user";
import { apiRequest } from "@/lib/api";
import type { AthleteItem } from "@/lib/academy";
import type {
  ExtraTrainingBookingCancelPayload,
  ExtraTrainingBookingCreatePayload,
  ExtraTrainingBookingItem,
  ExtraTrainingBookingStatusUpdatePayload,
  ExtraTrainingFormatValue,
  ExtraTrainingSlotCreatePayload,
  ExtraTrainingSlotItem,
} from "@/lib/extra-training";
import type { HallItem } from "@/lib/organization";
import type { StaffMembershipItem } from "@/lib/staff";

function formatSlotFormat(value?: string) {
  if (!value) {
    return "Неизвестно";
  }

  if (value === "individual") {
    return "Индивидуальная";
  }

  if (value === "group") {
    return "Групповая";
  }

  return value;
}

function formatSlotStatus(value?: string) {
  if (!value) {
    return "Неизвестно";
  }

  if (value === "open") {
    return "Открыт";
  }

  if (value === "canceled") {
    return "Отменён";
  }

  if (value === "completed") {
    return "Завершён";
  }

  return value;
}

function formatBookingStatus(value?: string) {
  if (!value) {
    return "Неизвестно";
  }

  if (value === "booked") {
    return "Записан";
  }

  if (value === "canceled") {
    return "Отменён";
  }

  if (value === "attended") {
    return "Посетил";
  }

  if (value === "no_show") {
    return "Не пришёл";
  }

  return value;
}

function formatDateTime(value?: string | null) {
  if (!value) {
    return "—";
  }

  return new Date(value).toLocaleString("ru-RU", {
    day: "2-digit",
    month: "long",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function formatOnlyTime(value?: string | null) {
  if (!value) {
    return "—";
  }

  return new Date(value).toLocaleTimeString("ru-RU", {
    hour: "2-digit",
    minute: "2-digit",
  });
}

function toApiDateTime(value: string) {
  return value.length === 16 ? `${value}:00` : value;
}

export default function DashboardExtraTrainingPage() {
  const {
    accessToken,
    user,
    primaryMembership,
    clubName,
    roleLabel,
    isLoading: isAuthLoading,
    handleLogout,
  } = useDashboardUser();

  const [slots, setSlots] = useState<ExtraTrainingSlotItem[]>([]);
  const [bookings, setBookings] = useState<ExtraTrainingBookingItem[]>([]);
  const [halls, setHalls] = useState<HallItem[]>([]);
  const [coachMemberships, setCoachMemberships] = useState<StaffMembershipItem[]>(
    [],
  );
  const [athletes, setAthletes] = useState<AthleteItem[]>([]);
  const [pageError, setPageError] = useState("");
  const [isPageLoading, setIsPageLoading] = useState(true);
  const [isCreatingSlot, setIsCreatingSlot] = useState(false);
  const [isCreatingBooking, setIsCreatingBooking] = useState(false);
  const [actionBookingId, setActionBookingId] = useState<number | null>(null);
  const [actionSlotId, setActionSlotId] = useState<number | null>(null);

  const [slotForm, setSlotForm] = useState({
    coach_staff_membership_id: "",
    hall_id: "",
    start_at: "",
    end_at: "",
    format: "individual" as ExtraTrainingFormatValue,
    capacity: "1",
    activity_name: "Дополнительная тренировка",
    description: "",
    price_amount: "",
    currency: "RUB",
  });

  const [bookingForm, setBookingForm] = useState({
    extra_training_slot_id: "",
    athlete_id: "",
    notes: "",
  });

  const canChooseCoach =
    primaryMembership?.role === "owner" || primaryMembership?.role === "admin";

  const canSubmitSlot =
    halls.length > 0 && (!canChooseCoach || coachMemberships.length > 0);

  useEffect(() => {
    if (isAuthLoading) {
      return;
    }

    if (!accessToken || !primaryMembership) {
      return;
    }

    async function loadPage() {
      try {
        const shouldLoadCoaches =
          primaryMembership.role === "owner" || primaryMembership.role === "admin";

        const [
          slotsResponse,
          bookingsResponse,
          hallsResponse,
          coachMembershipsResponse,
          athletesResponse,
        ] = await Promise.all([
          apiRequest<ExtraTrainingSlotItem[]>(
            "/extra-training/slots?future_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
          apiRequest<ExtraTrainingBookingItem[]>("/extra-training/bookings", {
            method: "GET",
            token: accessToken,
          }),
          apiRequest<HallItem[]>("/management/halls?active_only=true", {
            method: "GET",
            token: accessToken,
          }),
          shouldLoadCoaches
            ? apiRequest<StaffMembershipItem[]>(
                `/management/staff-memberships?club_id=${primaryMembership.club_id}&role=coach&active_only=true`,
                {
                  method: "GET",
                  token: accessToken,
                },
              )
            : Promise.resolve([] as StaffMembershipItem[]),
          apiRequest<AthleteItem[]>(
            `/management/athletes?club_id=${primaryMembership.club_id}&active_only=true`,
            {
              method: "GET",
              token: accessToken,
            },
          ),
        ]);

        setSlots(slotsResponse);
        setBookings(bookingsResponse);
        setHalls(hallsResponse);
        setCoachMemberships(coachMembershipsResponse);
        setAthletes(athletesResponse);

        const defaultCoachId =
          primaryMembership.role === "coach"
            ? String(primaryMembership.id)
            : coachMembershipsResponse[0]
              ? String(coachMembershipsResponse[0].id)
              : "";

        const defaultBookableSlot =
          slotsResponse.find((item) => item.is_bookable) ?? slotsResponse[0];

        setSlotForm((current) => ({
          ...current,
          coach_staff_membership_id:
            current.coach_staff_membership_id || defaultCoachId,
          hall_id:
            current.hall_id ||
            (hallsResponse[0] ? String(hallsResponse[0].id) : ""),
        }));

        setBookingForm((current) => ({
          ...current,
          extra_training_slot_id:
            current.extra_training_slot_id ||
            (defaultBookableSlot ? String(defaultBookableSlot.id) : ""),
          athlete_id:
            current.athlete_id ||
            (athletesResponse[0] ? String(athletesResponse[0].id) : ""),
        }));
      } catch (loadError) {
        if (loadError instanceof Error) {
          setPageError(loadError.message);
        } else {
          setPageError("Не удалось загрузить дополнительные тренировки");
        }
      } finally {
        setIsPageLoading(false);
      }
    }

    void loadPage();
  }, [accessToken, isAuthLoading, primaryMembership]);

  const activeSlots = useMemo(
    () => slots.filter((item) => item.status === "open" && item.is_active),
    [slots],
  );

  const availableSlots = useMemo(
    () => slots.filter((item) => item.available_places > 0 && item.is_bookable),
    [slots],
  );

  const activeBookings = useMemo(
    () => bookings.filter((item) => item.is_active),
    [bookings],
  );

  const recentBookings = useMemo(() => bookings.slice(0, 6), [bookings]);
  const nextSlots = useMemo(() => slots.slice(0, 6), [slots]);

  const selectedBookingSlot = useMemo(
    () =>
      slots.find((item) => item.id === Number(bookingForm.extra_training_slot_id)) ??
      null,
    [slots, bookingForm.extra_training_slot_id],
  );

  function syncSlotCounters(
    previousBooking: ExtraTrainingBookingItem,
    updatedBooking: ExtraTrainingBookingItem,
  ) {
    const wasBooked = previousBooking.status === "booked";
    const isBookedNow = updatedBooking.status === "booked";

    if (wasBooked === isBookedNow) {
      return;
    }

    setSlots((current) =>
      current.map((slot) => {
        if (slot.id !== updatedBooking.extra_training_slot_id) {
          return slot;
        }

        const nextBookedPlaces = isBookedNow
          ? slot.booked_places + 1
          : Math.max(slot.booked_places - 1, 0);

        const nextAvailablePlaces = Math.max(slot.capacity - nextBookedPlaces, 0);

        return {
          ...slot,
          booked_places: nextBookedPlaces,
          available_places: nextAvailablePlaces,
          is_bookable:
            slot.is_active && slot.status === "open" && nextAvailablePlaces > 0,
        };
      }),
    );
  }

  async function handleCreateSlot(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !primaryMembership) {
      setPageError("Нет доступа к созданию слота");
      return;
    }

    setPageError("");
    setIsCreatingSlot(true);

    try {
      const payload: ExtraTrainingSlotCreatePayload = {
        coach_staff_membership_id:
          primaryMembership.role === "coach"
            ? primaryMembership.id
            : Number(slotForm.coach_staff_membership_id),
        hall_id: Number(slotForm.hall_id),
        start_at: toApiDateTime(slotForm.start_at),
        end_at: toApiDateTime(slotForm.end_at),
        format: slotForm.format,
        capacity: slotForm.format === "individual" ? 1 : Number(slotForm.capacity),
        activity_name: slotForm.activity_name.trim(),
        description: slotForm.description.trim() || null,
        price_amount: slotForm.price_amount.trim() || null,
        currency: slotForm.currency.trim().toUpperCase(),
      };

      const createdSlot = await apiRequest<ExtraTrainingSlotItem>(
        "/extra-training/slots",
        {
          method: "POST",
          token: accessToken,
          body: JSON.stringify(payload),
        },
      );

      setSlots((current) => [createdSlot, ...current]);
      setBookingForm((current) => ({
        ...current,
        extra_training_slot_id:
          current.extra_training_slot_id || String(createdSlot.id),
      }));
      setSlotForm((current) => ({
        ...current,
        start_at: "",
        end_at: "",
        format: "individual",
        capacity: "1",
        activity_name: "Дополнительная тренировка",
        description: "",
        price_amount: "",
        currency: "RUB",
      }));
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось создать слот");
      }
    } finally {
      setIsCreatingSlot(false);
    }
  }

  async function handleCreateBooking(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !primaryMembership) {
      setPageError("Нет доступа к созданию записи");
      return;
    }

    setPageError("");
    setIsCreatingBooking(true);

    try {
      const payload: ExtraTrainingBookingCreatePayload = {
        extra_training_slot_id: Number(bookingForm.extra_training_slot_id),
        athlete_id: Number(bookingForm.athlete_id),
        booked_by_staff_membership_id: primaryMembership.id,
        notes: bookingForm.notes.trim() || null,
      };

      const createdBooking = await apiRequest<ExtraTrainingBookingItem>(
        "/extra-training/bookings",
        {
          method: "POST",
          token: accessToken,
          body: JSON.stringify(payload),
        },
      );

      setBookings((current) => [createdBooking, ...current]);
      setSlots((current) =>
        current.map((slot) => {
          if (slot.id !== createdBooking.extra_training_slot_id) {
            return slot;
          }

          const nextAvailablePlaces = Math.max(slot.available_places - 1, 0);

          return {
            ...slot,
            booked_places: slot.booked_places + 1,
            available_places: nextAvailablePlaces,
            is_bookable:
              slot.is_active && slot.status === "open" && nextAvailablePlaces > 0,
          };
        }),
      );
      setBookingForm((current) => ({
        ...current,
        notes: "",
      }));
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось записать спортсмена на слот");
      }
    } finally {
      setIsCreatingBooking(false);
    }
  }

  async function handleCancelBooking(booking: ExtraTrainingBookingItem) {
    if (!accessToken) {
      setPageError("Нет доступа к отмене записи");
      return;
    }

    setPageError("");
    setActionBookingId(booking.id);

    try {
      const updatedBooking = await apiRequest<ExtraTrainingBookingItem>(
        `/extra-training/bookings/${booking.id}/cancel`,
        {
          method: "PATCH",
          token: accessToken,
          body: JSON.stringify({
            cancellation_reason: "Отменено сотрудником из панели управления",
          } satisfies ExtraTrainingBookingCancelPayload),
        },
      );

      setBookings((current) =>
        current.map((item) => (item.id === booking.id ? updatedBooking : item)),
      );
      syncSlotCounters(booking, updatedBooking);
    } catch (actionError) {
      if (actionError instanceof Error) {
        setPageError(actionError.message);
      } else {
        setPageError("Не удалось отменить запись");
      }
    } finally {
      setActionBookingId(null);
    }
  }

  async function handleUpdateBookingStatus(
    booking: ExtraTrainingBookingItem,
    status: "attended" | "no_show",
  ) {
    if (!accessToken) {
      setPageError("Нет доступа к обновлению статуса");
      return;
    }

    setPageError("");
    setActionBookingId(booking.id);

    try {
      const updatedBooking = await apiRequest<ExtraTrainingBookingItem>(
        `/extra-training/bookings/${booking.id}/status`,
        {
          method: "PATCH",
          token: accessToken,
          body: JSON.stringify({
            status,
          } satisfies ExtraTrainingBookingStatusUpdatePayload),
        },
      );

      setBookings((current) =>
        current.map((item) => (item.id === booking.id ? updatedBooking : item)),
      );
      syncSlotCounters(booking, updatedBooking);
    } catch (actionError) {
      if (actionError instanceof Error) {
        setPageError(actionError.message);
      } else {
        setPageError("Не удалось обновить статус записи");
      }
    } finally {
      setActionBookingId(null);
    }
  }

  async function handleUpdateSlotStatus(
      slot: ExtraTrainingSlotItem,
      status: "completed" | "canceled",
    ) {
      if (!accessToken) {
        setPageError("Нет доступа к обновлению слота");
        return;
      }

      setPageError("");
      setActionSlotId(slot.id);

      try {
        const updatedSlot = await apiRequest<ExtraTrainingSlotItem>(
          `/extra-training/slots/${slot.id}/status`,
          {
            method: "PATCH",
            token: accessToken,
            body: JSON.stringify({ status }),
          },
        );

        setSlots((current) =>
          current.map((item) => (item.id === slot.id ? updatedSlot : item)),
        );

        setBookingForm((current) =>
          current.extra_training_slot_id === String(slot.id) && !updatedSlot.is_bookable
            ? { ...current, extra_training_slot_id: "" }
            : current,
        );
      } catch (actionError) {
        if (actionError instanceof Error) {
          setPageError(actionError.message);
        } else {
          setPageError("Не удалось обновить статус слота");
        }
      } finally {
        setActionSlotId(null);
      }
    }


  if (isAuthLoading || isPageLoading) {
    return <PageLoadingScreen message="Загружаем доп. тренировки..." />;
  }

  if (!user || !primaryMembership) {
    return null;
  }

  return (
    <ProductShell
      userName={user.full_name}
      clubName={clubName}
      roleLabel={roleLabel}
      pageEyebrow="Дополнительные тренировки"
      pageTitle="Слоты и записи на доп. тренировки"
      pageDescription="Отдельная зона продукта для индивидуальных и групповых дополнительных тренировок: слоты, загрузка, доступные места и записи спортсменов."
      stats={[
        { label: "Слоты", value: String(slots.length) },
        { label: "Активные записи", value: String(activeBookings.length) },
        { label: "Доступные слоты", value: String(availableSlots.length) },
      ]}
      onLogout={handleLogout}
    >
      <PageErrorBanner message={pageError} />

      <section className="grid items-start gap-4 xl:grid-cols-[1.02fr_0.98fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
            Создание слота
          </div>
          <div className="mt-2 text-2xl font-semibold">Новая доп. тренировка</div>

          <form onSubmit={handleCreateSlot} className="mt-5 space-y-4">
            {canChooseCoach ? (
              <div>
                <label className="mb-2 block text-sm font-medium">Тренер</label>
                <select
                  value={slotForm.coach_staff_membership_id}
                  onChange={(event) =>
                    setSlotForm((current) => ({
                      ...current,
                      coach_staff_membership_id: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  required
                >
                  <option value="">Выбери тренера</option>
                  {coachMemberships.map((coach) => (
                    <option key={coach.id} value={coach.id}>
                      {coach.user_full_name ?? coach.user_email ?? `Тренер #${coach.id}`}
                    </option>
                  ))}
                </select>
              </div>
            ) : (
              <div className="rounded-[20px] bg-[#f7faff] px-4 py-4 text-sm">
                Слот будет создан от твоего профиля тренера.
              </div>
            )}

            <div>
              <label className="mb-2 block text-sm font-medium">Зал</label>
              <select
                value={slotForm.hall_id}
                onChange={(event) =>
                  setSlotForm((current) => ({
                    ...current,
                    hall_id: event.target.value,
                  }))
                }
                className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                required
              >
                <option value="">Выбери зал</option>
                {halls.map((hall) => (
                  <option key={hall.id} value={hall.id}>
                    {hall.name} {hall.branch_name ? `· ${hall.branch_name}` : ""}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-medium">Начало</label>
                <input
                  type="datetime-local"
                  value={slotForm.start_at}
                  onChange={(event) =>
                    setSlotForm((current) => ({
                      ...current,
                      start_at: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  required
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Окончание</label>
                <input
                  type="datetime-local"
                  value={slotForm.end_at}
                  onChange={(event) =>
                    setSlotForm((current) => ({
                      ...current,
                      end_at: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  required
                />
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-medium">Формат</label>
                <select
                  value={slotForm.format}
                  onChange={(event) =>
                    setSlotForm((current) => ({
                      ...current,
                      format: event.target.value as ExtraTrainingFormatValue,
                      capacity:
                        event.target.value === "individual" ? "1" : current.capacity,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                >
                  <option value="individual">Индивидуальная</option>
                  <option value="group">Групповая</option>
                </select>
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Вместимость</label>
                <input
                  type="number"
                  min="1"
                  value={slotForm.capacity}
                  disabled={slotForm.format === "individual"}
                  onChange={(event) =>
                    setSlotForm((current) => ({
                      ...current,
                      capacity: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white disabled:opacity-70"
                  required
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">
                Название активности
              </label>
              <input
                value={slotForm.activity_name}
                onChange={(event) =>
                  setSlotForm((current) => ({
                    ...current,
                    activity_name: event.target.value,
                  }))
                }
                className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                required
              />
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <label className="mb-2 block text-sm font-medium">Цена</label>
                <input
                  value={slotForm.price_amount}
                  onChange={(event) =>
                    setSlotForm((current) => ({
                      ...current,
                      price_amount: event.target.value,
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="1500"
                />
              </div>

              <div>
                <label className="mb-2 block text-sm font-medium">Валюта</label>
                <input
                  value={slotForm.currency}
                  onChange={(event) =>
                    setSlotForm((current) => ({
                      ...current,
                      currency: event.target.value.toUpperCase(),
                    }))
                  }
                  className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                  placeholder="RUB"
                  maxLength={3}
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">Описание</label>
              <textarea
                value={slotForm.description}
                onChange={(event) =>
                  setSlotForm((current) => ({
                    ...current,
                    description: event.target.value,
                  }))
                }
                className="min-h-28 w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                placeholder="Комментарий к слоту"
              />
            </div>

            <button
              type="submit"
              disabled={isCreatingSlot || !canSubmitSlot}
              className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
            >
              {isCreatingSlot ? "Создаём..." : "Создать слот"}
            </button>
          </form>
        </section>

        <section className="grid-surface-dark rounded-[32px] bg-gradient-to-br from-[#0c1631] via-[#1744a6] to-[#7ba7ff] p-5 text-white shadow-[0_24px_60px_rgba(23,68,166,0.24)] md:p-6">
          <div className="text-xs uppercase tracking-[0.16em] text-white/72">
            Правила создания
          </div>

          <div className="mt-5 grid gap-3">
            <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Тренер</div>
              <div className="mt-2 text-sm font-semibold">
                {canChooseCoach
                  ? "Owner/Admin выбирает тренера из сотрудников"
                  : "Coach создаёт слот от своего профиля"}
              </div>
            </div>

            <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Формат</div>
              <div className="mt-2 text-sm font-semibold">
                Индивидуальная тренировка всегда создаётся с capacity = 1
              </div>
            </div>

            <div className="rounded-[22px] bg-white/12 px-4 py-4 backdrop-blur">
              <div className="text-xs text-white/72">Что нужно до старта</div>
              <div className="mt-2 text-sm font-semibold">
                {halls.length === 0
                  ? "Сначала нужен хотя бы один зал"
                  : canChooseCoach && coachMemberships.length === 0
                    ? "Сначала нужен хотя бы один тренер в сотрудниках"
                    : "Все данные для создания слота готовы"}
              </div>
            </div>
          </div>
        </section>
      </section>

      <section className="grid items-start gap-4 xl:grid-cols-[0.96fr_1.04fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
            Запись спортсмена
          </div>
          <div className="mt-2 text-2xl font-semibold">Добавить запись на слот</div>

          <form onSubmit={handleCreateBooking} className="mt-5 space-y-4">
            <div>
              <label className="mb-2 block text-sm font-medium">Слот</label>
              <select
                value={bookingForm.extra_training_slot_id}
                onChange={(event) =>
                  setBookingForm((current) => ({
                    ...current,
                    extra_training_slot_id: event.target.value,
                  }))
                }
                className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                required
              >
                <option value="">Выбери слот</option>
                {availableSlots.map((slot) => (
                  <option key={slot.id} value={slot.id}>
                    {slot.activity_name} · {formatDateTime(slot.start_at)} ·{" "}
                    {slot.available_places} мест
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium">Спортсмен</label>
              <select
                value={bookingForm.athlete_id}
                onChange={(event) =>
                  setBookingForm((current) => ({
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
              <label className="mb-2 block text-sm font-medium">Комментарий</label>
              <textarea
                value={bookingForm.notes}
                onChange={(event) =>
                  setBookingForm((current) => ({
                    ...current,
                    notes: event.target.value,
                  }))
                }
                className="min-h-28 w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                placeholder="Заметка к записи"
              />
            </div>

            <button
              type="submit"
              disabled={
                isCreatingBooking || athletes.length === 0 || availableSlots.length === 0
              }
              className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
            >
              {isCreatingBooking ? "Создаём запись..." : "Записать спортсмена"}
            </button>
          </form>
        </section>

        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Выбранный слот
              </div>
              <div className="mt-2 text-2xl font-semibold">
                Быстрая проверка перед записью
              </div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {availableSlots.length} доступно
            </div>
          </div>

          {selectedBookingSlot ? (
            <div className="mt-5 space-y-4">
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4">
                <div className="text-sm font-semibold">
                  {selectedBookingSlot.activity_name}
                </div>
                <div className="mt-2 text-sm text-[var(--muted-dark)]">
                  {selectedBookingSlot.branch_name ?? "Филиал не указан"} ·{" "}
                  {selectedBookingSlot.hall_name ?? "Зал не указан"}
                </div>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Дата и время
                  </div>
                  <div className="mt-1 text-sm font-medium">
                    {formatDateTime(selectedBookingSlot.start_at)}
                  </div>
                </div>

                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Формат
                  </div>
                  <div className="mt-1 text-sm font-medium">
                    {formatSlotFormat(selectedBookingSlot.format)}
                  </div>
                </div>

                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Тренер
                  </div>
                  <div className="mt-1 text-sm font-medium">
                    {selectedBookingSlot.coach_full_name ?? "Не указан"}
                  </div>
                </div>

                <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                  <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                    Свободные места
                  </div>
                  <div className="mt-1 text-sm font-medium">
                    {selectedBookingSlot.available_places}
                  </div>
                </div>
              </div>
            </div>
          ) : (
            <div className="mt-5 rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
              Доступных слотов для записи пока нет.
            </div>
          )}
        </section>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.02fr_0.98fr]">
        <div className="grid-surface-dark rounded-[32px] bg-gradient-to-br from-[#2f6bff] via-[#5b8dff] to-[#dce8ff] p-5 text-white shadow-[0_24px_60px_rgba(47,107,255,0.22)] md:p-6">
          <div className="flex items-center justify-between">
            <div className="text-lg font-semibold">Открытые слоты</div>
            <div className="rounded-full bg-white/18 px-3 py-1 text-xs font-medium text-white">
              Живой обзор
            </div>
          </div>

          <div className="mt-4 space-y-3">
            {activeSlots.length === 0 ? (
              <div className="rounded-[22px] bg-white/14 px-4 py-4 text-sm text-white/82 backdrop-blur">
                Сейчас открытых слотов нет.
              </div>
            ) : (
              activeSlots.slice(0, 4).map((slot) => (
                <div
                  key={slot.id}
                  className="flex items-center justify-between rounded-[22px] bg-white/14 px-4 py-4 backdrop-blur"
                >
                  <div>
                    <div className="text-sm font-semibold">{slot.activity_name}</div>
                    <div className="mt-1 text-xs text-white/76">
                      {slot.coach_full_name ?? "Тренер не указан"} ·{" "}
                      {slot.hall_name ?? "Зал не указан"}
                    </div>
                  </div>

                  <div className="rounded-full bg-white/18 px-3 py-1 text-xs font-medium text-white">
                    {slot.available_places} мест
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          <div className="grid-surface-light rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Открытые слоты</div>
            <div className="mt-2 text-2xl font-semibold text-[var(--text-dark)]">
              {activeSlots.length}
            </div>
          </div>

          <div className="grid-surface-light rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Доступно для записи</div>
            <div className="mt-2 text-2xl font-semibold text-[var(--text-dark)]">
              {availableSlots.length}
            </div>
          </div>

          <div className="grid-surface-light rounded-[28px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Всего записей</div>
            <div className="mt-2 text-2xl font-semibold text-[var(--text-dark)]">
              {bookings.length}
            </div>
          </div>
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-[1.02fr_0.98fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                Ближайшие слоты
              </div>
              <div className="mt-2 text-2xl font-semibold">
                Расписание доп. тренировок
              </div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {slots.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {nextSlots.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Список слотов пока пуст.
              </div>
            ) : (
              nextSlots.map((slot) => (
                <div
                  key={slot.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">{slot.activity_name}</div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {slot.branch_name ?? "Филиал не указан"} · {slot.hall_name ?? "Зал не указан"}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      {formatSlotStatus(slot.status)}
                    </span>
                  </div>

                  <div className="mt-3 grid gap-3 md:grid-cols-2">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Дата и время
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {formatDateTime(slot.start_at)}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Формат
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {formatSlotFormat(slot.format)}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Тренер
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {slot.coach_full_name ?? "Не указан"}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Заполненность
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {slot.booked_places} / {slot.capacity}
                      </div>
                    </div>
                  </div>

                  <p className="mt-3 text-sm leading-6 text-[var(--muted-dark)]">
                    {slot.description || "Описание пока не добавлено."}
                  </p>

                  {slot.status === "open" ? (
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button
                        onClick={() => void handleUpdateSlotStatus(slot, "completed")}
                        disabled={actionSlotId === slot.id}
                        className="rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold text-[var(--accent)] transition hover:bg-[#dfeaff] disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        {actionSlotId === slot.id ? "Обновляем..." : "Завершить слот"}
                      </button>

                      <button
                        onClick={() => void handleUpdateSlotStatus(slot, "canceled")}
                        disabled={actionSlotId === slot.id}
                        className="rounded-full border border-red-100 bg-red-50 px-4 py-2 text-xs font-semibold text-red-600 transition hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        Отменить слот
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
                Последние записи
              </div>
              <div className="mt-2 text-2xl font-semibold">Журнал бронирований</div>
            </div>

            <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              {bookings.length}
            </div>
          </div>

          <div className="mt-5 space-y-4">
            {recentBookings.length === 0 ? (
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] px-4 py-6 text-sm text-[var(--muted-dark)]">
                Записей на доп. тренировки пока нет.
              </div>
            ) : (
              recentBookings.map((booking) => (
                <div
                  key={booking.id}
                  className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <div className="text-sm font-semibold">
                        {booking.athlete_full_name ?? "Спортсмен не указан"}
                      </div>
                      <div className="mt-1 text-sm text-[var(--muted-dark)]">
                        {booking.slot_activity_name ?? "Слот не указан"}
                      </div>
                    </div>

                    <span className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                      {formatBookingStatus(booking.status)}
                    </span>
                  </div>

                  <div className="mt-3 grid gap-3 md:grid-cols-2">
                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Время слота
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {formatOnlyTime(booking.slot_start_at)} -{" "}
                        {formatOnlyTime(booking.slot_end_at)}
                      </div>
                    </div>

                    <div className="rounded-[18px] bg-[#f7faff] px-4 py-3">
                      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
                        Кто создал
                      </div>
                      <div className="mt-1 text-sm font-medium">
                        {booking.booked_by_staff_full_name ??
                          booking.booked_by_parent_full_name ??
                          "Не указано"}
                      </div>
                    </div>
                  </div>

                  <p className="mt-3 text-sm leading-6 text-[var(--muted-dark)]">
                    {booking.notes || booking.cancellation_reason || "Комментарий отсутствует."}
                  </p>

                  {booking.status === "booked" ? (
                    <div className="mt-4 flex flex-wrap gap-2">
                      <button
                        onClick={() => void handleUpdateBookingStatus(booking, "attended")}
                        disabled={actionBookingId === booking.id}
                        className="rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold text-[var(--accent)] transition hover:bg-[#dfeaff] disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        {actionBookingId === booking.id ? "Обновляем..." : "Посетил"}
                      </button>

                      <button
                        onClick={() => void handleUpdateBookingStatus(booking, "no_show")}
                        disabled={actionBookingId === booking.id}
                        className="rounded-full border border-[var(--light-line)] bg-white px-4 py-2 text-xs font-semibold text-[var(--text-dark)] transition hover:bg-[#f5f8ff] disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        Не пришёл
                      </button>

                      <button
                        onClick={() => void handleCancelBooking(booking)}
                        disabled={actionBookingId === booking.id}
                        className="rounded-full border border-red-100 bg-red-50 px-4 py-2 text-xs font-semibold text-red-600 transition hover:bg-red-100 disabled:cursor-not-allowed disabled:opacity-70"
                      >
                        Отменить
                      </button>
                    </div>
                  ) : null}
                </div>
              ))
            )}
          </div>
        </section>
      </section>
    </ProductShell>
  );
}
