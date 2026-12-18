import { useState } from "react";
import { Link, useParams , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Lightbulb, PenLine, Send, Sparkles } from "lucide-react";
import { apiGet, apiPost, errorMessage } from "@/services/api";
import { XpResult } from "@/features/gamification/XpResult";
import { Badge, ErrorBox, Loading, PageHeader, ProgressBar } from "@/components/ui-helpers";
import { scoreColor } from "@/lib/format";
import type { MasteryChange, XpBreakdown } from "@/lib/types";

type Prompt = { id: string; title: string; description?: string; type?: string; level: string; instructions?: string; prompt?: string; minWords: number; maxWords: number; topic?: string; estimatedMinutes?: number; tips?: string[]; completed: boolean; bestScore?: number | null; attempts: number };
type Evaluation = {
  grammarScore: number; vocabularyScore: number; spellingScore: number; structureScore: number; clarityScore: number; overallScore: number;
  correctedText: string; corrections: Array<{ original: string; suggestion: string; explanation: string; category?: string }>;
  suggestions: string[]; summary: string; wordCount?: number; meetsMinWords?: boolean; meetsMaxWords?: boolean;
};
type Submission = { id: string; content: string; evaluation?: Evaluation | null; overallScore?: number | null; wordCount?: number; createdAt?: string };
type Detail = { prompt: Prompt; latestSubmission?: Submission | null; submissionsCount: number; xpForSubmission: number };
type SubmitResult = { submission: { id: string; content: string; wordCount: number; overallScore: number; earnedXP: number; evaluation: Evaluation; createdAt: string }; xp: XpBreakdown; masteryChanges?: MasteryChange[]; remainingToday: number };

