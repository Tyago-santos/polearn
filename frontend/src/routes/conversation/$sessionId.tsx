import { useEffect, useRef, useState } from "react";
import { Link, useParams , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Bot, CheckCircle2, Flag, MessageCircle, Send, User } from "lucide-react";
import { apiGet, apiPost, errorMessage } from "@/services/api";
import { XpResult } from "@/features/gamification/XpResult";
import { Badge, ErrorBox, Loading, PageHeader, ProgressBar } from "@/components/ui-helpers";
import { formatDateTime, scoreColor } from "@/lib/format";
import type { MasteryChange, XpBreakdown } from "@/lib/types";

type Message = { id: string; role: "assistant" | "user"; content: string; createdAt?: string };
type Evaluation = {
  grammarScore: number;
  vocabularyScore: number;
  sentenceConstructionScore: number;
  communicationScore: number;
  overallScore: number;
  cefrEstimate?: string;
  strengths?: string[];
  grammarErrors?: Array<{ original: string; correction: string; explanation: string }>;
  communicationIssues?: string[];
  suggestions?: string[];
  summary?: string;
  perMessageFeedback?: Array<{ messageId?: string; content: string; grammarIssues: Array<{ original: string; correction: string; explanation: string }> }>;
};
type Session = {
  id: string;
  title: string;
  emoji?: string;
  level: string;
  description?: string;
  aiRole?: string;
  userRole?: string;
  goals?: string[];
  keyPhrases?: string[];
  status: string;
  completedAt?: string | null;
  messages: Message[];
  evaluation?: Evaluation | null;
  earnedXP?: number;
};
type EvaluateResponse = { session: Session; evaluation: Evaluation; alreadyCompleted: boolean; xp?: XpBreakdown | null; masteryChanges?: MasteryChange[] };

