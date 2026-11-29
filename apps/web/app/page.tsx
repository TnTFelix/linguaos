export default function WhoIsLearningPage() {
  const sampleProfiles = [
    { id: "kid", name: "Bé Minh", badge: "Tiểu học (L3–5)", stage: "Stage 1 • Pre-A1 → A2" },
    { id: "teen", name: "An Nhiên", badge: "Thiếu niên (L6–11)", stage: "Stage 3 • B1 → B2" },
    { id: "adult", name: "Bố / IELTS", badge: "IELTS Sprint", stage: "Stage 5 • C1 → 8.0" },
  ];

  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col justify-center px-6 py-12">
      <header className="mb-10 text-center">
        <p className="text-sm font-medium uppercase tracking-wider text-muted">LinguaOS Family</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight">Hôm nay ai đang học?</h1>
        <p className="mt-2 text-base text-muted">
          Chọn hồ sơ của bạn để nạp đúng lộ trình Four Strands và giỏ thẻ FSRS.
        </p>
      </header>

      <section aria-label="Danh sách hồ sơ" className="grid gap-4 sm:grid-cols-3">
        {sampleProfiles.map((profile) => (
          <button
            key={profile.id}
            type="button"
            className="flex min-h-[140px] flex-col justify-between rounded-card bg-surface p-5 text-left shadow-sm transition hover:ring-2 hover:ring-accent focus:outline-none focus:ring-2 focus:ring-accent"
          >
            <div>
              <span className="inline-block rounded-full bg-canvas px-3 py-1 text-xs font-medium text-muted">
                {profile.badge}
              </span>
              <h2 className="mt-3 text-xl font-semibold">{profile.name}</h2>
            </div>
            <p className="mt-4 text-xs text-muted">{profile.stage}</p>
          </button>
        ))}
      </section>

      <footer className="mt-10 flex justify-center">
        <button
          type="button"
          className="min-h-[44px] rounded-full bg-accent px-6 py-2.5 text-sm font-medium text-white shadow-sm transition hover:opacity-95"
        >
          Khu vực Chủ tài khoản (Yêu cầu mã PIN)
        </button>
      </footer>
    </main>
  );
}
