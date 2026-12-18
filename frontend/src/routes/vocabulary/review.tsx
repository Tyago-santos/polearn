import { useState } from "react";
import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Eye, RotateCcw, Sparkles } from "lucide-react";
import { apiGet, apiPost, errorMessage } from "@/services/api";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader, ProgressBar } from "@/components/ui-helpers";
import { XpResult } from "@/features/gamification/XpResult";
import type { XpBreakdown } from "@/lib/types";
import { formatDateTime } from "@/lib/format";

type Card = {
  id: string;
  vocabularyId: string;
  word: string;
  translation: string;
  pronunciation?: string;
  definition?: string;
  examples?: string[];
  level?: string;
  masteryLevel?: number;
  repetitions?: number;
  nextReviewAt?: string | null;
};
type ReviewData = { languageId: string; cards: Card[]; totalDue: number; totalSaved: number; nextReviewAt?: string | null; xpForCompletion: number };

const GRADES = [
  { id: "again", label: "De novo", hint: "Não lembrei", className: "bg-rose-100 text-rose-800 hover:bg-rose-200" },
  { id: "hard", label: "Difícil", hint: "Lembrei com esforço", className: "bg-amber-100 text-amber-800 hover:bg-amber-200" },
  { id: "good", label: "Bom", hint: "Lembrei", className: "bg-sky-100 text-sky-800 hover:bg-sky-200" },
  { id: "easy", label: "Fácil", hint: "Lembrei na hora", className: "bg-emerald-100 text-emerald-800 hover:bg-emerald-200" },
];

