import { useState } from "react";
import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Clock, Headphones, Volume2 } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader } from "@/components/ui-helpers";

type ListeningItem = { id: string; title: string; description?: string; level: string; topic?: string; durationSeconds: number; accent?: string; hasAudio: boolean; questionCount: number; completed: boolean; bestScore?: number | null };
type ListeningList = { language: { id: string; name: string; flag?: string }; availableLevels: string[]; items: ListeningItem[] };

function ListeningListPage() {
  const [level, setLevel] = useState("");
  const query = useQuery({ queryKey: ["listening-list", level], queryFn: () => apiGet<ListeningList>(`/listening${level ? `?level=${level}` : ""}`) });

  if (query.isLoading) return <Loading label="Carregando áudios..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const data = query.data!;

  return (
    <div>
      <PageHeader
        title="Compreensão auditiva"
        subtitle={`Ouça diálogos e textos em ${data.language.name} (com narração por voz do navegador) e teste sua compreensão.`}
        icon={<Headphones className="h-5 w-5" />}
      />
      <div className="mb-5 flex flex-wrap gap-2">
        <button onClick={() => setLevel("")} className={`rounded-xl border px-4 py-2 text-sm font-bold ${level === "" ? "border-primary bg-primary text-white" : "bg-white text-slate-600"}`}>Todos</button>
        {data.availableLevels.map((lv) => (
          <button key={lv} onClick={() => setLevel(lv)} className={`rounded-xl border px-4 py-2 text-sm font-bold ${level === lv ? "border-primary bg-primary text-white" : "bg-white text-slate-600"}`}>{lv}</button>
        ))}
      </div>
      {data.items.length === 0 ? (
        <EmptyState title="Nenhum áudio neste nível" description="Escolha outro nível para praticar." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {data.items.map((item) => (
            <Link key={item.id} to="/listening/$itemId" params={{ itemId: item.id }} className="group flex flex-col rounded-2xl border bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md">
              <div className="mb-3 flex items-center justify-between">
                <span className="rounded-xl bg-sky-100 p-2 text-sky-700"><Volume2 className="h-5 w-5" /></span>
                <div className="flex gap-1.5">
                  <Badge>{item.level}</Badge>
                  {item.completed && <Badge className="bg-emerald-100 text-emerald-800"><CheckCircle2 className="h-3 w-3" /> {item.bestScore}%</Badge>}
                </div>
              </div>
              <h2 className="text-lg font-extrabold text-slate-900 group-hover:text-primary">{item.title}</h2>
              <p className="mt-1 flex-1 text-sm text-slate-500">{item.description}</p>
              <div className="mt-4 flex items-center justify-between text-xs font-medium text-slate-500">
                <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {item.durationSeconds}s</span>
                <span>{item.accent ? `Sotaque ${item.accent} · ` : ""}{item.questionCount} perguntas</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export const Route = createFileRoute("/listening/")({ component: ListeningListPage });
