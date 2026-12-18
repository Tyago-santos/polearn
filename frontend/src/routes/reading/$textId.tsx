import { useState } from "react";
import { Link, useParams , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, CheckCircle2, Compass, Languages, Sparkles, XCircle } from "lucide-react";
import { apiGet, apiPost, errorMessage } from "@/services/api";
import { XpResult } from "@/features/gamification/XpResult";
import { Badge, ErrorBox, Loading, PageHeader, ProgressBar } from "@/components/ui-helpers";
import { LEVELS, answerToText } from "@/lib/format";
import type { Correction, MasteryChange, XpBreakdown } from "@/lib/types";

type TextData = {
  id: string;
  title: string;
  description?: string;
  level: string;
  topic?: string;
  estimatedMinutes?: number;
  paragraphs: string[];
  glossary: Array<{ word: string; translation: string; definition?: string }>;
};
type Question = { id: string; question: string; options: string[] };
type Detail = {
  text: TextData;
  questions: Question[];
  progress: { completed: boolean; bestScore?: number | null; attempts: number };
  xp: { perCorrect: number; completionBonus: number };
};
type Adapted = { title: string; paragraphs: string[]; glossary: Array<{ word: string; translation: string }>; summary?: string; level: string; originalLevel?: string; adapted: boolean; warning?: string | null };
type SubmitResult = { textId: string; title: string; total: number; answered: number; correct: number; incorrect: number; scorePercent: number; corrections: Correction[]; xp: XpBreakdown; masteryChanges?: MasteryChange[]; progress: { completed: boolean; bestScore: number; attempts: number } };

