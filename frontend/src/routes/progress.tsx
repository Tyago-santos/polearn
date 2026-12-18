import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { Activity, Award, BarChart3, CheckCircle2, Clock, Flame, Star, TrendingUp } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader, ProgressBar, StatCard } from "@/components/ui-helpers";
import { formatDate, formatDateTime } from "@/lib/format";

type Topic = { topic: string; masteryPercent: number; attempts: number; correct: number; incorrect: number };
type Session = { id: string; title: string; activityType: string; scorePercent: number; earnedXP: number; completedAt?: string; correctAnswers?: number; totalQuestions?: number };
type Challenge = { id: string; title: string; description: string; current: number; target: number; progressPercent: number; completed: boolean; awarded: boolean };
type Overview = {
  language: { id: string; name: string; flag?: string };
  level?: string;
  mastery: Topic[];
  weakTopics: Array<{ topic: string; masteryPercent: number }>;
  recurringErrors: Array<{ topic: string; incorrect: number; ratio?: number; accuracyPercent?: number }>;
  totals: { answers: number; correct: number; accuracyPercent: number; sessions: number; studyDays: number; completedLessons: number };
  levelInfo: { level: number; progressPercent?: number; xpInLevel?: number; xpForNextLevel?: number };
  totalXP: number;
  currentStreak: number;
  weeklyActivity: Array<{ date: string; sessions: number; xp: number; active: boolean }>;
  recentSessions: Session[];
  recentMistakes: Array<{ question?: string; topic?: string; studentAnswer?: unknown; correctAnswer?: unknown; answeredAt?: string }>;
  achievements: { unlocked: number; total: number };
  weeklyChallenges: Challenge[];
};

