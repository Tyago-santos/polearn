import { useState } from "react";
import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { BookOpen, CheckCircle2, Clock, Compass } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader } from "@/components/ui-helpers";

type ReadingText = { id: string; title: string; description?: string; level: string; topic?: string; estimatedMinutes?: number; questionCount: number; completed: boolean; bestScore?: number | null };
type ReadingList = { language: { id: string; name: string; flag?: string }; availableLevels: string[]; texts: ReadingText[] };

function ReadingListPage() {
  const [level, setLevel] = useState("");
  const query = useQuery({
    queryKey: ["reading-list", level],
    queryFn: () => apiGet<ReadingList>(`/reading${level ? `?level=${level}` : ""}`),
  });

  if (query.isLoading) return <Loading label="Carregando textos..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const data = query.data!;

  return (
    <div>
      <PageHeader
        title="Leitura"
        subtitle={`Leia textos em ${data.language.name}, amplie vocabulário com o glossário e responda perguntas de interpretação.`}
        icon={<Compass className="h-5 w-5" />}
      />
      <div className="mb-5 flex flex-wrap gap-2">
        <button onClick={() => setLevel("")} className={`rounded-xl border px-4 py-2 text-sm font-bold ${level === "" ? "border-primary bg-primary text-white" : "bg-white text-slate-600"}`}>Todos</button>
        {data.availableLevels.map((lv) => (
          <button key={lv} onClick={() => setLevel(lv)} className={`rounded-xl border px-4 py-2 text-sm font-bold ${level === lv ? "border-primary bg-primary text-white" : "bg-white text-slate-600"}`}>{lv}</button>
        ))}
      </div>
      {data.texts.length === 0 ? (
        <EmptyState title="Nenhum texto neste nível" description="Escolha outro nível ou pratique com o Professor IA." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {data.texts.map((text) => (
            <Link key={text.id} to="/reading/$textId" params={{ textId: text.id }} className="group flex flex-col rounded-2xl border bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md">
              <div className="mb-3 flex items-center justify-between">
                <Badge>{text.level}</Badge>
                {text.completed && <span className="flex items-center gap-1 text-xs font-bold text-emerald-600"><CheckCircle2 className="h-4 w-4" /> {text.bestScore}%</span>}
              </div>
              <h2 className="text-lg font-extrabold text-slate-900 group-hover:text-primary">{text.title}</h2>
              <p className="mt-1 flex-1 text-sm text-slate-500">{text.description}</p>
              <div className="mt-4 flex items-center justify-between text-xs font-medium text-slate-500">
                <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {text.estimatedMinutes || 8} min</span>
                <span className="flex items-center gap-1"><BookOpen className="h-3.5 w-3.5" /> {text.questionCount} perguntas</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export const Route = createFileRoute("/reading/")({ component: ReadingListPage });
