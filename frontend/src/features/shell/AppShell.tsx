import { Link, Outlet, useLocation, useNavigate } from "@tanstack/react-router";
import { useQueryClient } from "@tanstack/react-query";
import {
  Award,
  BookOpen,
  Brain,
  ChevronDown,
  Compass,
  Flame,
  GraduationCap,
  Headphones,
  Home,
  Languages,
  LogOut,
  MessageCircle,
  PenLine,
  Sparkles,
  Star,
  Trophy,
  UserRound,
} from "lucide-react";
import { useMe } from "@/hooks/useMe";
import { logout } from "@/services/firebase";
import { apiPost, errorMessage } from "@/services/api";
import { Loading, ProgressBar } from "@/components/ui-helpers";
import { useState } from "react";

const NAV = [
  { to: "/", label: "Início", icon: Home },
  { to: "/learn", label: "Aprender", icon: BookOpen },
  { to: "/practice", label: "Prática", icon: Brain },
  { to: "/vocabulary", label: "Vocabulário", icon: Sparkles },
  { to: "/teacher", label: "Professor IA", icon: GraduationCap },
  { to: "/conversation", label: "Conversação", icon: MessageCircle },
  { to: "/reading", label: "Leitura", icon: Compass },
  { to: "/listening", label: "Escuta", icon: Headphones },
  { to: "/writing", label: "Escrita", icon: PenLine },
  { to: "/progress", label: "Progresso", icon: Star },
  { to: "/achievements", label: "Conquistas", icon: Award },
  { to: "/ranking", label: "Ranking", icon: Trophy },
  { to: "/profile", label: "Perfil", icon: UserRound },
];

