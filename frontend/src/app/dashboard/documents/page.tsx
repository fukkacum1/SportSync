"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";

import { PageErrorBanner, PageLoadingScreen } from "@/components/page-state";
import { ProductShell } from "@/components/product-shell";
import { useDashboardUser } from "@/hooks/use-dashboard-user";
import { apiRequest } from "@/lib/api";
import type {
  AthleteGroupAssignmentItem,
  AthleteItem,
  GroupItem,
} from "@/lib/academy";
import type {
  AthleteDocumentCreatePayload,
  AthleteDocumentItem,
  AthleteDocumentTypeValue,
} from "@/lib/documents";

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

function formatDocumentStatusLabel(status?: string | null) {
  if (!status) {
    return "Неизвестно";
  }

  if (status === "valid") {
    return "Актуален";
  }

  if (status === "expired") {
    return "Просрочен";
  }

  if (status === "expiring_soon") {
    return "Истекает скоро";
  }

  if (status === "no_expiry") {
    return "Без срока";
  }

  return status;
}

function getDocumentStatusTone(status?: string | null) {
  if (status === "valid") {
    return "border-emerald-100 bg-emerald-50 text-emerald-700";
  }

  if (status === "expired") {
    return "border-rose-100 bg-rose-50 text-rose-700";
  }

  if (status === "expiring_soon") {
    return "border-amber-100 bg-amber-50 text-amber-700";
  }

  return "border-[var(--light-line)] bg-[#edf3ff] text-[var(--accent)]";
}

function buildDocumentStorageKey(athleteId: number, originalFilename: string) {
  const sanitizedName = originalFilename
    .trim()
    .toLowerCase()
    .replace(/\s+/g, "-")
    .replace(/[^a-z0-9._-]/g, "");

  return `academy/athletes/${athleteId}/${Date.now()}-${sanitizedName || "document.pdf"}`;
}

