import { useMemo, useState } from "react";
import { CheckCircle2, ChevronLeft, ChevronRight, RotateCcw, XCircle } from "lucide-react";
import type { Correction, Exercise, MasteryChange, XpBreakdown } from "@/lib/types";
import { answerToText } from "@/lib/format";
import { apiPost, errorMessage } from "@/services/api";
import { Badge, ErrorBox, ProgressBar } from "@/components/ui-helpers";
import { XpResult } from "@/features/gamification/XpResult";

type SubmitResponse = {
  total: number;
  correct: number;
  incorrect: number;
  scorePercent: number;
  corrections: Correction[];
  xp: XpBreakdown;
  masteryChanges?: MasteryChange[];
};

type Props = {
  sessionId: string;
  exercises: Exercise[];
  title?: string;
  onRestart?: () => void;
  extraResult?: React.ReactNode;
};

export function ExercisePlayer({ sessionId, exercises, title, onRestart, extraResult }: Props) {
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [result, setResult] = useState<SubmitResponse | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const current = exercises[index];

  const answeredCount = useMemo(
    () => exercises.filter((ex) => answers[ex.id] !== undefined && answers[ex.id] !== "").length,
    [answers, exercises],
  );

  if (!current && !result) return null;

  function setAnswer(value: unknown) {
    setAnswers((prev) => ({ ...prev, [current.id]: value }));
  }

  async function submit() {
    setError(null);
    setSubmitting(true);
    try {
      const payload = {
        answers: exercises.map((ex) => ({ exerciseId: ex.id, answer: answers[ex.id] ?? null })),
      };
      const data = await apiPost<SubmitResponse>(`/sessions/${sessionId}/submit`, payload);
      setResult(data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  if (result) {
    return (
      <div className="space-y-6">
        <div className="rounded-2xl border bg-white p-6 text-center shadow-sm">
          <p className="text-sm font-semibold uppercase tracking-wide text-slate-400">Resultado</p>
          <p className="mt-2 text-5xl font-extrabold text-slate-900">{result.scorePercent}%</p>
          <p className="mt-2 text-sm text-slate-600">
            {result.correct} de {result.total} corretas
          </p>
          <div className="mx-auto mt-4 max-w-sm">
            <ProgressBar value={result.scorePercent} />
          </div>
        </div>
        <XpResult xp={result.xp} mastery={result.masteryChanges} />
        {extraResult}
        <div className="space-y-3">
          <h3 className="text-lg font-bold text-slate-900">Correções e explicações</h3>
          {result.corrections.map((item, i) => (
            <div
              key={`${item.exerciseId ?? item.questionId ?? i}`}
              className={`rounded-xl border p-4 ${item.isCorrect ? "border-emerald-200 bg-emerald-50/50" : "border-rose-200 bg-rose-50/50"}`}
            >
              <div className="flex items-start gap-2">
                {item.isCorrect ? (
                  <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
                ) : (
                  <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                )}
                <div className="flex-1 text-sm">
                  <p className="font-semibold text-slate-800">{item.question || `Questão ${i + 1}`}</p>
                  <p className="mt-1 text-slate-600">
                    Sua resposta: <span className="font-medium">{answerToText(item.userAnswer)}</span>
                  </p>
                  {!item.isCorrect && (
                    <p className="text-slate-700">
                      Resposta correta: <span className="font-semibold">{answerToText(item.correctAnswer)}</span>
                    </p>
                  )}
                  {item.explanation && <p className="mt-1 text-slate-500">{item.explanation}</p>}
                </div>
              </div>
            </div>
          ))}
        </div>
        {onRestart && (
          <button
            onClick={onRestart}
            className="inline-flex items-center gap-2 rounded-xl border bg-white px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
          >
            <RotateCcw className="h-4 w-4" /> Praticar novamente
          </button>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-5 rounded-2xl border bg-white p-5 shadow-sm sm:p-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          {title && <p className="text-xs font-semibold uppercase tracking-wide text-primary">{title}</p>}
          <p className="text-sm font-semibold text-slate-600">
            Exercício {index + 1} de {exercises.length}
          </p>
        </div>
        <Badge>{answeredCount}/{exercises.length} respondidos</Badge>
      </div>
      <ProgressBar value={((index + 1) / exercises.length) * 100} />

      <ExerciseInput exercise={current} value={answers[current.id]} onChange={setAnswer} />

      {error && <ErrorBox message={error} />}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <button
          onClick={() => setIndex((i) => Math.max(0, i - 1))}
          disabled={index === 0}
          className="inline-flex items-center gap-1 rounded-xl border px-4 py-2 text-sm font-semibold text-slate-600 disabled:opacity-40"
        >
          <ChevronLeft className="h-4 w-4" /> Anterior
        </button>
        <div className="flex gap-2">
          {index < exercises.length - 1 ? (
            <button
              onClick={() => setIndex((i) => Math.min(exercises.length - 1, i + 1))}
              disabled={answers[current.id] === undefined || answers[current.id] === ""}
              className="inline-flex items-center gap-1 rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-white disabled:opacity-40"
            >
              Próximo <ChevronRight className="h-4 w-4" />
            </button>
          ) : (
            <button
              onClick={submit}
              disabled={submitting || answeredCount === 0}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2 text-sm font-bold text-white disabled:opacity-40"
            >
              {submitting ? "Enviando..." : "Finalizar e corrigir"}
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function ExerciseInput({
  exercise,
  value,
  onChange,
}: {
  exercise: Exercise;
  value: unknown;
  onChange: (value: unknown) => void;
}) {
  const [selectedWords, setSelectedWords] = useState<string[]>([]);
  const bank = useMemo(() => {
    if (exercise.type === "order_words") {
      const source = exercise.wordBank || exercise.options || String((exercise as Exercise & { question?: string }).question || "").split(" ");
      return source.filter((item) => !/[?.!]$/.test(item) || source.length > 4);
    }
    return [];
  }, [exercise]);

  if (exercise.type === "multiple_choice" || exercise.type === "identify_error" || exercise.type === "drag_drop") {
    return (
      <div>
        {exercise.context && <p className="mb-2 rounded-lg bg-slate-50 p-3 text-sm text-slate-700">{exercise.context}</p>}
        <p className="mb-4 text-lg font-semibold text-slate-900">{exercise.question}</p>
        <div className="grid gap-2">
          {(exercise.options || []).map((option) => (
            <button
              key={option}
              onClick={() => onChange(option)}
              className={`rounded-xl border px-4 py-3 text-left text-sm font-medium transition ${
                value === option ? "border-primary bg-primary/10 text-primary" : "hover:border-primary/40 hover:bg-slate-50"
              }`}
            >
              {option}
            </button>
          ))}
        </div>
      </div>
    );
  }

  if (exercise.type === "matching") {
    const pairs = exercise.pairs || [];
    const current = (value as Record<string, string>) || {};
    return (
      <div>
        <p className="mb-4 text-lg font-semibold text-slate-900">{exercise.question}</p>
        <div className="grid gap-3 sm:grid-cols-2">
          {pairs.map((pair) => (
            <label key={pair.left} className="flex items-center justify-between gap-3 rounded-xl border p-3 text-sm">
              <span className="font-semibold text-slate-800">{pair.left}</span>
              <select
                value={current[pair.left] || ""}
                onChange={(e) => onChange({ ...current, [pair.left]: e.target.value })}
                className="rounded-lg border bg-white px-2 py-1.5 text-sm"
              >
                <option value="">Selecione...</option>
                {(exercise.options || []).map((option) => (
                  <option key={option} value={option}>{option}</option>
                ))}
              </select>
            </label>
          ))}
        </div>
      </div>
    );
  }

  if (exercise.type === "order_words") {
    const words = Array.isArray(value) ? (value as string[]) : selectedWords;
    const available = [...bank];
    const remaining = [...available];
    for (const word of words) {
      const idx = remaining.indexOf(word);
      if (idx >= 0) remaining.splice(idx, 1);
    }
    function update(next: string[]) {
      setSelectedWords(next);
      onChange(next);
    }
    return (
      <div>
        <p className="mb-4 text-lg font-semibold text-slate-900">{exercise.question}</p>
        <div className="mb-4 flex min-h-14 flex-wrap gap-2 rounded-xl border-2 border-dashed bg-slate-50 p-3">
          {words.length === 0 && <span className="text-sm text-slate-400">Clique nas palavras para montar a frase...</span>}
          {words.map((word, i) => (
            <button
              key={`${word}-${i}`}
              onClick={() => update(words.filter((_, idx) => idx !== i))}
              className="rounded-lg bg-primary px-3 py-1.5 text-sm font-semibold text-white"
            >
              {word}
            </button>
          ))}
        </div>
        <div className="flex flex-wrap gap-2">
          {remaining.map((word, i) => (
            <button
              key={`${word}-${i}`}
              onClick={() => update([...words, word])}
              className="rounded-lg border bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:border-primary"
            >
              {word}
            </button>
          ))}
        </div>
      </div>
    );
  }

  // fill_blank, translate e demais tipos abertos
  return (
    <div>
      {exercise.context && <p className="mb-2 rounded-lg bg-slate-50 p-3 text-sm text-slate-700">{exercise.context}</p>}
      <p className="mb-4 text-lg font-semibold text-slate-900">{exercise.question}</p>
      <input
        value={typeof value === "string" ? value : ""}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Digite sua resposta..."
        className="w-full rounded-xl border px-4 py-3 text-base outline-none focus:border-primary"
        autoFocus
      />
    </div>
  );
}
