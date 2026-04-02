import Link from "next/link";

const heroStats = [
  { value: "3 роли", label: "owner, admin, coach" },
  { value: "1 поток", label: "регистрация, клуб, панель" },
  { value: "MVP ready", label: "без лишней сложности" },
];

const workspaceHighlights = [
  {
    title: "Запуск клуба без хаоса",
    text: "Руководитель проходит понятный сценарий: регистрация, создание клуба, переход в рабочую зону.",
  },
  {
    title: "Роли и права доступа",
    text: "Сотрудники подключаются по приглашению, а доступ управляется через owner, admin и coach.",
  },
  {
    title: "Операционная панель",
    text: "Группы, сотрудники, посещаемость и тренировки собираются в одном рабочем пространстве.",
  },
];

const flow = [
  {
    step: "01",
    title: "Регистрация",
    text: "Руководитель приходит с лендинга и создаёт аккаунт в системе.",
  },
  {
    step: "02",
    title: "Создание клуба",
    text: "Onboarding создаёт клуб и автоматически выдаёт владельцу роль owner.",
  },
  {
    step: "03",
    title: "Подключение команды",
    text: "Администраторы и тренеры добавляются через приглашения с заранее выбранной ролью.",
  },
  {
    step: "04",
    title: "Переход в панель",
    text: "После настройки пользователь попадает в рабочее пространство SportSync.",
  },
];

const roles = [
  {
    title: "Руководитель",
    text: "Запускает клуб, управляет структурой, приглашает сотрудников и контролирует процессы.",
  },
  {
    title: "Администратор",
    text: "Работает с группами, спортсменами, расписанием и повседневной операционной нагрузкой.",
  },
  {
    title: "Тренер",
    text: "Следит за тренировочным процессом, отмечает посещаемость и работает в своей зоне ответственности.",
  },
];

const todayAgenda = [
  { time: "09:00", title: "Pro Kids", meta: "12 спортсменов · Зал A" },
  { time: "12:30", title: "Stretch Core", meta: "8 спортсменов · Зал B" },
  { time: "16:00", title: "Coach Review", meta: "Встреча с администраторами" },
];

