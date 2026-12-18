import { Link, useNavigate , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, MessageCircle, PlayCircle, Timer } from "lucide-react";
import { apiGet, apiPost, errorMessage } from "@/services/api";
import { Badge, ErrorBox, Loading, PageHeader } from "@/components/ui-helpers";
import { formatDateTime, scoreColor } from "@/lib/format";

type Scenario = {
  id: string;
  title: string;
  emoji?: string;
  description?: string;
  level: string;
  aiRole?: string;
  userRole?: string;
  goals?: string[];
  completed?: boolean;
};
type Session = { id: string; title: string; emoji?: string; status: string; startedAt?: string; completedAt?: string; overallScore?: number | null; messageCount: number };

function ConversationPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const scenariosQuery = useQuery({ queryKey: ["conversation-scenarios"], queryFn: () => apiGet<{ language: { id: string; name: string }; scenarios: Scenario[] }>("/conversation/scenarios") });
  const sessionsQuery = useQuery({ queryKey: ["conversation-sessions"], queryFn: () => apiGet<{ sessions: Session[] }>("/conversation/sessions") });

  async function start(scenarioId: string) {
    try {
      const data = await apiPost<{ session: { id: string } }>("/conversation/sessions", { scenarioId });
      await queryClient.invalidateQueries({ queryKey: ["conversation-sessions"] });
      navigate({ to: "/conversation/$sessionId", params: { sessionId: data.session.id } });
    } catch (err) { alert(errorMessage(err)); }
  }

  if (scenariosQuery.isLoading) return <Loading label="Carregando cenários..." />;
  if (scenariosQuery.isError) return <ErrorBox message={errorMessage(scenariosQuery.error)} onRetry={() => scenariosQuery.refetch()} />;
  const data = scenariosQuery.data!;

  return (
    <div>
      <PageHeader
        title="Conversação"
        subtitle={`Pratique diálogos reais em ${data.language.name} e receba avaliação de gramática e comunicação separadamente.`}
        icon={<MessageCircle className="h-5 w-5" />}
      />

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <div className="grid gap-4 md:grid-cols-2">
            {data.scenarios.map((scenario) => (
              <div key={scenario.id} className="flex flex-col rounded-2xl border bg-white p-5 shadow-sm">
                <div className="flex items-start justify-between gap-2">
                  <span className="text-3xl">{scenario.emoji || "💬"}</span>
                  <div className="flex gap-1.5">
                    <Badge>{scenario.level}</Badge>
                    {scenario.completed && <Badge className="bg-emerald-100 text-emerald-800">Concluído</Badge>}
                  </div>
                </div>
                <h2 className="mt-3 text-lg font-extrabold text-slate-900">{scenario.title}</h2>
                <p className="mt-1 flex-1 text-sm text-slate-500">{scenario.description}</p>
                {scenario.aiRole && <p className="mt-2 text-xs text-slate-500"><strong>Você:</strong> {scenario.userRole} · <strong>IA:</strong> {scenario.aiRole}</p>}
                <button onClick={() => start(scenario.id)} className="mt-4 inline-flex items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-white">
                  <PlayCircle className="h-4 w-4" /> Iniciar conversa
                </button>
              </div>
            ))}
          </div>
        </div>

        <aside>
          <div className="rounded-2xl border bg-white p-5 shadow-sm">
            <h2 className="mb-3 flex items-center gap-2 font-bold text-slate-900"><Timer className="h-4 w-4 text-primary" /> Histórico</h2>
            {sessionsQuery.isLoading ? <Loading /> : (sessionsQuery.data?.sessions || []).length === 0 ? (
              <p className="text-sm text-slate-500">Você ainda não praticou conversação.</p>
            ) : (
              <div className="space-y-2">
                {(sessionsQuery.data?.sessions || []).map((session) => (
                  <Link key={session.id} to="/conversation/$sessionId" params={{ sessionId: session.id }} className="flex items-center justify-between gap-2 rounded-xl border p-3 text-sm hover:border-primary/40">
                    <div className="min-w-0">
                      <p className="truncate font-semibold text-slate-800">{session.emoji} {session.title}</p>
                      <p className="text-xs text-slate-400">{session.status === "completed" ? formatDateTime(session.completedAt) : "Em andamento"} · {session.messageCount} mensagens</p>
                    </div>
                    <div className="text-right">
                      {session.overallScore !== null && session.overallScore !== undefined ? (
                        <span className={`font-extrabold ${scoreColor(session.overallScore)}`}>{session.overallScore}%</span>
                      ) : (
                        <ArrowRight className="h-4 w-4 text-slate-400" />
                      )}
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/conversation/")({ component: ConversationPage });
