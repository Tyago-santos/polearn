import { useEffect, useRef, useState } from "react";
import { Link, useParams , createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, BookOpen, CheckCircle2, Clock, PlayCircle, Target } from "lucide-react";
import { apiGet, apiPost, errorMessage } from "@/services/api";
import { ExercisePlayer } from "@/features/learning/ExercisePlayer";
import { SimpleMarkdown } from "@/components/SimpleMarkdown";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader } from "@/components/ui-helpers";
import type { Exercise } from "@/lib/types";

type LessonDetail = {
  lesson: {
    id: string;
    title: string;
    level: string;
    description?: string;
    topic?: string;
    estimatedMinutes?: number;
    content: {
      introduction?: string;
      explanation?: string;
      examples?: Array<{ source: string; translation: string; note?: string }>;
      summary?: string;
    };
  };
  exercises: Exercise[];
  progress: { completed: boolean; bestScore?: number | null; attempts: number; completedAt?: string | null };
  xp: { perCorrect: number; lessonBonus: number };
};

type Started = { sessionId: string; exercises: Exercise[]; totalQuestions: number };

function LessonDetailPage() {
  const { lessonId } = useParams({ strict: false }) as { lessonId: string };
  const [session, setSession] = useState<Started | null>(null);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [runKey, setRunKey] = useState(0);
  const exerciseRef = useRef<HTMLDivElement | null>(null);
  const detailQuery = useQuery({
    queryKey: ["lesson", lessonId],
    queryFn: () => apiGet<LessonDetail>(`/lessons/${lessonId}`),
  });

  useEffect(() => {
    if (session && window.matchMedia("(max-width: 1279px)").matches) {
      exerciseRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [session]);

  if (detailQuery.isLoading) return <Loading label="Carregando lição..." />;
  if (detailQuery.isError) return <ErrorBox message={errorMessage(detailQuery.error)} onRetry={() => detailQuery.refetch()} />;
  const data = detailQuery.data!;
  const { lesson, progress } = data;
  const content = lesson.content || {};

  async function start() {
    setError(null);
    setStarting(true);
    try {
      const started = await apiPost<Started>(`/lessons/${lessonId}/start`);
      setSession(started);
      setRunKey((k) => k + 1);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setStarting(false);
    }
  }

  return (
    <div>
      <Link to="/learn" className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-primary">
        <ArrowLeft className="h-4 w-4" /> Voltar para lições
      </Link>
      <PageHeader
        title={lesson.title}
        subtitle={lesson.description}
        icon={<BookOpen className="h-5 w-5" />}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <Badge>{lesson.level}</Badge>
            <Badge><Clock className="h-3 w-3" /> {lesson.estimatedMinutes || 10} min</Badge>
            {progress.completed && <Badge className="bg-emerald-100 text-emerald-800"><CheckCircle2 className="h-3 w-3" /> Concluída · {progress.bestScore}%</Badge>}
          </div>
        }
      />

      <div className="grid gap-6 xl:grid-cols-5">
        <div className={`space-y-5 ${session ? "xl:col-span-2" : "xl:col-span-3"}`}>
          {content.introduction && (
            <section className="rounded-2xl border bg-white p-5 shadow-sm">
              <h2 className="mb-2 text-lg font-bold text-slate-900">Introdução</h2>
              <SimpleMarkdown text={content.introduction} className="text-sm text-slate-600" />
            </section>
          )}
          {content.explanation && (
            <section className="rounded-2xl border bg-white p-5 shadow-sm">
              <h2 className="mb-2 flex items-center gap-2 text-lg font-bold text-slate-900"><Target className="h-5 w-5 text-primary" /> Explicação</h2>
              <SimpleMarkdown text={content.explanation} className="text-sm text-slate-700" />
            </section>
          )}
          {(content.examples || []).length > 0 && (
            <section className="rounded-2xl border bg-white p-5 shadow-sm">
              <h2 className="mb-3 text-lg font-bold text-slate-900">Exemplos</h2>
              <div className="space-y-3">
                {(content.examples || []).map((example, index) => (
                  <div key={index} className="rounded-xl bg-slate-50 p-3">
                    <p className="font-bold text-slate-900">{example.source}</p>
                    <p className="text-sm text-slate-600">{example.translation}</p>
                    {example.note && <p className="mt-1 text-xs text-slate-500">{example.note}</p>}
                  </div>
                ))}
              </div>
            </section>
          )}
          {content.summary && (
            <section className="rounded-2xl border border-emerald-200 bg-emerald-50 p-5">
              <h2 className="mb-1 text-base font-bold text-emerald-900">Resumo</h2>
              <p className="text-sm text-emerald-800">{content.summary}</p>
            </section>
          )}
          <div className="rounded-2xl border bg-white p-5 text-sm text-slate-600 shadow-sm">
            <p><strong>{data.exercises.length} exercícios</strong> · +{data.xp.perCorrect} XP por acerto · +{data.xp.lessonBonus} XP ao concluir</p>
            {!session && (
              <button onClick={start} disabled={starting} className="mt-4 inline-flex items-center gap-2 rounded-xl bg-primary px-5 py-2.5 font-bold text-white disabled:opacity-50">
                <PlayCircle className="h-5 w-5" /> {starting ? "Preparando..." : progress.attempts > 0 ? "Tentar novamente" : "Começar exercícios"}
              </button>
            )}
            {error && <div className="mt-3"><ErrorBox message={error} /></div>}
          </div>
        </div>

        <div ref={exerciseRef} className={`scroll-mt-20 ${session ? "xl:col-span-3" : "xl:col-span-2"}`}>
          {session ? (
            <ExercisePlayer
              key={runKey}
              sessionId={session.sessionId}
              exercises={session.exercises}
              title={lesson.title}
              onRestart={start}
              extraResult={
                <div className="flex flex-wrap gap-2">
                  <Link to="/learn" className="rounded-xl bg-primary px-4 py-2 text-sm font-bold text-white">Voltar para trilha</Link>
                  <Link to="/practice" className="rounded-xl border bg-white px-4 py-2 text-sm font-semibold text-slate-700">Praticar mais</Link>
                </div>
              }
            />
          ) : (
            <EmptyState
              title="Pronto para praticar?"
              description="Clique em “Começar exercícios” para responder às atividades desta lição. O gabarito e as explicações aparecem só depois do envio."
            />
          )}
        </div>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/lessons/$lessonId")({ component: LessonDetailPage });