function countWords(value: string): number {
  return (value.trim().match(/[\p{L}\p{N}'’-]+/gu) || []).length;
}

function WritingPromptPage() {
  const { promptId } = useParams({ strict: false }) as { promptId: string };
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: ["writing-prompt", promptId], queryFn: () => apiGet<Detail>(`/writing/prompts/${promptId}`) });
  const [content, setContent] = useState("");
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit() {
    setError(null); setSubmitting(true);
    try {
      const data = await apiPost<SubmitResult>("/writing/submit", { promptId, content });
      setResult(data);
      await queryClient.invalidateQueries({ queryKey: ["writing-prompt", promptId] });
      await queryClient.invalidateQueries({ queryKey: ["writing-prompts"] });
      await queryClient.invalidateQueries({ queryKey: ["me"] });
    } catch (err) { setError(errorMessage(err)); } finally { setSubmitting(false); }
  }

  if (query.isLoading) return <Loading label="Carregando proposta..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const data = query.data!;
  const { prompt } = data;
  const words = countWords(content);
  const evaluation = result?.submission.evaluation || data.latestSubmission?.evaluation || null;

  return (
    <div>
      <Link to="/writing" className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-primary">
        <ArrowLeft className="h-4 w-4" /> Voltar para escrita
      </Link>
      <PageHeader
        title={prompt.title}
        subtitle={prompt.description}
        icon={<PenLine className="h-5 w-5" />}
        actions={<div className="flex gap-2"><Badge>{prompt.level}</Badge>{prompt.completed && <Badge className="bg-emerald-100 text-emerald-800"><CheckCircle2 className="h-3 w-3" /> Melhor nota: {prompt.bestScore}%</Badge>}</div>}
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-5 lg:col-span-2">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-2 text-lg font-bold text-slate-900">Proposta</h2>
            {prompt.instructions && <p className="text-sm text-slate-600">{prompt.instructions}</p>}
            {prompt.prompt && <p className="mt-3 whitespace-pre-line rounded-xl bg-slate-50 p-4 text-sm font-medium text-slate-800">{prompt.prompt}</p>}
            <p className="mt-3 text-xs text-slate-500">Extensão sugerida: {prompt.minWords} a {prompt.maxWords} palavras.</p>
          </div>

          {!result && (
            <div className="rounded-2xl border bg-white p-5 shadow-sm">
              <div className="mb-2 flex items-center justify-between">
                <label htmlFor="writing-content" className="font-bold text-slate-900">Sua redação</label>
                <span className={`text-xs font-semibold ${words < prompt.minWords ? "text-amber-600" : words > prompt.maxWords ? "text-rose-600" : "text-emerald-600"}`}>{words} palavras</span>
              </div>
              <textarea
                id="writing-content"
                value={content}
                onChange={(e) => setContent(e.target.value)}
                rows={10}
                placeholder="Escreva aqui sua redação no idioma estudado..."
                className="w-full resize-y rounded-xl border p-4 text-sm leading-relaxed outline-none focus:border-primary"
              />
              <div className="mt-2"><ProgressBar value={Math.min(100, (words / prompt.minWords) * 100)} barClassName={words < prompt.minWords ? "bg-amber-500" : "bg-emerald-500"} /></div>
              {error && <div className="mt-3"><ErrorBox message={error} /></div>}
              <button onClick={submit} disabled={submitting || content.trim().length < 10} className="mt-4 inline-flex items-center gap-2 rounded-xl bg-primary px-5 py-2.5 text-sm font-bold text-white disabled:opacity-40">
                <Send className="h-4 w-4" /> {submitting ? "Avaliando com IA..." : "Enviar para correção"}
              </button>
            </div>
          )}

          {result && (
            <>
              <div className="rounded-2xl border bg-white p-5 shadow-sm">
                <h2 className="mb-2 font-bold text-slate-900">Sua redação</h2>
                <p className="whitespace-pre-line rounded-xl bg-slate-50 p-4 text-sm text-slate-700">{result.submission.content}</p>
                {evaluation?.correctedText && (
                  <>
                    <h2 className="mb-2 mt-5 font-bold text-slate-900">Versão corrigida</h2>
                    <p className="whitespace-pre-line rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">{evaluation.correctedText}</p>
                  </>
                )}
              </div>
              <XpResult xp={result.xp} mastery={result.masteryChanges} />
            </>
          )}

          {evaluation && (
            <div className="space-y-5 rounded-2xl border bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-lg font-extrabold text-slate-900">Avaliação da IA</h2>
                <div className="text-right">
                  <p className={`text-3xl font-extrabold ${scoreColor(evaluation.overallScore)}`}>{evaluation.overallScore}%</p>
                  {evaluation.wordCount !== undefined && (
                    <p className="text-xs text-slate-400">{evaluation.wordCount} palavras {evaluation.meetsMinWords === false ? "· abaixo do mínimo" : ""}{evaluation.meetsMaxWords === false ? "· acima do máximo" : ""}</p>
                  )}
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
                {[
                  ["Gramática", evaluation.grammarScore],
                  ["Vocabulário", evaluation.vocabularyScore],
                  ["Ortografia", evaluation.spellingScore],
                  ["Estrutura", evaluation.structureScore],
                  ["Clareza", evaluation.clarityScore],
                ].map(([label, score]) => (
                  <div key={label as string} className="rounded-xl border p-3">
                    <div className="mb-1 flex justify-between text-xs font-semibold text-slate-600"><span>{label}</span><span>{score}%</span></div>
                    <ProgressBar value={score as number} />
                  </div>
                ))}
              </div>
              {evaluation.summary && <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-700">{evaluation.summary}</p>}
              {evaluation.corrections.length > 0 && (
                <div>
                  <h3 className="mb-2 font-bold text-rose-700">Correções</h3>
                  <div className="space-y-2">
                    {evaluation.corrections.map((item, i) => (
                      <div key={i} className="rounded-xl border border-rose-100 bg-rose-50/50 p-3 text-sm">
                        <p><span className="line-through text-rose-500">{item.original}</span> → <strong className="text-emerald-700">{item.suggestion}</strong> {item.category && <Badge className="ml-1">{item.category}</Badge>}</p>
                        <p className="mt-1 text-slate-600">{item.explanation}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              {evaluation.suggestions.length > 0 && (
                <div>
                  <h3 className="mb-1 flex items-center gap-2 font-bold text-slate-800"><Lightbulb className="h-4 w-4 text-amber-500" /> Sugestões</h3>
                  <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">{evaluation.suggestions.map((s, i) => <li key={i}>{s}</li>)}</ul>
                </div>
              )}
            </div>
          )}
        </div>

        <aside className="space-y-5">
          {(prompt.tips || []).length > 0 && (
            <div className="rounded-2xl border bg-white p-5 shadow-sm">
              <h2 className="flex items-center gap-2 font-bold text-slate-900"><Sparkles className="h-4 w-4 text-primary" /> Dicas</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600">{(prompt.tips || []).map((tip) => <li key={tip}>{tip}</li>)}</ul>
            </div>
          )}
          <div className="rounded-2xl border bg-white p-5 text-sm text-slate-600 shadow-sm">
            <p><strong>Recompensa:</strong> +{data.xpForSubmission} XP por envio</p>
            <p className="mt-1">Tentativas: {data.submissionsCount}</p>
            {result && <p className="mt-1 text-xs text-slate-400">Chamadas de IA restantes hoje: {result.remainingToday}</p>}
            {result && (
              <button onClick={() => { setResult(null); setContent(""); }} className="mt-3 w-full rounded-xl border px-4 py-2 text-sm font-semibold text-slate-700">
                Escrever nova versão
              </button>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/writing/$promptId")({ component: WritingPromptPage });
