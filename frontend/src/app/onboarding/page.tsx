"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { apiRequest } from "@/lib/api";
import type { AuthUser, CreateClubPayload, CreateClubResponse } from "@/lib/auth";
import { getAccessToken } from "@/lib/token";

const setupChecklist = [
  "Клуб будет создан и привязан к текущему пользователю.",
  "Пользователю автоматически будет выдана роль owner.",
  "После этого интерфейс переведёт тебя в светлый dashboard.",
];

const workspaceNotes = [
  {
    title: "Единая структура",
    text: "Филиалы, сотрудники, группы, спортсмены и процессы будут жить в одной системе.",
  },
  {
    title: "Прозрачные права доступа",
    text: "Всё уже готово под owner, admin и coach без смешивания клубов между собой.",
  },
];

export default function OnboardingPage() {
  const router = useRouter();

  const [token, setToken] = useState<string | null>(null);
  const [isCheckingUser, setIsCheckingUser] = useState(true);
  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const [form, setForm] = useState<CreateClubPayload>({
    name: "",
    description: "",
    contact_email: "",
    contact_phone: "",
    timezone: "Europe/Moscow",
  });

  useEffect(() => {
    const savedToken = getAccessToken();

    if (!savedToken) {
      router.push("/login");
      return;
    }

    setToken(savedToken);

    async function loadUser() {
      try {
        const user = await apiRequest<AuthUser>("/auth/me", {
          method: "GET",
          token: savedToken,
        });

        if (user.staff_memberships.length > 0) {
          router.push("/dashboard");
          return;
        }
      } catch {
        router.push("/login");
        return;
      } finally {
        setIsCheckingUser(false);
      }
    }

    void loadUser();
  }, [router]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    if (!token) {
      setError("Нет access token. Войди в систему заново.");
      return;
    }

    setError("");
    setIsLoading(true);

    try {
      await apiRequest<CreateClubResponse>("/auth/onboarding/create-club", {
        method: "POST",
        token,
        body: JSON.stringify(form),
      });

      router.push("/dashboard");
    } catch (submitError) {
      if (submitError instanceof Error) {
        setError(submitError.message);
      } else {
        setError("Не удалось создать клуб");
      }
    } finally {
      setIsLoading(false);
    }
  }

  if (isCheckingUser) {
    return (
      <main className="min-h-screen bg-[#f4f8ff] px-6 py-8 md:px-8">
        <div className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-5xl items-center justify-center">
          <div className="light-panel rounded-[30px] px-8 py-6 text-[var(--text-dark)]">
            Проверяем профиль и готовим onboarding...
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

      <div className="relative mx-auto max-w-7xl">
        <header className="flex items-center justify-between rounded-[28px] border border-[var(--light-line)] bg-white/80 px-5 py-4 shadow-[0_18px_40px_rgba(10,24,56,0.08)] backdrop-blur md:px-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#edf3ff] text-sm font-semibold text-[var(--accent)]">
              S
            </div>
            <div>
              <div className="text-sm font-semibold tracking-[0.18em]">SPORTSYNC</div>
              <div className="text-xs text-[var(--muted-dark)]">Настройка владельца</div>
            </div>
          </Link>

          <div className="rounded-full bg-[#edf3ff] px-4 py-2 text-xs font-semibold uppercase tracking-[0.14em] text-[var(--accent)]">
            Шаг 1 из 1
          </div>
        </header>

        <section className="mt-6 grid gap-6 lg:grid-cols-[0.92fr_1.08fr]">
          <section className="space-y-5">
            <div className="grid-surface-dark overflow-hidden rounded-[36px] bg-gradient-to-br from-[#09142d] via-[#16429f] to-[#7aa6ff] p-8 text-white shadow-[0_30px_80px_rgba(26,68,159,0.28)] md:p-10">
              <div className="rounded-full border border-white/15 bg-white/10 px-4 py-2 text-xs font-medium uppercase tracking-[0.18em] text-white/80 inline-flex">
                Онбординг клуба
              </div>

              <h1 className="mt-5 text-4xl font-semibold leading-[1.02] md:text-5xl">
                Создай клуб и открой основную рабочую панель.
              </h1>

              <p className="mt-5 max-w-xl text-sm leading-7 text-white/78 md:text-base">
                Это одноразовый шаг для владельца. После него ты переходишь в светлую,
                собранную среду продукта, где уже можно строить структуру клуба.
              </p>

              <div className="mt-7 space-y-3">
                {setupChecklist.map((item, index) => (
                  <div
                    key={item}
                    className="flex items-start gap-3 rounded-[22px] bg-white/10 px-4 py-4 backdrop-blur"
                  >
                    <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-white/16 text-xs font-semibold">
                      {index + 1}
                    </div>
                    <div className="text-sm leading-6 text-white/88">{item}</div>
                  </div>
                ))}
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              {workspaceNotes.map((item) => (
                <div
                  key={item.title}
                  className="rounded-[28px] border border-[var(--light-line)] bg-white/84 p-5 shadow-[0_18px_40px_rgba(10,24,56,0.06)]"
                >
                  <div className="text-sm font-semibold">{item.title}</div>
                  <p className="mt-2 text-sm leading-6 text-[var(--muted-dark)]">
                    {item.text}
                  </p>
                </div>
              ))}
            </div>
          </section>

          <section className="grid-surface-light rounded-[36px] border border-[var(--light-line)] bg-white/88 p-6 shadow-[0_24px_60px_rgba(10,24,56,0.08)] backdrop-blur md:p-8 lg:p-10">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="text-xs font-medium uppercase tracking-[0.18em] text-[var(--muted-dark)]">
                  Данные клуба
                </div>
                <h2 className="mt-2 text-3xl font-semibold md:text-4xl">
                  Данные нового клуба
                </h2>
              </div>

              <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                Владелец
              </div>
            </div>

            <p className="mt-4 max-w-2xl text-sm leading-7 text-[var(--muted-dark)]">
              Заполни только базовые данные. Позже мы добавим филиалы, сотрудников,
              группы и всё остальное уже из dashboard.
            </p>

            <form onSubmit={handleSubmit} className="mt-8 space-y-6">
              <section>
                <div className="text-sm font-semibold">Основное</div>

                <div className="mt-4 space-y-4">
                  <div>
                    <label className="mb-2 block text-sm font-medium">Название клуба</label>
                    <input
                      value={form.name ?? ""}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          name: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="SportSync Academy"
                      required
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">Описание</label>
                    <textarea
                      value={form.description ?? ""}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          description: event.target.value,
                        }))
                      }
                      className="min-h-32 w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="Коротко опиши клуб, направление или формат работы"
                    />
                  </div>
                </div>
              </section>

              <section>
                <div className="text-sm font-semibold">Контакты и настройки</div>

                <div className="mt-4 grid gap-4 md:grid-cols-2">
                  <div>
                    <label className="mb-2 block text-sm font-medium">Контактный email</label>
                    <input
                      type="email"
                      value={form.contact_email ?? ""}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          contact_email: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="club@sportsync.dev"
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">Контактный телефон</label>
                    <input
                      value={form.contact_phone ?? ""}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          contact_phone: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="+7 999 000 22 33"
                    />
                  </div>

                  <div className="md:col-span-2">
                    <label className="mb-2 block text-sm font-medium">Часовой пояс</label>
                    <input
                      value={form.timezone ?? ""}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          timezone: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="Europe/Moscow"
                    />
                  </div>
                </div>
              </section>

              {error ? (
                <div className="rounded-[20px] border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-600">
                  {error}
                </div>
              ) : null}

              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#f7faff] px-4 py-4 text-sm leading-6 text-[var(--muted-dark)]">
                Этот шаг выполняется один раз. После создания клуба ты попадёшь в
                dashboard и дальше уже будешь работать в основной продуктовой зоне.
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
              >
                {isLoading ? "Создаём клуб..." : "Создать клуб"}
              </button>
            </form>
          </section>
        </section>
      </div>
    </main>
  );
}
