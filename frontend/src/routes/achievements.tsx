import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { Award, Lock, Trophy } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { Badge, ErrorBox, Loading, PageHeader, ProgressBar, StatCard } from "@/components/ui-helpers";
import { formatDateTime } from "@/lib/format";

type Achievement = {
  id: string; title: string; description: string; icon: string; xpReward: number;
  current: number; target: number; progressPercent: number; unlocked: boolean; unlockedAt?: string | null;
};

const ICONS: Record<string, string> = {
  "first-lesson": "📘",
  "first-ai-chat": "🤖",
  "first-conversation": "💬",
  "words-10": "✏️",
  "streak-3": "🔥",
  "streak-7": "⚡",
  "flashcards-50": "🃏",
  "exercises-100": "🎯",
  "words-100": "📚",
  "week-complete": "🏆",
  "xp-500": "⭐",
};

function AchievementsPage() {
  const query = useQuery({ queryKey: ["achievements"], queryFn: () => apiGet<{ achievements: Achievement[] }>("/gamification/achievements") });
  if (query.isLoading) return <Loading label="Carregando conquistas..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const achievements = query.data!.achievements;
  const unlocked = achievements.filter((a) => a.unlocked);
  const points = unlocked.reduce((sum, a) => sum + a.xpReward, 0);

  return (
    <div>
      <PageHeader title="Conquistas" subtitle="Desbloqueie marcos estudando, mantendo a sequência e completando desafios." icon={<Award className="h-5 w-5" />} />
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <StatCard label="Desbloqueadas" value={`${unlocked.length}/${achievements.length}`} icon={<Trophy className="h-4 w-4" />} />
        <StatCard label="Bônus de conquistas" value={`+${points} XP`} hint="XP extra já creditado" />
        <StatCard label="Progresso" value={`${achievements.length ? Math.round((unlocked.length / achievements.length) * 100) : 0}%`} />
      </div>
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {achievements.map((achievement) => (
          <div key={achievement.id} className={`rounded-2xl border p-5 shadow-sm ${achievement.unlocked ? "border-amber-200 bg-gradient-to-br from-amber-50 to-white" : "bg-white opacity-90"}`}>
            <div className="flex items-start justify-between gap-2">
              <span className="text-3xl">{ICONS[achievement.id] || "🏅"}</span>
              <div className="flex items-center gap-1.5">
                <Badge className="bg-amber-100 text-amber-800">+{achievement.xpReward} XP</Badge>
                {achievement.unlocked ? <Badge className="bg-emerald-100 text-emerald-800">Desbloqueada</Badge> : <Lock className="h-4 w-4 text-slate-300" />}
              </div>
            </div>
            <h2 className="mt-3 font-extrabold text-slate-900">{achievement.title}</h2>
            <p className="mt-1 text-sm text-slate-500">{achievement.description}</p>
            <div className="mt-4">
              <div className="mb-1 flex justify-between text-xs font-semibold text-slate-500"><span>Progresso</span><span>{achievement.current}/{achievement.target}</span></div>
              <ProgressBar value={achievement.progressPercent} barClassName={achievement.unlocked ? "bg-amber-500" : "bg-slate-400"} />
            </div>
            {achievement.unlockedAt && <p className="mt-2 text-xs font-medium text-emerald-600">Conquistada em {formatDateTime(achievement.unlockedAt)}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}

export const Route = createFileRoute("/achievements")({ component: AchievementsPage });
