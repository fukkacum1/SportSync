"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { FormEvent, useState } from "react";

import { apiRequest } from "@/lib/api";
import type { AuthTokenResponse, RegisterPayload } from "@/lib/auth";
import { setAccessToken } from "@/lib/token";

const launchPoints = [
  {
    title: "Один понятный путь",
    text: "Регистрация, создание клуба, подключение команды и переход в рабочую панель.",
  },
  {
    title: "Роли уже заложены",
    text: "Owner, admin и coach сразу входят в логику продукта и будущего dashboard.",
  },
  {
    title: "Технологичный старт",
    text: "Ты начинаешь с чистого и собранного интерфейса, а не с набора случайных форм.",
  },
];

const flowSteps = [
  "Создаёшь аккаунт",
  "Проходишь onboarding",
  "Создаёшь клуб",
  "Попадаешь в dashboard",
];

export default function RegisterPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPath = searchParams.get("next");

  const [form, setForm] = useState<RegisterPayload>({
    email: "",
    password: "",
    full_name: "",
    phone: "",
  });

  const [error, setError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setIsLoading(true);

    try {
      const response = await apiRequest<AuthTokenResponse>("/auth/register", {
        method: "POST",
        body: JSON.stringify(form),
      });

      setAccessToken(response.access_token);

        if (nextPath && nextPath.startsWith("/")) {
          router.push(nextPath);
          return;
        }

        if (response.user.staff_memberships.length === 0) {
          router.push("/onboarding");
          return;
        }

      router.push("/dashboard");

    } catch (submitError) {
      if (submitError instanceof Error) {
        setError(submitError.message);
      } else {
        setError("Не удалось зарегистрироваться");
      }
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="relative min-h-screen overflow-hidden px-6 py-6 md:px-8">
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute left-[-10%] top-[-4%] h-72 w-72 rounded-full bg-[rgba(47,107,255,0.22)] blur-[120px]" />
        <div className="absolute right-[-8%] top-[18%] h-80 w-80 rounded-full bg-[rgba(89,132,255,0.16)] blur-[140px]" />
        <div className="absolute bottom-[-12%] left-[30%] h-72 w-72 rounded-full bg-[rgba(20,39,100,0.28)] blur-[140px]" />
      </div>

      <div className="relative mx-auto max-w-7xl">
        <header className="glass-panel flex items-center justify-between rounded-[28px] px-5 py-4 md:px-6">
          <Link href="/" className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl border border-white/10 bg-white/5 text-sm font-semibold text-white">
              S
            </div>
            <div>
              <div className="text-sm font-semibold tracking-[0.18em] text-white">
                SPORTSYNC
              </div>
              <div className="text-xs text-[var(--muted)]">
                Club Operating System
              </div>
            </div>
          </Link>

          <Link
            href="/login"
            className="rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm text-white transition hover:bg-white/10"
          >
            Уже есть аккаунт
          </Link>
        </header>

        <section className="mt-6 grid gap-6 lg:min-h-[calc(100vh-8.5rem)] lg:grid-cols-[1.02fr_0.98fr] lg:items-center">
          <section className="space-y-5">
            <div className="glass-panel rounded-[34px] p-7 md:p-9">
              <div className="inline-flex rounded-full border border-white/10 bg-white/5 px-4 py-2 text-xs font-medium uppercase tracking-[0.18em] text-[var(--muted)]">
                Регистрация
              </div>

              <h1 className="mt-5 max-w-3xl text-4xl font-semibold leading-[0.98] text-white md:text-6xl">
                Создай аккаунт и
                <span className="block text-white/88">запусти свой клуб в SportSync.</span>
              </h1>

              <p className="mt-5 max-w-2xl text-sm leading-7 text-[var(--muted)] md:text-base">
                Регистрация открывает первый сценарий продукта: onboarding владельца,
                создание клуба и переход в светлую рабочую панель для ежедневной
                операционной работы.
              </p>

              <div className="mt-7 grid gap-3 md:grid-cols-3">
                {launchPoints.map((item) => (
                  <div
                    key={item.title}
                    className="rounded-[24px] border border-white/10 bg-white/5 p-4"
                  >
                    <div className="text-sm font-semibold text-white">{item.title}</div>
                    <p className="mt-2 text-xs leading-6 text-[var(--muted)]">
                      {item.text}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            <div className="glass-panel rounded-[30px] p-6">
              <div className="text-xs font-medium uppercase tracking-[0.18em] text-[var(--muted)]">
                Путь запуска
              </div>

              <div className="mt-4 grid gap-3 sm:grid-cols-2">
                {flowSteps.map((step, index) => (
                  <div
                    key={step}
                    className="rounded-[22px] border border-white/10 bg-white/5 px-4 py-4"
                  >
                    <div className="text-[11px] uppercase tracking-[0.16em] text-[var(--muted)]">
                      Шаг {index + 1}
                    </div>
                    <div className="mt-2 text-sm font-semibold text-white">{step}</div>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="light-panel relative rounded-[36px] p-6 text-[var(--text-dark)] md:p-8 lg:p-10">
            <div className="absolute right-6 top-6 h-24 w-24 rounded-full bg-[rgba(47,107,255,0.14)] blur-[46px]" />

            <div className="relative">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <div className="text-xs font-medium uppercase tracking-[0.18em] text-[var(--muted-dark)]">
                    Создание аккаунта
                  </div>
                  <h2 className="mt-2 text-3xl font-semibold md:text-4xl">
                    Регистрация владельца
                  </h2>
                </div>

                <div className="rounded-full bg-[#edf3ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                  Сценарий владельца
                </div>
              </div>

              <div className="mt-4 rounded-[24px] border border-[var(--light-line)] bg-[#f7faff] px-4 py-4 text-sm leading-6 text-[var(--muted-dark)]">
                После регистрации система сохранит токен, проверит memberships и
                отправит тебя либо в onboarding, либо сразу в dashboard.
              </div>

              <form onSubmit={handleSubmit} className="mt-6 space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div>
                    <label className="mb-2 block text-sm font-medium">Имя и фамилия</label>
                    <input
                      value={form.full_name}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          full_name: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="Анна Петрова"
                      required
                    />
                  </div>

                  <div>
                    <label className="mb-2 block text-sm font-medium">Телефон</label>
                    <input
                      value={form.phone ?? ""}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          phone: event.target.value,
                        }))
                      }
                      className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                      placeholder="+7 999 000 11 22"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Email</label>
                  <input
                    type="email"
                    value={form.email}
                    onChange={(event) =>
                      setForm((current) => ({
                        ...current,
                        email: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="owner@sportsync.dev"
                    required
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-medium">Пароль</label>
                  <input
                    type="password"
                    value={form.password}
                    onChange={(event) =>
                      setForm((current) => ({
                        ...current,
                        password: event.target.value,
                      }))
                    }
                    className="w-full rounded-[20px] border border-[var(--light-line)] bg-[#fbfcff] px-4 py-3 outline-none transition focus:border-[var(--accent)] focus:bg-white"
                    placeholder="Минимум 8 символов"
                    required
                  />
                </div>

                {error ? (
                  <div className="rounded-[20px] border border-red-100 bg-red-50 px-4 py-3 text-sm text-red-600">
                    {error}
                  </div>
                ) : null}

                <button
                  type="submit"
                  disabled={isLoading}
                  className="w-full rounded-full bg-[var(--accent)] px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)] disabled:cursor-not-allowed disabled:opacity-70"
                >
                  {isLoading ? "Создаём аккаунт..." : "Зарегистрироваться"}
                </button>

                <p className="text-xs leading-6 text-[var(--muted-dark)]">
                  Уже есть аккаунт?{" "}
                  <Link href="/login" className="font-semibold text-[var(--accent)]">
                    Перейти ко входу
                  </Link>
                </p>
              </form>
            </div>
          </section>
        </section>
      </div>
    </main>
  );
}