function VocabularyReviewPage() {
  const queryClient = useQueryClient();
  const reviewQuery = useQuery({ queryKey: ["vocabulary-review"], queryFn: () => apiGet<ReviewData>("/vocabulary/review") });
  const [index, setIndex] = useState(0);
  const [revealed, setRevealed] = useState(false);
  const [reviewedCount, setReviewedCount] = useState(0);
  const [grading, setGrading] = useState(false);
  const [finished, setFinished] = useState<{ xp?: XpBreakdown | null; awarded?: boolean } | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submitGrade(card: Card, gradeId: string) {
    setError(null); setGrading(true);
    try {
      await apiPost(`/vocabulary/items/${card.vocabularyId}/review`, { grade: gradeId });
      const nextCount = reviewedCount + 1;
      setReviewedCount(nextCount);
      setRevealed(false);
      setIndex((i) => i + 1);
      if (index + 1 >= (reviewQuery.data?.cards.length || 0)) {
        const completion = await apiPost<{ xpAwardedForReview: boolean; xp?: XpBreakdown; xpEarned?: number }>("/vocabulary/review/complete", {
          languageId: reviewQuery.data?.languageId,
          reviewedCount: nextCount,
        });
        const xp = completion.xp ?? (completion.xpEarned !== undefined ? { baseXP: 15, xpEarned: completion.xpEarned, totalXP: 0 } : null);
        setFinished({ xp, awarded: completion.xpAwardedForReview });
        await queryClient.invalidateQueries({ queryKey: ["vocabulary-review"] });
        await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
        await queryClient.invalidateQueries({ queryKey: ["me"] });
      }
    } catch (err) { setError(errorMessage(err)); } finally { setGrading(false); }
  }

  async function restart() {
    setFinished(null); setIndex(0); setReviewedCount(0); setRevealed(false); setError(null);
    await reviewQuery.refetch();
  }

  if (reviewQuery.isLoading) return <Loading label="Carregando cartões..." />;
  if (reviewQuery.isError) return <ErrorBox message={errorMessage(reviewQuery.error)} onRetry={() => reviewQuery.refetch()} />;
  const data = reviewQuery.data!;

  if (finished || index >= data.cards.length) {
    const total = data.totalDue || data.cards.length;
    return (
      <div>
        <PageHeader title="Revisão concluída" subtitle="A repetição espaçada agenda automaticamente a próxima revisão de cada palavra." icon={<CheckCircle2 className="h-5 w-5" />} />
        <div className="mx-auto max-w-xl space-y-4">
          {finished?.xp && <XpResult xp={finished.xp} />}
          {finished && !finished.awarded && <p className="rounded-xl bg-slate-100 p-3 text-sm text-slate-600">Você já recebeu o XP de revisão de hoje. O que importa é manter o hábito! 💪</p>}
          <div className="rounded-2xl border bg-white p-5 text-sm text-slate-600 shadow-sm">
            <p>Cartões revisados: <strong>{reviewedCount || total}</strong></p>
            {data.nextReviewAt && <p className="mt-1">Próxima revisão agendada para: <strong>{formatDateTime(data.nextReviewAt)}</strong></p>}
          </div>
          <div className="flex gap-2">
            <button onClick={restart} className="inline-flex items-center gap-2 rounded-xl border bg-white px-4 py-2 text-sm font-semibold"><RotateCcw className="h-4 w-4" /> Verificar pendentes</button>
            <Link to="/vocabulary" className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2 text-sm font-bold text-white"><ArrowLeft className="h-4 w-4" /> Voltar ao vocabulário</Link>
          </div>
        </div>
      </div>
    );
  }

  if (data.cards.length === 0) {
    return (
      <div>
        <PageHeader title="Revisão de vocabulário" subtitle="Flashcards com repetição espaçada (SM-2)" icon={<Sparkles className="h-5 w-5" />} />
        <EmptyState
          title="Nenhum cartão para revisar agora 🎉"
          description={data.totalSaved === 0 ? "Salve palavras no vocabulário para começar a revisar." : data.nextReviewAt ? `Próxima revisão: ${formatDateTime(data.nextReviewAt)}` : "Você revisou tudo o que estava devido."}
          action={<Link to="/vocabulary" className="rounded-xl bg-primary px-4 py-2 text-sm font-bold text-white">Ir para o vocabulário</Link>}
        />
      </div>
    );
  }

  const card = data.cards[index];
  const progress = (index / data.cards.length) * 100;

  return (
    <div>
      <Link to="/vocabulary" className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-primary">
        <ArrowLeft className="h-4 w-4" /> Vocabulário
      </Link>
      <PageHeader title="Revisão de vocabulário" subtitle={`${index + 1} de ${data.cards.length} cartões · +${data.xpForCompletion} XP ao concluir a revisão do dia`} icon={<Sparkles className="h-5 w-5" />} />
      <div className="mx-auto max-w-2xl">
        <div className="mb-4"><ProgressBar value={progress} /></div>
        <div className="rounded-3xl border bg-white p-8 text-center shadow-sm">
          <div className="mb-2 flex justify-center gap-2">
            <Badge>{card.level || "A1"}</Badge>
            <Badge>Domínio {card.masteryLevel ?? 0}%</Badge>
          </div>
          <p className="mt-4 text-4xl font-extrabold text-slate-900">{card.word}</p>
          {card.pronunciation && <p className="mt-1 text-sm text-slate-400">{card.pronunciation}</p>}

          {!revealed ? (
            <button onClick={() => setRevealed(true)} className="mt-8 inline-flex items-center gap-2 rounded-xl bg-primary px-6 py-3 font-bold text-white">
              <Eye className="h-5 w-5" /> Mostrar resposta
            </button>
          ) : (
            <div className="mt-6 border-t pt-6">
              <p className="text-2xl font-bold text-primary">{card.translation}</p>
              {card.definition && <p className="mt-2 text-sm text-slate-600">{card.definition}</p>}
              {(card.examples || []).length > 0 && (
                <div className="mt-3 space-y-1 text-sm italic text-slate-500">
                  {(card.examples || []).map((example, i) => <p key={i}>“{example}”</p>)}
                </div>
              )}
              <div className="mt-7 grid grid-cols-2 gap-2 sm:grid-cols-4">
                {GRADES.map((option) => (
                  <button key={option.id} disabled={grading} onClick={() => submitGrade(card, option.id)} className={`rounded-xl px-3 py-3 text-sm font-bold disabled:opacity-50 ${option.className}`}>
                    {option.label}
                    <span className="mt-0.5 block text-[10px] font-medium opacity-80">{option.hint}</span>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
        {error && <div className="mt-4"><ErrorBox message={error} /></div>}
      </div>
    </div>
  );
}

export const Route = createFileRoute("/vocabulary/review")({ component: VocabularyReviewPage });