function ProgressPage() {
  const query = useQuery({ queryKey: ["progress-overview"], queryFn: () => apiGet<Overview>("/progress/overview"), retry: 0 });
  if (query.isLoading) return <Loading label="Analisando seu progresso..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const data = query.data!;
  const maxXp = Math.max(1, ...data.weeklyActivity.map((d) => d.xp));

  return (
    <div>
      <PageHeader
        title="Meu progresso"
        subtitle={`Acompanhe sua evolução em ${data.language.name} — nível ${data.level || "—"}`}
        icon={<BarChart3 className="h-5 w-5" />}
        actions={<Link to="/achievements" className="rounded-xl border bg-white px-4 py-2 text-sm font-semibold text-slate-700"><Award className="mr-1 inline h-4 w-4" /> Conquistas ({data.achievements.unlocked}/{data.achievements.total})</Link>}
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="XP total" value={data.totalXP} hint={`Nível ${data.levelInfo.level}`} icon={<Star className="h-4 w-4" />} />
        <StatCard label="Sequência atual" value={`${data.currentStreak} dias`} icon={<Flame className="h-4 w-4" />} />
        <StatCard label="Precisão" value={`${data.totals.accuracyPercent}%`} hint={`${data.totals.correct}/${data.totals.answers} respostas corretas`} icon={<CheckCircle2 className="h-4 w-4" />} />
        <StatCard label="Sessões" value={data.totals.sessions} hint={`${data.totals.completedLessons} lições · ${data.totals.studyDays} dias de estudo`} icon={<Activity className="h-4 w-4" />} />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <div className="space-y-5 xl:col-span-2">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 font-bold text-slate-900">Atividade dos últimos 7 dias</h2>
            <div className="flex h-40 items-end gap-2">
              {data.weeklyActivity.map((day) => (
                <div key={day.date} className="flex flex-1 flex-col items-center gap-1">
                  <span className="text-[10px] font-semibold text-slate-500">{day.xp > 0 ? `${day.xp} XP` : ""}</span>
                  <div className="flex h-28 w-full items-end justify-center rounded-t-lg bg-slate-100">
                    <div className={`w-full rounded-t-lg transition-all ${day.active ? "bg-primary" : "bg-transparent"}`} style={{ height: `${Math.max(day.active ? 10 : 0, (day.xp / maxXp) * 100)}%` }} title={`${day.sessions} sessão(ões)`} />
                  </div>
                  <span className="text-[10px] text-slate-500">{day.date.slice(8, 10)}/{day.date.slice(5, 7)}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-1 flex items-center gap-2 font-bold text-slate-900"><TrendingUp className="h-4 w-4 text-primary" /> Domínio por tópico</h2>
            <p className="mb-4 text-xs text-slate-500">Calculado de forma adaptativa a partir dos seus acertos e erros.</p>
            {data.mastery.length === 0 ? (
              <EmptyState title="Sem dados de domínio ainda" description="Complete lições ou práticas para começar a mapear seus pontos fortes." />
            ) : (
              <div className="space-y-3">
                {data.mastery.map((topic) => (
                  <div key={topic.topic}>
                    <div className="mb-1 flex justify-between text-sm">
                      <span className="font-semibold text-slate-700">{topic.topic}</span>
                      <span className="text-slate-500">{topic.masteryPercent}% · {topic.correct}/{topic.attempts}</span>
                    </div>
                    <ProgressBar value={topic.masteryPercent} barClassName={topic.masteryPercent < 65 ? "bg-amber-500" : topic.masteryPercent >= 80 ? "bg-emerald-500" : "bg-primary"} />
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 font-bold text-slate-900">Sessões recentes</h2>
            {data.recentSessions.length === 0 ? <p className="text-sm text-slate-500">Nenhuma sessão concluída ainda.</p> : (
              <div className="space-y-2">
                {data.recentSessions.map((session) => (
                  <div key={session.id} className="flex items-center justify-between gap-3 rounded-xl border p-3 text-sm">
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-slate-800">{session.title}</p>
                      <p className="text-xs text-slate-400">{formatDateTime(session.completedAt)} · {session.activityType}</p>
                    </div>
                    <div className="flex shrink-0 items-center gap-2">
                      <Badge>{session.scorePercent}%</Badge>
                      <span className="font-bold text-emerald-600">+{session.earnedXP} XP</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        <div className="space-y-5">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 font-bold text-slate-900">Desafios da semana</h2>
            <div className="space-y-3">
              {data.weeklyChallenges.map((challenge) => (
                <div key={challenge.id} className="rounded-xl bg-slate-50 p-3">
                  <div className="mb-1 flex justify-between text-sm">
                    <span className="font-semibold text-slate-800">{challenge.title}</span>
                    <span className="text-xs font-bold text-slate-500">{challenge.current}/{challenge.target}</span>
                  </div>
                  <p className="mb-2 text-xs text-slate-500">{challenge.description}</p>
                  <ProgressBar value={challenge.progressPercent} barClassName={challenge.completed ? "bg-emerald-500" : "bg-violet-500"} />
                  {challenge.awarded && <p className="mt-1 text-[11px] font-semibold text-emerald-600">Recompensa recebida ✓</p>}
                </div>
              ))}
            </div>
          </div>

          {data.recurringErrors.length > 0 && (
            <div className="rounded-2xl border border-amber-200 bg-amber-50 p-5">
              <h2 className="font-bold text-amber-900">Erros recorrentes</h2>
              <div className="mt-2 space-y-2">
                {data.recurringErrors.map((err) => (
                  <div key={err.topic} className="rounded-xl bg-white/70 p-3 text-sm">
                    <p className="font-semibold text-amber-900">{err.topic}</p>
                    <p className="text-xs text-amber-800">{err.incorrect} erro(s) recente(s)</p>
                  </div>
                ))}
              </div>
              <Link to="/practice" className="mt-3 inline-block rounded-xl bg-amber-900 px-4 py-2 text-xs font-bold text-white">Praticar esses tópicos</Link>
            </div>
          )}

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 flex items-center gap-2 font-bold text-slate-900"><Clock className="h-4 w-4 text-primary" /> Erros recentes</h2>
            {data.recentMistakes.length === 0 ? <p className="text-sm text-slate-500">Nenhum erro recente registrado. Muito bem!</p> : (
              <div className="space-y-2">
                {data.recentMistakes.slice(0, 4).map((mistake, index) => (
                  <div key={index} className="rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
                    <p className="font-semibold text-slate-800">{mistake.topic}</p>
                    <p className="mt-1">{mistake.question}</p>
                    <p className="mt-1 text-emerald-700">Resposta: {String(mistake.correctAnswer ?? "—")}</p>
                    <p className="text-slate-400">{mistake.answeredAt ? formatDate(mistake.answeredAt) : ""}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/progress")({ component: ProgressPage });
