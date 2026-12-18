import { Award, Sparkles, TrendingUp } from "lucide-react";
import type { MasteryChange, XpBreakdown } from "@/lib/types";
import { ProgressBar, Badge } from "@/components/ui-helpers";

export function XpResult({ xp, mastery }: { xp?: XpBreakdown | null; mastery?: MasteryChange[] }) {
  if (!xp) return null;
  return (
    <div className="space-y-4 rounded-2xl border bg-white p-5 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-lg font-extrabold text-slate-900">
          <Sparkles className="h-5 w-5 text-amber-500" /> +{xp.xpEarned} XP
        </div>
        <div className="flex flex-wrap gap-2">
          {xp.leveledUp && <Badge className="bg-amber-100 text-amber-800">Subiu de nível! Nível {xp.level}</Badge>}
          {xp.dailyGoalCompleted && <Badge className="bg-emerald-100 text-emerald-800">Meta diária concluída</Badge>}
          {(xp.challengesCompleted || []).map((id) => (
            <Badge key={id} className="bg-violet-100 text-violet-800">Desafio semanal: {id}</Badge>
          ))}
        </div>
      </div>
      <div className="grid gap-2 text-sm text-slate-600 sm:grid-cols-3">
        <div>Base: <strong className="text-slate-900">{xp.baseXP} XP</strong></div>
        <div>Total acumulado: <strong className="text-slate-900">{xp.totalXP} XP</strong></div>
        <div>Sequência: <strong className="text-slate-900">{xp.streak ?? 0} dia(s)</strong></div>
      </div>
      {(xp.newAchievements || []).length > 0 && (
        <div className="rounded-xl bg-amber-50 p-3">
          <p className="mb-2 flex items-center gap-2 text-sm font-bold text-amber-900">
            <Award className="h-4 w-4" /> Novas conquistas
          </p>
          <div className="flex flex-wrap gap-2">
            {xp.newAchievements!.map((item) => (
              <Badge key={item.id} className="bg-white text-amber-900">
                {item.title || item.name || item.id} {item.xpReward ? `(+${item.xpReward} XP)` : ""}
              </Badge>
            ))}
          </div>
        </div>
      )}
      {(mastery || []).length > 0 && (
        <div className="space-y-2">
          <p className="flex items-center gap-2 text-sm font-bold text-slate-700">
            <TrendingUp className="h-4 w-4" /> Domínio por tópico
          </p>
          {mastery!.map((item) => (
            <div key={item.topic} className="text-sm">
              <div className="mb-1 flex justify-between">
                <span className="font-medium text-slate-700">{item.topic}</span>
                <span className={item.delta >= 0 ? "text-emerald-600" : "text-rose-600"}>
                  {item.before}% → {item.after}% ({item.delta >= 0 ? "+" : ""}{item.delta})
                </span>
              </div>
              <ProgressBar value={item.after} />
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