function getInitials(fullName?: string | null) {
  const parts = (fullName ?? "").trim().split(/\s+/).filter(Boolean);

  if (parts.length === 0) {
    return "—";
  }

  return parts
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

function renderExpiryCell(
  document: AthleteDocumentItem | null,
  missingLabel: string,
) {
  if (!document) {
    return (
      <div className="min-w-[156px] rounded-[18px] border border-rose-100 bg-rose-50 px-3 py-3">
        <div className="text-[11px] uppercase tracking-[0.14em] text-rose-500">
          Нет документа
        </div>
        <div className="mt-1 text-xs font-semibold text-rose-700">{missingLabel}</div>
      </div>
    );
  }

  return (
    <div
      className={`min-w-[156px] rounded-[18px] border px-3 py-3 ${getDocumentStatusTone(
        document.document_status,
      )}`}
    >
      <div className="text-[11px] uppercase tracking-[0.14em] opacity-75">
        Статус
      </div>
      <div className="mt-1 text-xs font-semibold">
        {formatDocumentStatusLabel(document.document_status)}
      </div>
      <div className="mt-2 text-[11px] opacity-80">
        {document.expires_at
          ? `До ${formatDateLabel(document.expires_at)}`
          : "Без срока действия"}
      </div>
    </div>
  );
}

function renderNumberCell(
  document: AthleteDocumentItem | null,
  missingDocumentLabel: string,
) {
  if (!document) {
    return (
      <div className="min-w-[156px] rounded-[18px] border border-rose-100 bg-rose-50 px-3 py-3">
        <div className="text-[11px] uppercase tracking-[0.14em] text-rose-500">
          Нет документа
        </div>
        <div className="mt-1 text-xs font-semibold text-rose-700">
          {missingDocumentLabel}
        </div>
      </div>
    );
  }

  if (!document.document_number) {
    return (
      <div className="min-w-[156px] rounded-[18px] border border-amber-100 bg-amber-50 px-3 py-3">
        <div className="text-[11px] uppercase tracking-[0.14em] text-amber-500">
          Нужно заполнить
        </div>
        <div className="mt-1 text-xs font-semibold text-amber-700">
          Номер не внесён
        </div>
      </div>
    );
  }

  return (
    <div className="min-w-[156px] rounded-[18px] border border-[var(--light-line)] bg-[#f7faff] px-3 py-3">
      <div className="text-[11px] uppercase tracking-[0.14em] text-[var(--muted-dark)]">
        Номер
      </div>
      <div className="mt-1 text-xs font-semibold text-[var(--text-dark)]">
        {document.document_number}
      </div>
    </div>
  );
}

export default function DashboardDocumentsPage() {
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
  const [athletes, setAthletes] = useState<AthleteItem[]>([]);
  const [assignments, setAssignments] = useState<AthleteGroupAssignmentItem[]>([]);
  const [documents, setDocuments] = useState<AthleteDocumentItem[]>([]);
  const [pageError, setPageError] = useState("");
  const [isPageLoading, setIsPageLoading] = useState(true);
  const [isCreatingDocument, setIsCreatingDocument] = useState(false);
  const [isCreateFormOpen, setIsCreateFormOpen] = useState(false);

  const [selectedGroupId, setSelectedGroupId] = useState("all");

  const [documentForm, setDocumentForm] = useState({
    athlete_id: "",
    document_type: "medical_certificate" as AthleteDocumentTypeValue,
    original_filename: "",
    document_number: "",
    issue_date: "",
    expires_at: "",
  });

  const canManageDocuments =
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
          athletesResponse,
          assignmentsResponse,
          documentsResponse,
        ] = await Promise.all([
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
          apiRequest<AthleteDocumentItem[]>(
            "/management/athlete-documents?current_only=true",
            {
              method: "GET",
              token: accessToken,
            },
          ),
        ]);

        setGroups(groupsResponse);
        setAthletes(athletesResponse);
        setAssignments(assignmentsResponse);
        setDocuments(documentsResponse);

        if (athletesResponse.length > 0) {
          setDocumentForm((current) => ({
            ...current,
            athlete_id: current.athlete_id || String(athletesResponse[0].id),
          }));
        }
      } catch (loadError) {
        if (loadError instanceof Error) {
          setPageError(loadError.message);
        } else {
          setPageError("Не удалось загрузить документы");
        }
      } finally {
        setIsPageLoading(false);
      }
    }

    void loadPage();
  }, [accessToken, isAuthLoading, primaryMembership]);

  const assignmentsByAthlete = useMemo(() => {
    const map = new Map<number, AthleteGroupAssignmentItem[]>();

    assignments.forEach((assignment) => {
      const current = map.get(assignment.athlete_id) ?? [];
      current.push(assignment);
      map.set(assignment.athlete_id, current);
    });

    return map;
  }, [assignments]);

  const documentsByAthlete = useMemo(() => {
    const map = new Map<number, Map<string, AthleteDocumentItem>>();

    documents.forEach((document) => {
      const current = map.get(document.athlete_id) ?? new Map<string, AthleteDocumentItem>();
      current.set(document.document_type, document);
      map.set(document.athlete_id, current);
    });

    return map;
  }, [documents]);

  const rows = useMemo(() => {
    return athletes
      .map((athlete) => {
        const athleteAssignments = assignmentsByAthlete.get(athlete.id) ?? [];
        const athleteDocuments = documentsByAthlete.get(athlete.id) ?? new Map();

        return {
          athlete,
          groupIds: Array.from(
            new Set(athleteAssignments.map((assignment) => assignment.group_id)),
          ),
          groupNames: Array.from(
            new Set(
              athleteAssignments.map(
                (assignment) => assignment.group_name ?? "Группа не указана",
              ),
            ),
          ),
          medicalDocument: athleteDocuments.get("medical_certificate") ?? null,
          insuranceDocument: athleteDocuments.get("sports_insurance") ?? null,
          omsDocument: athleteDocuments.get("oms_policy") ?? null,
          birthCertificateDocument:
            athleteDocuments.get("birth_certificate") ?? null,
        };
      })
      .sort((left, right) =>
        left.athlete.full_name.localeCompare(right.athlete.full_name, "ru"),
      );
  }, [athletes, assignmentsByAthlete, documentsByAthlete]);

  const filteredRows = useMemo(() => {
    if (selectedGroupId === "all") {
      return rows;
    }

    const numericGroupId = Number(selectedGroupId);

    return rows.filter((row) => row.groupIds.includes(numericGroupId));
  }, [rows, selectedGroupId]);

  const missingMedicalCount = useMemo(
    () => filteredRows.filter((row) => !row.medicalDocument).length,
    [filteredRows],
  );

  const insuranceAttentionCount = useMemo(
    () =>
      filteredRows.filter((row) => {
        if (!row.insuranceDocument) {
          return true;
        }

        return row.insuranceDocument.document_status !== "valid";
      }).length,
    [filteredRows],
  );

  const attentionCount = useMemo(
    () =>
      filteredRows.filter((row) => {
        const hasMedicalProblem = !row.medicalDocument;
        const hasInsuranceProblem =
          !row.insuranceDocument || row.insuranceDocument.document_status !== "valid";
        const hasOmsProblem = !row.omsDocument || !row.omsDocument.document_number;
        const hasBirthProblem =
          !row.birthCertificateDocument ||
          !row.birthCertificateDocument.document_number;

        return (
          hasMedicalProblem ||
          hasInsuranceProblem ||
          hasOmsProblem ||
          hasBirthProblem
        );
      }).length,
    [filteredRows],
  );

  async function handleCreateDocument(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!accessToken || !primaryMembership || !canManageDocuments) {
      setPageError("Недостаточно прав для добавления документа");
      return;
    }

    setPageError("");
    setIsCreatingDocument(true);

    try {
      const athleteId = Number(documentForm.athlete_id);
      const originalFilename = documentForm.original_filename.trim();

      const payload: AthleteDocumentCreatePayload = {
        athlete_id: athleteId,
        uploaded_by_staff_membership_id: primaryMembership.id,
        document_type: documentForm.document_type,
        original_filename: originalFilename,
        storage_key: buildDocumentStorageKey(athleteId, originalFilename),
        mime_type: "application/pdf",
        document_number: documentForm.document_number.trim() || null,
        issue_date: documentForm.issue_date || null,
        expires_at: documentForm.expires_at || null,
        notes: null,
        is_current: true,
      };

      const createdDocument = await apiRequest<AthleteDocumentItem>(
        "/management/athlete-documents",
        {
          method: "POST",
          token: accessToken,
          body: JSON.stringify(payload),
        },
      );

      setDocuments((current) => [
        createdDocument,
        ...current.filter(
          (item) =>
            !(
              item.athlete_id === createdDocument.athlete_id &&
              item.document_type === createdDocument.document_type
            ),
        ),
      ]);

      setDocumentForm((current) => ({
        ...current,
        original_filename: "",
        document_number: "",
        issue_date: "",
        expires_at: "",
      }));
    } catch (submitError) {
      if (submitError instanceof Error) {
        setPageError(submitError.message);
      } else {
        setPageError("Не удалось добавить документ");
      }
    } finally {
      setIsCreatingDocument(false);
    }
  }

  if (isAuthLoading || isPageLoading) {
    return <PageLoadingScreen message="Загружаем документы..." />;
  }

  if (!user || !primaryMembership) {
    return null;
  }

  return (
    <ProductShell
      userName={user.full_name}
      clubName={clubName}
      roleLabel={roleLabel}
      pageEyebrow="Документы"
      pageTitle="Документы спортсменов"
      pageDescription="Фильтруй спортсменов по группе и сразу смотри, где не хватает справки, страховки или реквизитов документов."
      stats={[
        { label: "Спортсменов", value: String(filteredRows.length) },
        { label: "Без справки", value: String(missingMedicalCount) },
        { label: "Требуют внимания", value: String(attentionCount) },
      ]}
      onLogout={handleLogout}
    >
      <PageErrorBanner message={pageError} />

      <section className="grid items-start gap-4 xl:grid-cols-[0.8fr_1.2fr]">
        <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
          {canManageDocuments ? (
            <>
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-4">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                      Добавление документа
                    </div>
                    <div className="mt-2 text-xl font-semibold">
                      Новая запись
                    </div>
                    <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                      Форма открывается только по кнопке, чтобы верх страницы оставался компактным.
                    </p>
                  </div>

                  <button
                    type="button"
                    onClick={() => setIsCreateFormOpen((current) => !current)}
                    className={`rounded-full px-4 py-2 text-sm font-semibold transition ${
                      isCreateFormOpen
                        ? "border border-[var(--light-line)] bg-white text-[var(--text-dark)] hover:bg-[#f5f8ff]"
                        : "bg-[var(--accent)] text-white hover:bg-[var(--accent-strong)]"
                    }`}
                  >
                    {isCreateFormOpen ? "Скрыть форму" : "Добавить документ"}
                  </button>
                </div>
              </div>

              {isCreateFormOpen ? (
                <form onSubmit={handleCreateDocument} className="mt-4 space-y-4">
                  <div>
                    <label className="mb-2 block text-sm font-medium">Спортсмен</label>
                    <select
                      value={documentForm.athlete_id}
                      onChange={(event) =>
                        setDocumentForm((current) => ({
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
                    <label className="mb-2 block text-sm font-medium">Тип документа</label>
                    <select
                      value={documentForm.document_type}
                      onChange={(event) =>
                        setDocumentForm((current) => ({
                          ...current,
                          document_type: event.target.value as AthleteDocumentTypeValue,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      required
                    >
                      <option value="medical_certificate">Справка</option>
                      <option value="sports_insurance">Страховка</option>
                      <option value="oms_policy">Полис ОМС</option>
                      <option value="birth_certificate">Свидетельство о рождении</option>
                      <option value="other">Другой документ</option>
                    </select>
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">Имя PDF</label>
                    <input
                      value={documentForm.original_filename}
                      onChange={(event) =>
                        setDocumentForm((current) => ({
                          ...current,
                          original_filename: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="medical-certificate.pdf"
                      required
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">Номер документа</label>
                    <input
                      value={documentForm.document_number}
                      onChange={(event) =>
                        setDocumentForm((current) => ({
                          ...current,
                          document_number: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="Заполняется вручную"
                    />
                  </div>

                  <div className="grid gap-4 md:grid-cols-2">
                    <div>
                      <label className="mb-2 block text-sm font-medium">Дата выдачи</label>
                      <input
                        type="date"
                        value={documentForm.issue_date}
                        onChange={(event) =>
                          setDocumentForm((current) => ({
                            ...current,
                            issue_date: event.target.value,
                          }))
                        }
                        className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      />
                    </div>

                    <div>
                      <label className="mb-2 block text-sm font-medium">Срок действия</label>
                      <input
                        type="date"
                        value={documentForm.expires_at}
                        onChange={(event) =>
                          setDocumentForm((current) => ({
                            ...current,
                            expires_at: event.target.value,
                          }))
                        }
                        className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      />
                    </div>
                  </div>

                  <div className="rounded-[20px] bg-[#f7faff] px-4 py-4 text-sm leading-6 text-[var(--muted-dark)]">
                    Пока это заглушка под PDF: сохраняются имя файла и метаданные, а сам upload подключим позже.
                  </div>

                  <button
                    type="submit"
                    disabled={isCreatingDocument || athletes.length === 0}
                    className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
                  >
                    {isCreatingDocument ? "Сохраняем..." : "Сохранить документ"}
                  </button>
                </form>
              ) : (
                <div className="mt-4 rounded-[22px] border border-dashed border-[var(--light-line)] bg-[#fbfcff] px-4 py-5 text-sm leading-6 text-[var(--muted-dark)]">
                  Форма скрыта. Нажми кнопку выше, когда нужно быстро добавить новую справку, страховку или реквизиты документа.
                </div>
              )}
            </>
          ) : (
            <div className="rounded-[24px] border border-[var(--light-line)] bg-[#fcfdff] p-5">
              <div className="text-sm font-semibold">Режим просмотра</div>
              <p className="mt-3 text-sm leading-7 text-[var(--muted-dark)]">
                Тренер видит статусы документов спортсменов, но добавление новых записей доступно только владельцу клуба и администратору.
              </p>
            </div>
          )}
        </section>

        <section className="grid gap-3 md:grid-cols-3">
          <div className="rounded-[24px] border border-[var(--light-line)] bg-white/88 p-4 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">В выборке</div>
            <div className="mt-2 text-2xl font-semibold text-[var(--text-dark)]">
              {filteredRows.length}
            </div>
          </div>

          <div className="rounded-[24px] border border-[var(--light-line)] bg-white/88 p-4 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Без справки</div>
            <div className="mt-2 text-2xl font-semibold text-rose-600">
              {missingMedicalCount}
            </div>
          </div>

          <div className="rounded-[24px] border border-[var(--light-line)] bg-white/88 p-4 shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
            <div className="text-xs text-[var(--muted-dark)]">Со страховкой</div>
            <div className="mt-2 text-2xl font-semibold text-amber-600">
              {insuranceAttentionCount}
            </div>
          </div>
        </section>
      </section>

      <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
        <div className="flex items-center justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              Фильтр
            </div>
            <div className="mt-2 text-2xl font-semibold">Спортсмены по группам</div>
          </div>

          <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
            {selectedGroupId === "all" ? "Все группы" : "Фильтр применён"}
          </div>
        </div>

        <div className="mt-5 max-w-sm">
          <label className="mb-2 block text-sm font-medium">Группа</label>
          <select
            value={selectedGroupId}
            onChange={(event) => setSelectedGroupId(event.target.value)}
            className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
          >
            <option value="all">Все группы</option>
            {groups.map((group) => (
              <option key={group.id} value={group.id}>
                {group.name}
              </option>
            ))}
          </select>
        </div>
      </section>

      <section className="grid-surface-light rounded-[32px] border border-[var(--light-line)] bg-white/88 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.08)] md:p-6">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="text-xs uppercase tracking-[0.16em] text-[var(--muted-dark)]">
              Таблица
            </div>
            <div className="mt-2 text-2xl font-semibold">Документы по спортсменам</div>
          </div>

          <div className="flex flex-wrap gap-2">
            <div className="rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-700">
              Красный: документа нет
            </div>
            <div className="rounded-full bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-700">
              Жёлтый: нужно проверить
            </div>
          </div>
        </div>

        <div className="mt-5 overflow-hidden rounded-[28px] border border-[var(--light-line)] bg-[#f8fbff]">
          {filteredRows.length === 0 ? (
            <div className="px-4 py-6 text-sm text-[var(--muted-dark)]">
              По выбранной группе спортсменов не найдено.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-[1220px] w-full">
                <thead className="bg-[#f2f7ff]">
                  <tr className="text-left text-[11px] uppercase tracking-[0.16em] text-[var(--muted-dark)]">
                    <th className="px-4 py-4 font-medium">Спортсмен</th>
                    <th className="px-4 py-4 font-medium">Группа</th>
                    <th className="px-4 py-4 font-medium">Дата рождения</th>
                    <th className="px-4 py-4 font-medium">Справка</th>
                    <th className="px-4 py-4 font-medium">Страховка</th>
                    <th className="px-4 py-4 font-medium">Полис ОМС</th>
                    <th className="px-4 py-4 font-medium">Свидетельство</th>
                  </tr>
                </thead>

                <tbody>
                  {filteredRows.map((row, index) => (
                    <tr
                      key={row.athlete.id}
                      className={`transition hover:bg-[#f5f9ff] ${
                        index % 2 === 0 ? "bg-white" : "bg-[#fbfdff]"
                      }`}
                    >
                      <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                        <div className="flex items-start gap-3">
                          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-[#edf3ff] text-sm font-semibold text-[var(--accent)]">
                            {getInitials(row.athlete.full_name)}
                          </div>

                          <div>
                            <div className="text-sm font-semibold text-[var(--text-dark)]">
                              {row.athlete.full_name}
                            </div>
                            <div className="mt-1 text-xs text-[var(--muted-dark)]">
                              ID спортсмена: {row.athlete.id}
                            </div>
                          </div>
                        </div>
                      </td>

                      <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                        <div className="flex max-w-[220px] flex-wrap gap-2">
                          {row.groupNames.length > 0 ? (
                            row.groupNames.map((groupName, groupIndex) => (
                              <span
                                key={`${row.athlete.id}-${groupName}-${groupIndex}`}
                                className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]"
                              >
                                {groupName}
                              </span>
                            ))
                          ) : (
                            <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-600">
                              Без группы
                            </span>
                          )}
                        </div>
                      </td>

                      <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                        <div className="rounded-[18px] border border-[var(--light-line)] bg-[#fcfdff] px-3 py-3 text-sm font-medium text-[var(--text-dark)]">
                          {formatBirthDate(row.athlete.birth_date)}
                        </div>
                      </td>

                      <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                        {renderExpiryCell(row.medicalDocument, "Нет справки")}
                      </td>

                      <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                        {renderExpiryCell(row.insuranceDocument, "Нет страховки")}
                      </td>

                      <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                        {renderNumberCell(row.omsDocument, "Нет полиса ОМС")}
                      </td>

                      <td className="border-t border-[var(--light-line)] px-4 py-4 align-top">
                        {renderNumberCell(
                          row.birthCertificateDocument,
                          "Нет свидетельства",
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>
    </ProductShell>
  );
}