export default function HomePage() {
  return (
    <main className="min-h-screen overflow-hidden">
      <div className="relative mx-auto max-w-7xl px-6 pb-16 pt-6 md:px-8 lg:px-10">
        <header className="glass-panel relative z-10 flex items-center justify-between rounded-[28px] px-5 py-4 md:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-2xl border border-white/10 bg-white/5 text-sm font-semibold">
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
          </div>

          <nav className="hidden items-center gap-6 text-sm text-[var(--muted)] md:flex">
            <a href="#product" className="transition hover:text-white">
              Продукт
            </a>
            <a href="#roles" className="transition hover:text-white">
              Роли
            </a>
            <a href="#flow" className="transition hover:text-white">
              Поток
            </a>
          </nav>

          <div className="flex items-center gap-2">
            <Link
              href="/login"
              className="rounded-full border border-white/10 bg-white/5 px-4 py-2 text-sm text-white transition hover:bg-white/10"
            >
              Войти
            </Link>
            <Link
              href="/register"
              className="rounded-full bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)]"
            >
              Создать клуб
            </Link>
          </div>
        </header>

        <section className="relative mt-6 grid gap-6 lg:mt-8 lg:min-h-[calc(100vh-9rem)] lg:grid-cols-[1.02fr_0.98fr] lg:items-center">
  <div className="relative z-10 max-w-3xl">
    <div className="mb-5 inline-flex rounded-full border border-white/10 bg-white/5 px-4 py-2 text-xs font-medium tracking-[0.16em] text-[var(--muted)] uppercase">
      MVP для руководителей, администраторов и тренеров
    </div>

    <h1 className="text-balance max-w-4xl text-4xl font-semibold leading-[0.98] text-white md:text-6xl xl:text-7xl">
      Управляй клубом
      <span className="block text-white/88">в одной технологичной системе.</span>
    </h1>

    <p className="mt-5 max-w-2xl text-base leading-7 text-[var(--muted)] md:text-lg">
      SportSync помогает руководителю запустить клуб, подключить команду,
      настроить доступы и перейти в рабочую панель без бесконечных таблиц,
      чатов и ручного контроля.
    </p>

    <div className="mt-7 flex flex-col gap-3 sm:flex-row">
      <Link
        href="/register"
        className="inline-flex items-center justify-center rounded-full bg-[var(--accent)] px-6 py-3 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)]"
      >
        Создать клуб
      </Link>

      <Link
        href="/login"
        className="inline-flex items-center justify-center rounded-full border border-white/12 bg-white/6 px-6 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
      >
        Войти в систему
      </Link>
    </div>

    <div className="mt-8 grid gap-3 sm:grid-cols-3">
      {heroStats.map((item) => (
        <div
          key={item.value}
          className="glass-panel rounded-[24px] px-5 py-4 transition duration-300 hover:-translate-y-1 hover:border-[var(--line-strong)]"
        >
          <div className="text-xl font-semibold text-white">{item.value}</div>
          <div className="mt-1 text-sm text-[var(--muted)]">{item.label}</div>
        </div>
      ))}
    </div>
  </div>

  <div className="relative z-10 lg:max-w-[560px] lg:justify-self-end">
  <div className="pulse-glow absolute left-1/2 top-14 h-52 w-52 -translate-x-1/2 rounded-full bg-[var(--accent-glow)] blur-[120px]" />

  <div className="glass-panel relative overflow-hidden rounded-[34px] p-4 md:p-5">
    <div className="soft-grid absolute inset-0 opacity-35" />

    <div className="relative">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="text-xs font-medium uppercase tracking-[0.22em] text-[var(--muted)]">
            Product Preview
          </div>
          <div className="mt-2 text-2xl font-semibold text-white">
            От первого входа до рабочей панели
          </div>
        </div>

        <div className="rounded-full border border-white/10 bg-white/8 px-3 py-1 text-xs text-white/80">
          MVP
        </div>
      </div>

      <div className="mt-4 rounded-[26px] border border-white/10 bg-white/[0.04] p-4">
        <div className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">
          Путь пользователя
        </div>

        <div className="mt-4 grid gap-2 sm:grid-cols-3">
          <div className="rounded-2xl border border-white/8 bg-white/[0.03] px-4 py-3">
            <div className="text-xs text-[var(--muted)]">Шаг 1</div>
            <div className="mt-1 text-sm font-semibold text-white">Регистрация</div>
          </div>

          <div className="rounded-2xl border border-white/8 bg-white/[0.03] px-4 py-3">
            <div className="text-xs text-[var(--muted)]">Шаг 2</div>
            <div className="mt-1 text-sm font-semibold text-white">Создание клуба</div>
          </div>

          <div className="rounded-2xl border border-white/8 bg-white/[0.03] px-4 py-3">
            <div className="text-xs text-[var(--muted)]">Шаг 3</div>
            <div className="mt-1 text-sm font-semibold text-white">Переход в панель</div>
          </div>
        </div>
      </div>

      <div className="light-panel relative mt-4 overflow-hidden rounded-[30px] p-4 text-[var(--text-dark)] md:p-5">
        <div className="absolute right-8 top-6 h-24 w-24 rounded-full bg-[rgba(47,107,255,0.14)] blur-[55px]" />
        <div className="light-grid absolute inset-0 rounded-[30px] opacity-45" />

        <div className="relative">
          <div className="flex items-start justify-between gap-4">
            <div>
              <div className="text-xs font-medium uppercase tracking-[0.18em] text-[var(--muted-dark)]">
                Dashboard Preview
              </div>
              <div className="mt-2 text-2xl font-semibold">
                Светлая рабочая панель клуба
              </div>
            </div>

            <div className="rounded-full bg-[#eef4ff] px-3 py-1 text-xs font-semibold text-[var(--accent)]">
              Preview
            </div>
          </div>

          <div className="mt-5 grid gap-3 sm:grid-cols-3">
            <div className="rounded-[22px] border border-[var(--light-line)] bg-white/88 p-4 shadow-[0_10px_24px_rgba(15,27,58,0.06)]">
              <div className="text-xs text-[var(--muted-dark)]">Активные группы</div>
              <div className="mt-2 text-2xl font-semibold">14</div>
            </div>

            <div className="rounded-[22px] border border-[var(--light-line)] bg-white/88 p-4 shadow-[0_10px_24px_rgba(15,27,58,0.06)]">
              <div className="text-xs text-[var(--muted-dark)]">Сотрудники</div>
              <div className="mt-2 text-2xl font-semibold">9</div>
            </div>

            <div className="rounded-[22px] bg-gradient-to-br from-[#2f6bff] via-[#5c8dff] to-[#dce7ff] p-4 text-white shadow-[0_20px_44px_rgba(47,107,255,0.22)]">
              <div className="text-xs text-white/75">Сегодня занятий</div>
              <div className="mt-2 text-2xl font-semibold">7</div>
              <div className="mt-2 text-xs text-white/80">
                3 уже проведены, 4 ещё впереди
              </div>
            </div>
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-[1.06fr_0.94fr]">
            <div className="rounded-[24px] bg-gradient-to-br from-[#2f6bff] via-[#5e8fff] to-[#dfe9ff] p-4 text-white shadow-[0_20px_50px_rgba(47,107,255,0.22)]">
              <div className="flex items-center justify-between">
                <div className="text-sm font-semibold">Сегодня в клубе</div>
                <div className="rounded-full bg-white/18 px-3 py-1 text-xs text-white/90">
                  Live
                </div>
              </div>

              <div className="mt-4 space-y-3">
                {todayAgenda.map((item) => (
                  <div
                    key={item.time}
                    className="flex items-center justify-between rounded-2xl bg-white/14 px-4 py-3 backdrop-blur"
                  >
                    <div>
                      <div className="text-sm font-semibold">{item.title}</div>
                      <div className="mt-1 text-xs text-white/75">{item.meta}</div>
                    </div>

                    <div className="rounded-full bg-white/18 px-3 py-1 text-xs font-medium text-white">
                      {item.time}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="grid gap-3">
              <div className="rounded-[24px] border border-[var(--light-line)] bg-[#f7f9ff] p-4">
                <div className="text-xs text-[var(--muted-dark)]">Команда и доступы</div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                    Owner
                  </span>
                  <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                    Admin
                  </span>
                  <span className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-[var(--accent)]">
                    Coach
                  </span>
                </div>
              </div>

              <div className="rounded-[24px] border border-[var(--light-line)] bg-white/90 p-4">
                <div className="text-xs text-[var(--muted-dark)]">Операционная сводка</div>

                <div className="mt-3 space-y-3">
                  <div className="flex items-center justify-between rounded-2xl bg-[#f8fbff] px-4 py-3">
                    <span className="text-sm text-[var(--muted-dark)]">Новые приглашения</span>
                    <span className="text-sm font-semibold text-[var(--accent)]">3</span>
                  </div>

                  <div className="flex items-center justify-between rounded-2xl bg-[#f8fbff] px-4 py-3">
                    <span className="text-sm text-[var(--muted-dark)]">Документы на контроле</span>
                    <span className="text-sm font-semibold text-[var(--accent)]">5</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

</section>


        <section
          id="product"
          className="mt-14 grid gap-4 lg:grid-cols-[0.78fr_1.22fr]"
        >
          <div className="grid gap-4">
            {workspaceHighlights.map((item) => (
              <article
                key={item.title}
                className="glass-panel rounded-[28px] p-6 transition duration-300 hover:-translate-y-1 hover:border-[var(--line-strong)]"
              >
                <div className="mb-3 h-2 w-14 rounded-full bg-[var(--accent)]" />
                <h2 className="text-xl font-semibold text-white">{item.title}</h2>
                <p className="mt-3 text-sm leading-6 text-[var(--muted)]">
                  {item.text}
                </p>
              </article>
            ))}
          </div>

          <div className="glass-panel relative overflow-hidden rounded-[34px] p-6 md:p-8">
            <div className="absolute right-10 top-10 h-28 w-28 rounded-full bg-[var(--accent-glow)] blur-[90px]" />

            <div className="relative">
              <div className="text-xs font-medium uppercase tracking-[0.2em] text-[var(--muted)]">
                Продукт
              </div>
              <h2 className="mt-3 max-w-2xl text-3xl font-semibold text-white md:text-4xl">
                Один понятный путь для запуска клуба и один чистый интерфейс для ежедневной работы.
              </h2>
              <p className="mt-4 max-w-2xl text-sm leading-7 text-[var(--muted)] md:text-base">
                Снаружи SportSync выглядит как современный tech-продукт, а внутри превращается
                в светлую, спокойную и очень понятную рабочую панель для команды клуба.
              </p>
            </div>
          </div>
        </section>

        <section id="roles" className="mt-14 grid gap-4 md:grid-cols-3">
          {roles.map((role) => (
            <article
              key={role.title}
              className="glass-panel rounded-[30px] p-6 transition duration-300 hover:-translate-y-1 hover:border-[var(--line-strong)]"
            >
              <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-2xl bg-[var(--accent-soft)] text-sm font-semibold text-[#bfd0ff]">
                {role.title[0]}
              </div>
              <h3 className="text-xl font-semibold text-white">{role.title}</h3>
              <p className="mt-3 text-sm leading-6 text-[var(--muted)]">{role.text}</p>
            </article>
          ))}
        </section>

        <section
          id="flow"
          className="mt-14 rounded-[36px] border border-white/8 bg-white/[0.03] px-6 py-8 md:px-8"
        >
          <div className="text-xs font-medium uppercase tracking-[0.22em] text-[var(--muted)]">
            Сценарий MVP
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            {flow.map((item) => (
              <div
                key={item.step}
                className="glass-panel rounded-[28px] p-5 transition duration-300 hover:-translate-y-1 hover:border-[var(--line-strong)]"
              >
                <div className="text-3xl font-semibold text-white">{item.step}</div>
                <div className="mt-4 text-lg font-semibold text-white">{item.title}</div>
                <p className="mt-3 text-sm leading-6 text-[var(--muted)]">{item.text}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="mt-14 flex flex-col items-start justify-between gap-5 rounded-[34px] border border-white/10 bg-white/[0.04] px-6 py-8 md:flex-row md:items-center md:px-8">
          <div>
            <div className="text-xs font-medium uppercase tracking-[0.22em] text-[var(--muted)]">
              Следующий шаг
            </div>
            <h2 className="mt-3 text-2xl font-semibold text-white md:text-3xl">
              Подключаем auth и onboarding прямо к backend.
            </h2>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-[var(--muted)]">
              После этого лендинг уже будет вести в реальные страницы регистрации, входа и создания клуба.
            </p>
          </div>

          <Link
            href="/register"
            className="inline-flex items-center justify-center rounded-full bg-[var(--accent)] px-6 py-3 text-sm font-semibold text-white transition hover:bg-[var(--accent-strong)]"
          >
            Перейти к регистрации
          </Link>
        </section>
      </div>
    </main>
  );
}
