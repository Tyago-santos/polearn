import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Clock, PenLine, Sparkles } from "lucide-react";
import { apiGet, errorMessage } from "@/services/api";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader } from "@/components/ui-helpers";

type Prompt = { id: string; title: string; description?: string; type?: string; level: string; minWords: number; maxWords: number; topic?: string; estimatedMinutes?: number; completed: boolean; bestScore?: number | null; attempts: number };
type PromptList = { language: { id: string; name: string; flag?: string }; availableLevels: string[]; prompts: Prompt[]; xpForSubmission: number };

function WritingListPage() {
  const query = useQuery({ queryKey: ["writing-prompts"], queryFn: () => apiGet<PromptList>("/writing/prompts") });
  if (query.isLoading) return <Loading label="Carregando propostas..." />;
  if (query.isError) return <ErrorBox message={errorMessage(query.error)} onRetry={() => query.refetch()} />;
  const data = query.data!;

  return (
    <div>
      <PageHeader
        title="Escrita"
        subtitle={`Produza textos em ${data.language.name} e receba correção detalhada com IA. +${data.xpForSubmission} XP por redação enviada.`}
        icon={<PenLine className="h-5 w-5" />}
      />
      {data.prompts.length === 0 ? (
        <EmptyState title="Nenhuma proposta de redação disponível" description="Em breve haverá novas atividades de escrita para este idioma." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {data.prompts.map((prompt) => (
            <Link key={prompt.id} to="/writing/$promptId" params={{ promptId: prompt.id }} className="group flex flex-col rounded-2xl border bg-white p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md">
              <div className="mb-3 flex items-center justify-between">
                <Badge>{prompt.level}</Badge>
                {prompt.completed ? <span className="flex items-center gap-1 text-xs font-bold text-emerald-600"><CheckCircle2 className="h-4 w-4" /> Melhor nota: {prompt.bestScore}%</span> : <Sparkles className="h-4 w-4 text-slate-300" />}
              </div>
              <h2 className="text-lg font-extrabold text-slate-900 group-hover:text-primary">{prompt.title}</h2>
              <p className="mt-1 flex-1 text-sm text-slate-500">{prompt.description}</p>
              <div className="mt-4 flex items-center justify-between text-xs font-medium text-slate-500">
                <span className="flex items-center gap-1"><Clock className="h-3.5 w-3.5" /> {prompt.estimatedMinutes || 10} min</span>
                <span>{prompt.minWords}–{prompt.maxWords} palavras</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

export const Route = createFileRoute("/writing/")({ component: WritingListPage });
