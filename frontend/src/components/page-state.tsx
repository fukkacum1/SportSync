type PageLoadingScreenProps = {
  message: string;
};

type PageErrorBannerProps = {
  message: string;
};

export function PageLoadingScreen({ message }: PageLoadingScreenProps) {
  return (
    <main className="min-h-screen bg-[#f4f8ff] px-6 py-8 md:px-8">
      <div className="mx-auto max-w-7xl">
        <div className="rounded-[30px] border border-[var(--light-line)] bg-white/88 px-8 py-6 text-[var(--text-dark)] shadow-[0_18px_40px_rgba(10,24,56,0.08)]">
          {message}
        </div>
      </div>
    </main>
  );
}

export function PageErrorBanner({ message }: PageErrorBannerProps) {
  if (!message) {
    return null;
  }

  return (
    <section className="rounded-[24px] border border-red-100 bg-red-50 px-5 py-4 text-sm text-red-600">
      {message}
    </section>
  );
}