function ReadingDetailPage() {
  const { textId } = useParams({ strict: false }) as { textId: string };
  const queryClient = useQueryClient();
  const query = useQuery({ queryKey: ["reading", textId], queryFn: () => apiGet<Detail>(`/reading/${textId}`) });
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [adaptLevel, setAdaptLevel] = useState("B1");
  const [adapted, setAdapted] = useState<Adapted | null>(null);
  const [adapting, setAdapting] = useState(false);

  async function adapt() {
    setError(null); setAdapting(true);
    try {
      const data = await apiPost<Adapted>(`/reading/${textId}/adapt`, { level: adaptLevel });
      setAdapted(data);
    } catch (err) { setError(errorMessage(err)); } finally { setAdapting(false); }
  }

  async function submit() {
    setError(null); setSubmitting(true);
    try {
      const data = await apiPost<SubmitResult>(`/reading/${textId}/submit`, { answers });
      setResult(data);
      await queryClient.invalidateQueries({ queryKey: ["reading-list"] });
      await queryClient.invalidateQueries({ queryKey: ["reading", textId] });
      await queryClient.invalidateQueries({ queryKey: ["me"] });
    } catch (err) { setError(errorMessage(err)); } finally { setSubmitting(false); }
  }

  if (query.isLoading) return <Loading label="Carregando texto..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const data = query.data!;
  const display = adapted || data.text;
  const answeredCount = data.questions.filter((q) => answers[q.id]).length;

  return (
    <div>
      <Link to="/reading" className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-primary">
        <ArrowLeft className="h-4 w-4" /> Voltar para leitura
      </Link>
      <PageHeader
        title={display.title}
        subtitle={data.text.description}
        icon={<Compass className="h-5 w-5" />}
        actions={<div className="flex flex-wrap gap-2"><Badge>{display.level}</Badge>{data.progress.completed && <Badge className="bg-emerald-100 text-emerald-800"><CheckCircle2 className="h-3 w-3" /> Concluído · {data.progress.bestScore}%</Badge>}</div>}
      />

      <div className="grid gap-6 xl:grid-cols-3">
        <article className="space-y-5 xl:col-span-2">
          {adapted && (
            <div className="rounded-xl border border-sky-200 bg-sky-50 p-4 text-sm text-sky-900">
              <p><strong>Texto adaptado para {adapted.level}.</strong> {adapted.summary}</p>
              {adapted.warning && <p className="mt-1 text-xs">{adapted.warning}</p>}
              {adapted.adapted && <button onClick={() => setAdapted(null)} className="mt-2 text-xs font-bold underline">Ver texto original</button>}
            </div>
          )}
          <div className="rounded-2xl border bg-white p-6 shadow-sm">
            {display.paragraphs.map((paragraph, index) => (
              <p key={index} className="mb-4 text-base leading-7 text-slate-700 last:mb-0">{paragraph}</p>
            ))}
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-2 text-lg font-bold text-slate-900">Glossário</h2>
            {(display.glossary || []).length === 0 ? <p className="text-sm text-slate-500">Sem termos no glossário.</p> : (
              <div className="grid gap-2 sm:grid-cols-2">
                {display.glossary.map((item) => (
                  <div key={item.word} className="rounded-xl bg-slate-50 p-3 text-sm">
                    <strong className="text-slate-800">{item.word}</strong> — <span className="text-primary">{item.translation}</span>
                    {"definition" in item && item.definition && <p className="mt-0.5 text-xs text-slate-500">{item.definition}</p>}
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 text-lg font-bold text-slate-900">Perguntas de interpretação</h2>
            <div className="space-y-4">
              {data.questions.map((q, index) => {
                const correction = result?.corrections.find((c) => c.questionId === q.id);
                const locked = Boolean(result);
                return (
                  <div key={q.id} className={`rounded-xl border p-4 ${correction ? (correction.isCorrect ? "border-emerald-200 bg-emerald-50/40" : "border-rose-200 bg-rose-50/40") : ""}`}>
                    <p className="font-semibold text-slate-800">{index + 1}. {q.question}</p>
                    <div className="mt-2 grid gap-2">
                      {q.options.map((option) => (
                        <label key={option} className={`flex cursor-pointer items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm ${answers[q.id] === option ? "border-primary bg-primary/5" : ""}`}>
                          <input
                            type="radio"
                            name={q.id}
                            value={option}
                            checked={answers[q.id] === option}
                            disabled={locked}
                            onChange={() => setAnswers((prev) => ({ ...prev, [q.id]: option }))}
                          />
                          {option}
                        </label>
                      ))}
                    </div>
                    {correction && (
                      <p className="mt-2 text-xs text-slate-600">
                        {correction.isCorrect ? <CheckCircle2 className="mr-1 inline h-4 w-4 text-emerald-600" /> : <XCircle className="mr-1 inline h-4 w-4 text-rose-600" />}
                        {!correction.isCorrect && <>Resposta correta: <strong>{answerToText(correction.correctAnswer)}</strong>. </>}
                        {correction.explanation}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
            {error && <div className="mt-3"><ErrorBox message={error} /></div>}
            {!result && (
              <button onClick={submit} disabled={submitting || answeredCount === 0} className="mt-4 rounded-xl bg-primary px-5 py-2.5 text-sm font-bold text-white disabled:opacity-40">
                {submitting ? "Corrigindo..." : `Enviar respostas (${answeredCount}/${data.questions.length})`}
              </button>
            )}
          </div>

          {result && (
            <div className="space-y-4">
              <div className="rounded-2xl border bg-white p-5 text-center shadow-sm">
                <p className="text-sm uppercase tracking-wide text-slate-400">Resultado</p>
                <p className="text-4xl font-extrabold text-slate-900">{result.scorePercent}%</p>
                <p className="text-sm text-slate-500">{result.correct} de {result.total} corretas</p>
                <div className="mx-auto mt-3 max-w-sm"><ProgressBar value={result.scorePercent} /></div>
              </div>
              <XpResult xp={result.xp} mastery={result.masteryChanges} />
            </div>
          )}
        </article>

        <aside className="space-y-5">
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="flex items-center gap-2 font-bold text-slate-900"><Languages className="h-4 w-4 text-primary" /> Adaptar com IA</h2>
            <p className="mt-1 text-xs text-slate-500">Reescreva o texto para outro nível CEFR mantendo o sentido.</p>
            <select value={adaptLevel} onChange={(e) => setAdaptLevel(e.target.value)} className="mt-3 w-full rounded-xl border bg-white px-3 py-2 text-sm">
              {LEVELS.map((lv) => <option key={lv} value={lv}>{lv}</option>)}
            </select>
            <button onClick={adapt} disabled={adapting} className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl bg-slate-900 px-3 py-2 text-sm font-bold text-white disabled:opacity-50">
              <Sparkles className="h-4 w-4" /> {adapting ? "Adaptando..." : "Adaptar texto"}
            </button>
          </div>
          <div className="rounded-2xl border bg-white p-5 text-sm text-slate-600 shadow-sm">
            <p><strong>{data.questions.length} perguntas</strong></p>
            <p className="mt-1">+{data.xp.perCorrect} XP por acerto · +{data.xp.completionBonus} XP ao concluir</p>
            {data.progress.completed && <p className="mt-2 text-xs font-semibold text-emerald-600">Melhor nota: {data.progress.bestScore}% em {data.progress.attempts} tentativa(s)</p>}
          </div>
        </aside>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/reading/$textId")({ component: ReadingDetailPage });
