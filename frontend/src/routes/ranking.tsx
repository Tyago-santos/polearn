import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Crown, Globe2, Medal, Trophy } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { useMe } from "@/hooks/useMe";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader } from "@/components/ui-helpers";
import { LEVELS } from "@/lib/format";

type Entry = { rank: number; userId: string; name: string; languageId?: string | null; level?: string | null; score: number; totalXP: number; isCurrentUser: boolean };
type Ranking = { period: string; entries: Entry[]; totalParticipants: number; currentUserRank: number | null };
type Language = { id: string; name: string; flag?: string };

const PERIODS = [
  { id: "total", label: "Geral" },
  { id: "weekly", label: "Semanal" },
  { id: "monthly", label: "Mensal" },
];

function RankingPage() {
  const me = useMe();
  const [period, setPeriod] = useState("weekly");
  const [languageId, setLanguageId] = useState("");
  const [level, setLevel] = useState("");
  const languagesQuery = useQuery({ queryKey: ["languages"], queryFn: () => apiGet<{ languages: Language[] }>("/languages") });
  const params = new URLSearchParams({ period });
  if (languageId) params.set("languageId", languageId);
  if (level) params.set("level", level);
  const rankingQuery = useQuery({ queryKey: ["ranking", params.toString()], queryFn: () => apiGet<Ranking>(`/ranking?${params.toString()}`) });

  if (rankingQuery.isLoading) return <Loading label="Carregando ranking..." />;
  if (rankingQuery.isError) return <ErrorBox message={errorMessage(rankingQuery.error)} onRetry={() => rankingQuery.refetch()} />;
  const data = rankingQuery.data!;
  const languages = languagesQuery.data?.languages || [];
  const top3 = data.entries.slice(0, 3);

  return (
    <div>
      <PageHeader
        title="Ranking"
        subtitle="Ranking validado no servidor: XP, conquistas e desafios são calculados com base em atividades reais."
        icon={<Trophy className="h-5 w-5" />}
        actions={data.currentUserRank ? <Badge className="bg-primary/10 text-primary">Sua posição: #{data.currentUserRank} de {data.totalParticipants}</Badge> : <Badge>Sua posição: fora do ranking</Badge>}
      />

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <div className="flex gap-1 rounded-xl border bg-white p-1">
          {PERIODS.map((p) => (
            <button key={p.id} onClick={() => setPeriod(p.id)} className={`rounded-lg px-4 py-1.5 text-sm font-bold ${period === p.id ? "bg-primary text-white" : "text-slate-600 hover:bg-slate-50"}`}>{p.label}</button>
          ))}
        </div>
        <select value={languageId} onChange={(e) => setLanguageId(e.target.value)} className="rounded-xl border bg-white px-3 py-2 text-sm font-semibold text-slate-700">
          <option value="">Todos os idiomas</option>
          {languages.map((lang) => <option key={lang.id} value={lang.id}>{lang.flag} {lang.name}</option>)}
        </select>
        <select value={level} onChange={(e) => setLevel(e.target.value)} className="rounded-xl border bg-white px-3 py-2 text-sm font-semibold text-slate-700">
          <option value="">Todos os níveis</option>
          {LEVELS.map((lv) => <option key={lv} value={lv}>{lv}</option>)}
        </select>
        <Badge><Globe2 className="h-3 w-3" /> {data.totalParticipants} participantes</Badge>
      </div>

      {data.entries.length === 0 ? (
        <EmptyState title="Ninguém no ranking ainda" description="Conclua atividades para ganhar XP e aparecer aqui. Você pode ser o primeiro!" />
      ) : (
        <>
          {top3.length >= 1 && (
            <div className="mb-6 grid gap-4 sm:grid-cols-3">
              {top3.map((entry) => (
                <div key={entry.userId} className={`rounded-2xl border p-5 text-center shadow-sm ${entry.rank === 1 ? "border-amber-300 bg-gradient-to-br from-amber-50 to-white" : "bg-white"} ${entry.isCurrentUser ? "ring-2 ring-primary/40" : ""}`}>
                  <div className="mx-auto mb-2 flex h-12 w-12 items-center justify-center rounded-full bg-slate-100 text-2xl">
                    {entry.rank === 1 ? <Crown className="h-6 w-6 text-amber-500" /> : <Medal className={`h-6 w-6 ${entry.rank === 2 ? "text-slate-400" : "text-amber-700"}`} />}
                  </div>
                  <p className="truncate font-extrabold text-slate-900">{entry.name}</p>
                  <p className="mt-0.5 text-xs text-slate-500">{entry.languageId?.toUpperCase()} · {entry.level}</p>
                  <p className="mt-2 text-2xl font-extrabold text-primary">{entry.score} XP</p>
                  {entry.isCurrentUser && <Badge className="mt-1 bg-primary/10 text-primary">Você</Badge>}
                </div>
              ))}
            </div>
          )}

          <div className="overflow-x-auto rounded-2xl border bg-white shadow-sm">
            <table className="w-full min-w-[620px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-400">
                <tr><th className="px-4 py-3">#</th><th className="px-4 py-3">Estudante</th><th className="px-4 py-3">Idioma</th><th className="px-4 py-3">Nível</th><th className="px-4 py-3 text-right">{period === "total" ? "XP total" : period === "weekly" ? "XP semanal" : "XP mensal"}</th></tr>
              </thead>
              <tbody>
                {data.entries.map((entry) => (
                  <tr key={entry.userId} className={`border-t ${entry.isCurrentUser ? "bg-primary/5 font-semibold" : ""}`}>
                    <td className="px-4 py-3 font-extrabold text-slate-700">{entry.rank}</td>
                    <td className="px-4 py-3">{entry.name} {entry.isCurrentUser && <Badge className="ml-1 bg-primary/10 text-primary">Você</Badge>}</td>
                    <td className="px-4 py-3">{entry.languageId ? entry.languageId.toUpperCase() : "—"}</td>
                    <td className="px-4 py-3">{entry.level || "—"}</td>
                    <td className="px-4 py-3 text-right font-bold text-primary">{entry.score} XP</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
      {me.data && (
        <p className="mt-4 text-center text-xs text-slate-400">Seu XP total: {me.data.totalXP} · O ranking é atualizado a cada atividade concluída.</p>
      )}
    </div>
  );
}

export const Route = createFileRoute("/ranking")({ component: RankingPage });
