import { useState } from "react";
import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { BookOpen, CheckCircle2, Clock, Lock } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { useMe } from "@/hooks/useMe";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader, ProgressBar } from "@/components/ui-helpers";

type Lesson = {
  id: string;
  title: string;
  description?: string;
  level: string;
  topic?: string;
  estimatedMinutes?: number;
  exerciseCount: number;
  completed: boolean;
  bestScore?: number | null;
};
type LessonsResponse = {
  language: { id: string; name: string; flag?: string };
  levels: Array<{ level: string; total: number; completed: number; available: boolean }>;
  lessons: Lesson[];
  totalLessons: number;
  completedLessons: number;
};

function LearnPage() {
  const me = useMe();
  const [level, setLevel] = useState<string | null>(null);
  const activeLevel = level || me.data?.currentLevel || "A1";
  const lessonsQuery = useQuery({
    queryKey: ["lessons", activeLevel],
    queryFn: () => apiGet<LessonsResponse>(`/lessons?level=${activeLevel}`),
    enabled: Boolean(me.data?.activeLanguageId),
  });

  if (me.isLoading || lessonsQuery.isLoading) return <Loading label="Carregando trilha..." />;
  if (lessonsQuery.isError) return <ErrorBox message={errorMessage(lessonsQuery.error)} onRetry={() => lessonsQuery.refetch()} />;
  const data = lessonsQuery.data;
  if (!data) return null;

  return (
    <div>
      <PageHeader
        title={`Aprender ${data.language.name}`}
        subtitle="Siga a trilha por níveis CEFR: lições curtas com teoria, exemplos e exercícios interativos."
        icon={<BookOpen className="h-5 w-5" />}
      />

      <div className="mb-5 flex flex-wrap gap-2">
        {(data.levels || []).map((item) => (
          <button
            key={item.level}
            onClick={() => setLevel(item.level)}
            className={`rounded-xl border px-4 py-2 text-sm font-bold transition ${
              activeLevel === item.level ? "border-primary bg-primary text-white" : "bg-white text-slate-600 hover:border-primary/40"
            }`}
          >
            {item.level} <span className="ml-1 text-xs font-medium opacity-80">{item.completed}/{item.total}</span>
          </button>
        ))}
      </div>

      <div className="mb-5 rounded-2xl border bg-white p-4 shadow-sm">
        <div className="mb-2 flex justify-between text-sm font-semibold text-slate-600">
          <span>Progresso em {activeLevel}</span>
          <span>{data.completedLessons}/{data.totalLessons} lições</span>
        </div>
        <ProgressBar value={data.totalLessons ? (data.completedLessons / data.totalLessons) * 100 : 0} />
      </div>

      {data.lessons.length === 0 ? (
        <EmptyState
          title="Ainda não há lições neste nível"
          description="Escolha outro nível acima ou pratique com exercícios gerados por IA."
          action={<Link to="/practice" className="rounded-xl bg-primary px-4 py-2 text-sm font-bold text-white">Ir para prática</Link>}
        />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {data.lessons.map((lesson) => (
            <Link
              key={lesson.id}
              to="/lessons/$lessonId"
              params={{ lessonId: lesson.id }}
              className="group flex flex-col rounded-2xl border bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md"
            >
              <div className="mb-3 flex items-center justify-between">
                <Badge className={lesson.completed ? "bg-emerald-100 text-emerald-800" : "bg-sky-100 text-sky-800"}>{lesson.level}</Badge>
                {lesson.completed ? (
                  <span className="flex items-center gap-1 text-xs font-bold text-emerald-600"><CheckCircle2 className="h-4 w-4" /> Concluída</span>
                ) : (
                  <span className="flex items-center gap-1 text-xs text-slate-400"><Lock className="h-3.5 w-3.5" /> Disponível</span>
                )}
              </div>
              <h2 className="text-lg font-extrabold text-slate-900 group-hover:text-primary">{lesson.title}</h2>
              <p className="mt-1 flex-1 text-sm text-slate-500">{lesson.description}</p>
              <div className="mt-4 flex items-center justify-between text-xs font-medium text-slate-500">
                <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {lesson.estimatedMinutes || 10} min</span>
                <span>{lesson.exerciseCount} exercícios</span>
              </div>
              {lesson.completed && lesson.bestScore !== null && lesson.bestScore !== undefined && (
                <p className="mt-2 text-xs font-semibold text-emerald-600">Melhor nota: {lesson.bestScore}%</p>
              )}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export const Route = createFileRoute("/learn")({ component: LearnPage });