export function AppShell() {
  const meQuery = useMe();
  const me = meQuery.data;
  const location = useLocation();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [menuOpen, setMenuOpen] = useState(false);
  const [switching, setSwitching] = useState(false);

  if (meQuery.isLoading) return <Loading label="Carregando seu perfil..." />;
  if (!me) {
    return (
      <div className="p-8 text-center text-sm text-slate-500">
        Não foi possível carregar seu perfil.{" "}
        <button className="font-semibold text-primary underline" onClick={() => meQuery.refetch()}>
          Tentar novamente
        </button>
      </div>
    );
  }

  const pathname = location.pathname;
  const isActive = (to: string) => (to === "/" ? pathname === "/" : pathname === to || pathname.startsWith(`${to}/`));
  const percent = Math.min(100, Math.round(((me.today?.xp ?? 0) / Math.max(1, me.dailyGoalXP)) * 100));

  async function switchLanguage(languageId: string) {
    if (!languageId || languageId === me?.activeLanguageId) return;
    setSwitching(true);
    try {
      await apiPost("/me/active-language", { languageId });
      await queryClient.invalidateQueries();
    } catch (err) {
      alert(errorMessage(err));
    } finally {
      setSwitching(false);
    }
  }

  async function handleLogout() {
    await logout();
    queryClient.clear();
    navigate({ to: "/login" });
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {me.ai?.demoMode && (
        <div className="border-b border-amber-200 bg-amber-50 px-4 py-2 text-center text-xs font-medium text-amber-900">
          Modo demonstração da IA ativo (respostas simuladas). Configure <code className="font-mono">GEMINI_API_KEY</code> no backend para usar o Gemini real.
        </div>
      )}
      <div className="mx-auto flex max-w-[1400px]">
        <aside className="sticky top-0 hidden h-dvh w-52 shrink-0 flex-col border-r bg-white lg:flex xl:w-60">
          <Link to="/" className="flex items-center gap-2 px-5 py-5 text-xl font-extrabold text-primary">
            <Languages className="h-6 w-6" /> PoLearn
          </Link>
          <nav className="flex-1 space-y-1 overflow-y-auto px-3 pb-4">
            {NAV.map((item) => {
              const Icon = item.icon;
              const active = isActive(item.to);
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${
                    active ? "bg-primary text-white shadow-sm" : "text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  <Icon className="h-4 w-4" /> {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="border-t p-3">
            <button
              onClick={handleLogout}
              className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-slate-600 hover:bg-rose-50 hover:text-rose-700"
            >
              <LogOut className="h-4 w-4" /> Sair
            </button>
          </div>
        </aside>

        <div className="min-w-0 flex-1">
          <header className="sticky top-0 z-20 border-b bg-white/95 backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6 xl:px-8">
              <div className="flex items-center gap-3">
                <Link to="/" className="flex items-center gap-2 text-lg font-extrabold text-primary lg:hidden">
                  <Languages className="h-5 w-5" /> PoLearn
                </Link>
                <div className="relative hidden sm:block">
                  <select
                    value={me.activeLanguageId || ""}
                    disabled={switching}
                    onChange={(e) => switchLanguage(e.target.value)}
                    className="appearance-none rounded-xl border bg-white py-2 pl-3 pr-8 text-sm font-semibold text-slate-700"
                    aria-label="Idioma ativo"
                  >
                    {(me.languages || []).map((lang) => (
                      <option key={lang.languageId} value={lang.languageId}>
                        {lang.flag ? `${lang.flag} ` : ""}{lang.languageName || lang.name || lang.languageId.toUpperCase()} · {lang.currentLevel}
                      </option>
                    ))}
                  </select>
                  <ChevronDown className="pointer-events-none absolute right-2.5 top-2.5 h-4 w-4 text-slate-400" />
                </div>
                <div className="hidden rounded-xl bg-slate-100 px-3 py-1.5 text-xs font-semibold text-slate-600 md:block">
                  Nível {me.level.level} · {me.totalXP} XP
                </div>
              </div>
              <div className="flex items-center gap-2 sm:gap-3">
                <div className="flex min-w-28 items-center gap-2 rounded-xl bg-orange-50 px-3 py-1.5 text-sm font-bold text-orange-700">
                  <Flame className="h-4 w-4" /> {me.currentStreak}
                  <span className="hidden text-xs font-medium sm:inline">dias</span>
                </div>
                <div className="hidden w-40 sm:block">
                  <div className="mb-1 flex justify-between text-[11px] font-semibold text-slate-500">
                    <span>Meta diária</span>
                    <span>{me.today?.xp ?? 0}/{me.dailyGoalXP} XP</span>
                  </div>
                  <ProgressBar value={percent} barClassName="bg-emerald-500" />
                </div>
                <button
                  onClick={() => setMenuOpen((v) => !v)}
                  className="flex h-9 w-9 items-center justify-center rounded-full bg-primary text-sm font-bold text-white"
                  aria-label="Menu do usuário"
                >
                  {(me.name || "E").slice(0, 1).toUpperCase()}
                </button>
              </div>
            </div>
            {menuOpen && (
              <div className="absolute right-4 top-14 z-30 w-56 rounded-xl border bg-white p-2 shadow-lg">
                <div className="px-3 py-2">
                  <p className="truncate text-sm font-bold">{me.name}</p>
                  <p className="truncate text-xs text-slate-500">{me.email}</p>
                </div>
                <Link to="/profile" onClick={() => setMenuOpen(false)} className="block rounded-lg px-3 py-2 text-sm hover:bg-slate-50">
                  Meu perfil
                </Link>
                <Link to="/onboarding" onClick={() => setMenuOpen(false)} className="block rounded-lg px-3 py-2 text-sm hover:bg-slate-50">
                  Adicionar idioma
                </Link>
                <button onClick={handleLogout} className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm text-rose-600 hover:bg-rose-50">
                  <LogOut className="h-4 w-4" /> Sair
                </button>
              </div>
            )}
            <nav className="flex gap-1 overflow-x-auto px-3 pb-2 lg:hidden">
              {NAV.map((item) => {
                const active = isActive(item.to);
                return (
                  <Link
                    key={item.to}
                    to={item.to}
                    className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold ${
                      active ? "bg-primary text-white" : "text-slate-600"
                    }`}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </header>
          <main className="px-4 py-6 sm:px-6 xl:px-8">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  );
}

