import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, BookOpen, Flame, GraduationCap, Sparkles, Target, Trophy } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { useMe } from "@/hooks/useMe";
import { ErrorBox, Loading, PageHeader, ProgressBar, StatCard } from "@/components/ui-helpers";
import { formatDateTime } from "@/lib/format";

type Recommendation = {
  id: string;
  type: string;
  title: string;
  description?: string;
  message?: string;
  reason?: string;
  action?: { label?: string; route?: string };
};

type Dashboard = {
  language: { id: string; name: string; flag?: string };
  enrollment: { currentLevel: string; targetLevel?: string | null };
  progress: {
    averageMasteryPercent: number;
    topicsPracticed: number;
    lessonsTotal: number;
    lessonsCompleted: number;
    lessonsPercent: number;
    weakTopics: Array<{ topic: string; masteryPercent: number }>;
  };
  nextLesson: { id: string; title: string; description?: string; level: string; topic?: string; estimatedMinutes?: number } | null;
  continueAction?: { label?: string; route?: string } | null;
  dueVocabulary: number;
  recommendations: Recommendation[];
  recentActivities: Array<{ id: string; title: string; activityType: string; earnedXP: number; scorePercent: number; completedAt?: string }>;
};

function DashboardPage() {
  const meQuery = useMe();
  const dashboardQuery = useQuery({ queryKey: ["dashboard"], queryFn: () => apiGet<Dashboard>("/dashboard"), retry: 0 });
  const queryClient = useQueryClient();
  const me = meQuery.data;

  if (dashboardQuery.isLoading) return <Loading label="Montando seu painel..." />;
  if (dashboardQuery.isError) {
    if (me && !me.onboardingCompleted) return null;
    return <ErrorBox message={errorMessage(dashboardQuery.error)} onRetry={() => { queryClient.invalidateQueries({ queryKey: ["dashboard"] }); dashboardQuery.refetch(); }} />;
  }
  const data = dashboardQuery.data!;
  const todayPercent = Math.min(100, Math.round((((me?.today?.xp ?? 0) / Math.max(1, me?.dailyGoalXP ?? 50))) * 100));

  return (
    <div>
      <PageHeader
        title={`Olá, ${(me?.name || "estudante").split(" ")[0]}! 👋`}
        subtitle={`Continue evoluindo em ${data.language.name} — nível ${data.enrollment.currentLevel}`}
        icon={<Sparkles className="h-5 w-5" />}
      />

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <StatCard label="XP total" value={me?.totalXP ?? 0} hint={`Nível ${me?.level.level ?? 1}`} icon={<Trophy className="h-4 w-4" />} />
        <StatCard label="Sequência" value={`${me?.currentStreak ?? 0} dias`} hint="Continue todos os dias" icon={<Flame className="h-4 w-4" />} />
        <StatCard label="Meta diária" value={`${me?.today?.xp ?? 0}/${me?.dailyGoalXP ?? 50} XP`} hint={me?.today?.completed ? "Meta concluída! 🎉" : "Continue praticando"} icon={<Target className="h-4 w-4" />} />
        <StatCard label="Domínio médio" value={`${data.progress.averageMasteryPercent}%`} hint={`${data.progress.topicsPracticed} tópicos praticados`} icon={<BookOpen className="h-4 w-4" />} />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <div className="rounded-2xl border bg-gradient-to-br from-primary to-sky-500 p-6 text-white shadow-sm">
            <p className="text-xs font-bold uppercase tracking-widest text-white/80">Próxima lição</p>
            {data.nextLesson ? (
              <>
                <h2 className="mt-2 text-2xl font-extrabold">{data.nextLesson.title}</h2>
                <p className="mt-1 max-w-xl text-sm text-white/85">{data.nextLesson.description}</p>
                <div className="mt-4 flex flex-wrap items-center gap-3">
                  <span className="rounded-full bg-white/20 px-3 py-1 text-xs font-semibold">{data.nextLesson.level}</span>
                  {data.nextLesson.estimatedMinutes && <span className="rounded-full bg-white/20 px-3 py-1 text-xs font-semibold">~{data.nextLesson.estimatedMinutes} min</span>}
                </div>
                <Link to="/lessons/$lessonId" params={{ lessonId: data.nextLesson.id }} className="mt-5 inline-flex items-center gap-2 rounded-xl bg-white px-5 py-2.5 text-sm font-bold text-primary">
                  {data.continueAction?.label || "Continuar lição"} <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            ) : (
              <>
                <h2 className="mt-2 text-2xl font-extrabold">Você concluiu as lições deste nível!</h2>
                <p className="mt-1 text-sm text-white/85">Pratique com o Professor IA ou avance no seu perfil.</p>
                <Link to="/practice" className="mt-5 inline-flex items-center gap-2 rounded-xl bg-white px-5 py-2.5 text-sm font-bold text-primary">
                  Praticar agora <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h3 className="mb-3 font-bold text-slate-900">Recomendações para você</h3>
            <div className="space-y-3">
              {data.recommendations.map((rec) => (
                <div key={rec.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border bg-slate-50/60 p-4">
                  <div className="min-w-0 flex-1">
                    <p className="font-semibold text-slate-900">{rec.title}</p>
                    <p className="mt-0.5 text-sm text-slate-500">{rec.description || rec.message}</p>
                  </div>
                  {rec.action?.route && (
                    <a href={rec.action.route} className="inline-flex items-center gap-1 rounded-xl bg-primary px-4 py-2 text-xs font-bold text-white">
                      {rec.action.label || "Abrir"} <ArrowRight className="h-3.5 w-3.5" />
                    </a>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h3 className="mb-3 font-bold text-slate-900">Atividades recentes</h3>
            {data.recentActivities.length === 0 ? (
              <p className="text-sm text-slate-500">Nenhuma atividade concluída ainda. Comece pela lição recomendada!</p>
            ) : (
              <div className="space-y-2">
                {data.recentActivities.map((activity) => (
                  <div key={activity.id} className="flex items-center justify-between gap-3 rounded-xl border p-3 text-sm">
                    <div>
                      <p className="font-semibold text-slate-800">{activity.title}</p>
                      <p className="text-xs text-slate-500">{formatDateTime(activity.completedAt)} · {activity.scorePercent}% de acerto</p>
                    </div>
                    <span className="font-bold text-emerald-600">+{activity.earnedXP} XP</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="space-y-5">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h3 className="font-bold text-slate-900">Progresso do nível</h3>
            <p className="mt-1 text-sm text-slate-500">{data.progress.lessonsCompleted} de {data.progress.lessonsTotal} lições concluídas</p>
            <div className="mt-3"><ProgressBar value={data.progress.lessonsPercent} /></div>
            <div className="mt-4">
              <div className="mb-1 flex justify-between text-xs font-semibold text-slate-500"><span>Meta diária</span><span>{todayPercent}%</span></div>
              <ProgressBar value={todayPercent} barClassName="bg-emerald-500" />
            </div>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h3 className="font-bold text-slate-900">Atalhos</h3>
            <div className="mt-3 grid gap-2">
              <Link to="/vocabulary/review" className="flex items-center justify-between rounded-xl bg-amber-50 px-4 py-3 text-sm font-semibold text-amber-900">
                <span className="flex items-center gap-2"><Sparkles className="h-4 w-4" /> Revisar vocabulário</span>
                <span>{data.dueVocabulary} devidos</span>
              </Link>
              <Link to="/teacher" className="flex items-center justify-between rounded-xl bg-violet-50 px-4 py-3 text-sm font-semibold text-violet-900">
                <span className="flex items-center gap-2"><GraduationCap className="h-4 w-4" /> Professor IA</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/ranking" className="flex items-center justify-between rounded-xl bg-sky-50 px-4 py-3 text-sm font-semibold text-sky-900">
                <span className="flex items-center gap-2"><Trophy className="h-4 w-4" /> Ranking semanal</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>

          {data.progress.weakTopics.length > 0 && (
            <div className="rounded-2xl border bg-white p-5 shadow-sm">
              <h3 className="font-bold text-slate-900">Pontos de atenção</h3>
              <div className="mt-3 space-y-3">
                {data.progress.weakTopics.map((topic) => (
                  <div key={topic.topic}>
                    <div className="mb-1 flex justify-between text-sm"><span className="font-medium text-slate-700">{topic.topic}</span><span className="text-slate-500">{topic.masteryPercent}%</span></div>
                    <ProgressBar value={topic.masteryPercent} barClassName="bg-amber-500" />
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/")({ component: DashboardPage });