function ConversationSessionPage() {
  const { sessionId } = useParams({ strict: false }) as { sessionId: string };
  const queryClient = useQueryClient();
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<EvaluateResponse | null>(null);
  const endRef = useRef<HTMLDivElement | null>(null);

  const sessionQuery = useQuery({
    queryKey: ["conversation-session", sessionId],
    queryFn: () => apiGet<{ session: Session }>(`/conversation/sessions/${sessionId}`),
  });

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [sessionQuery.data?.session.messages.length, sending, result]);

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim()) return;
    setError(null); setSending(true);
    const text = input.trim(); setInput("");
    try {
      const data = await apiPost<{ session: Session }>(`/conversation/sessions/${sessionId}/messages`, { content: text });
      queryClient.setQueryData(["conversation-session", sessionId], { session: data.session });
    } catch (err) { setError(errorMessage(err)); setInput(text); } finally { setSending(false); }
  }

  async function evaluate() {
    setError(null); setEvaluating(true);
    try {
      const data = await apiPost<EvaluateResponse>(`/conversation/sessions/${sessionId}/evaluate`);
      setResult(data);
      queryClient.setQueryData(["conversation-session", sessionId], { session: data.session });
      await queryClient.invalidateQueries({ queryKey: ["me"] });
      await queryClient.invalidateQueries({ queryKey: ["conversation-scenarios"] });
      await queryClient.invalidateQueries({ queryKey: ["conversation-sessions"] });
    } catch (err) { setError(errorMessage(err)); } finally { setEvaluating(false); }
  }

  if (sessionQuery.isLoading) return <Loading label="Carregando conversa..." />;
  if (sessionQuery.isError) return <ErrorBox message={errorMessage(sessionQuery.error)} onRetry={() => sessionQuery.refetch()} />;
  const session = (result?.session || sessionQuery.data!.session) as Session;
  const evaluation = result?.evaluation || session.evaluation || null;
  const completed = session.status === "completed";
  const userMessages = session.messages.filter((m) => m.role === "user").length;

  return (
    <div>
      <Link to="/conversation" className="mb-4 inline-flex items-center gap-1 text-sm font-semibold text-slate-500 hover:text-primary">
        <ArrowLeft className="h-4 w-4" /> Cenários de conversação
      </Link>
      <PageHeader
        title={`${session.emoji || "💬"} ${session.title}`}
        subtitle={session.description}
        icon={<MessageCircle className="h-5 w-5" />}
        actions={<div className="flex gap-2"><Badge>{session.level}</Badge><Badge className={completed ? "bg-emerald-100 text-emerald-800" : "bg-sky-100 text-sky-800"}>{completed ? "Finalizada" : "Em andamento"}</Badge></div>}
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2">
          <div className="flex min-h-[65vh] flex-col rounded-2xl border bg-white shadow-sm">
            <div className="max-h-[55vh] flex-1 space-y-4 overflow-y-auto p-5">
              {session.messages.map((msg) => (
                <div key={msg.id} className={`flex gap-2 ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                  {msg.role === "assistant" && <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-violet-100 text-violet-700"><Bot className="h-4 w-4" /></div>}
                  <div className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm ${msg.role === "user" ? "bg-primary text-white" : "bg-slate-100 text-slate-800"}`}>
                    <p className="whitespace-pre-line">{msg.content}</p>
                    {msg.role === "assistant" && session.aiRole && <p className="mt-1 text-[10px] font-semibold uppercase tracking-wide text-slate-400">{session.aiRole}</p>}
                  </div>
                  {msg.role === "user" && <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-sky-100 text-sky-700"><User className="h-4 w-4" /></div>}
                </div>
              ))}
              {sending && <p className="text-xs text-slate-400">A IA está respondendo...</p>}
              <div ref={endRef} />
            </div>

            {error && <div className="px-5 pb-2"><ErrorBox message={error} /></div>}

            {!completed ? (
              <div className="border-t p-4">
                <form onSubmit={send} className="flex gap-2">
                  <input
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder="Escreva sua resposta no idioma estudado..."
                    className="flex-1 rounded-xl border px-4 py-2.5 text-sm outline-none focus:border-primary"
                  />
                  <button disabled={sending || !input.trim()} className="inline-flex items-center gap-1 rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-white disabled:opacity-40">
                    <Send className="h-4 w-4" /> Enviar
                  </button>
                </form>
                <div className="mt-3 flex flex-wrap items-center justify-between gap-2">
                  <p className="text-xs text-slate-400">{userMessages} mensagem(ns) sua(s) · ao menos 1 para finalizar</p>
                  <button onClick={evaluate} disabled={evaluating || userMessages === 0} className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-bold text-white disabled:opacity-40">
                    <Flag className="h-4 w-4" /> {evaluating ? "Avaliando..." : "Finalizar e avaliar"}
                  </button>
                </div>
              </div>
            ) : (
              <div className="border-t bg-emerald-50 p-4 text-sm text-emerald-800">
                <CheckCircle2 className="mr-1 inline h-4 w-4" /> Conversa finalizada em {formatDateTime(session.completedAt || undefined)}. Inicie outro cenário para praticar mais!
              </div>
            )}
          </div>
        </div>

        <aside className="space-y-4">
          {(session.goals || []).length > 0 && (
            <div className="rounded-2xl border bg-white p-5 shadow-sm">
              <h2 className="font-bold text-slate-900">Objetivos da missão</h2>
              <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-600">
                {(session.goals || []).map((goal) => <li key={goal}>{goal}</li>)}
              </ul>
              {session.userRole && <p className="mt-3 text-xs text-slate-500"><strong>Seu papel:</strong> {session.userRole}</p>}
            </div>
          )}
          {(session.keyPhrases || []).length > 0 && (
            <div className="rounded-2xl border bg-white p-5 shadow-sm">
              <h2 className="font-bold text-slate-900">Frases úteis</h2>
              <ul className="mt-2 space-y-1 text-sm text-slate-600">
                {(session.keyPhrases || []).map((phrase) => <li key={phrase} className="rounded-lg bg-slate-50 px-3 py-1.5">{phrase}</li>)}
              </ul>
            </div>
          )}
          {result?.xp && <XpResult xp={result.xp} mastery={result.masteryChanges} />}
        </aside>
      </div>

      {evaluation && (
        <div className="mt-6 space-y-5 rounded-2xl border bg-white p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-extrabold text-slate-900">Avaliação da conversa</h2>
            <div className="text-right">
              <p className={`text-3xl font-extrabold ${scoreColor(evaluation.overallScore)}`}>{evaluation.overallScore}%</p>
              <p className="text-xs text-slate-400">Nota geral {evaluation.cefrEstimate ? `· nível estimado ${evaluation.cefrEstimate}` : ""}</p>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              ["Comunicação", evaluation.communicationScore],
              ["Gramática", evaluation.grammarScore],
              ["Vocabulário", evaluation.vocabularyScore],
              ["Construção de frases", evaluation.sentenceConstructionScore],
            ].map(([label, score]) => (
              <div key={label as string} className="rounded-xl border p-4">
                <div className="mb-1 flex justify-between text-sm font-semibold text-slate-600"><span>{label}</span><span className={scoreColor(score as number)}>{score}%</span></div>
                <ProgressBar value={score as number} />
              </div>
            ))}
          </div>
          <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-700">{evaluation.summary}</p>
          {(evaluation.strengths || []).length > 0 && (
            <div>
              <h3 className="mb-1 font-bold text-emerald-700">Pontos fortes</h3>
              <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">{(evaluation.strengths || []).map((s) => <li key={s}>{s}</li>)}</ul>
            </div>
          )}
          {(evaluation.communicationIssues || []).length > 0 && (
            <div>
              <h3 className="mb-1 font-bold text-amber-700">Comunicação</h3>
              <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">{(evaluation.communicationIssues || []).map((s) => <li key={s}>{s}</li>)}</ul>
            </div>
          )}
          {(evaluation.grammarErrors || []).length > 0 && (
            <div>
              <h3 className="mb-2 font-bold text-rose-700">Correções de gramática</h3>
              <div className="space-y-2">
                {(evaluation.grammarErrors || []).map((err, i) => (
                  <div key={i} className="rounded-xl border border-rose-100 bg-rose-50/50 p-3 text-sm">
                    <p><span className="line-through text-rose-500">{err.original}</span> → <strong className="text-emerald-700">{err.correction}</strong></p>
                    <p className="mt-1 text-slate-600">{err.explanation}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
          {(evaluation.perMessageFeedback || []).length > 0 && (
            <div>
              <h3 className="mb-2 font-bold text-slate-800">Suas mensagens</h3>
              <div className="space-y-2">
                {(evaluation.perMessageFeedback || []).map((item, i) => (
                  <div key={i} className="rounded-xl border p-3 text-sm">
                    <p className="text-slate-700">“{item.content}”</p>
                    {item.grammarIssues.length > 0 ? (
                      <p className="mt-1 text-xs text-rose-600">{item.grammarIssues.map((g) => `${g.original} → ${g.correction}`).join(" · ")}</p>
                    ) : <p className="mt-1 text-xs text-emerald-600">Sem erros gramaticais relevantes.</p>}
                  </div>
                ))}
              </div>
            </div>
          )}
          {(evaluation.suggestions || []).length > 0 && (
            <div>
              <h3 className="mb-1 font-bold text-slate-800">Sugestões</h3>
              <ul className="list-disc space-y-1 pl-5 text-sm text-slate-600">{(evaluation.suggestions || []).map((s) => <li key={s}>{s}</li>)}</ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export const Route = createFileRoute("/conversation/$sessionId")({ component: ConversationSessionPage });
