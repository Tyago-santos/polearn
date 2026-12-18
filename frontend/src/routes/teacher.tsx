import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearch } from "@tanstack/react-router";
import { Bot, GraduationCap, Plus, Send, Sparkles, Trash2 } from "lucide-react";
import { apiDelete, apiGet, apiPost, errorMessage } from "@/services/api";
import { Badge, ErrorBox, Loading, PageHeader } from "@/components/ui-helpers";
import { SimpleMarkdown } from "@/components/SimpleMarkdown";
import { useMe } from "@/hooks/useMe";
import { formatDateTime } from "@/lib/format";

type TeacherMode = { id: string; title: string; description: string; placeholder: string };
type Message = { id: string; role: "user" | "assistant"; content: string; createdAt?: string };
type ConversationSummary = { id: string; title: string; mode: string; modeTitle: string; messageCount: number; updatedAt?: string; lastMessagePreview?: string };
type Conversation = ConversationSummary & { messages: Message[] };

function TeacherPage() {
  const queryClient = useQueryClient();
  const me = useMe();
  const search = useSearch({ strict: false }) as { mode?: string; prompt?: string };
  const [activeId, setActiveId] = useState<string | null>(null);
  const [mode, setMode] = useState(search.mode || "duvidas");
  const [input, setInput] = useState(search.prompt || "");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [remaining, setRemaining] = useState<number | null>(null);
  const messagesEnd = useRef<HTMLDivElement | null>(null);
  const displayRemaining = remaining ?? me.data?.ai?.remainingToday ?? null;

  const modesQuery = useQuery({ queryKey: ["teacher-modes"], queryFn: () => apiGet<{ modes: TeacherMode[] }>("/teacher/modes") });
  const conversationsQuery = useQuery({ queryKey: ["teacher-conversations"], queryFn: () => apiGet<{ conversations: ConversationSummary[] }>("/teacher/conversations") });
  const convQuery = useQuery({
    queryKey: ["teacher-conversation", activeId],
    queryFn: () => apiGet<{ conversation: Conversation }>(`/teacher/conversations/${activeId}`),
    enabled: Boolean(activeId),
  });

  useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [convQuery.data?.conversation.messages.length, sending]);

  async function refreshAll() {
    await queryClient.invalidateQueries({ queryKey: ["teacher-conversations"] });
    await queryClient.invalidateQueries({ queryKey: ["me"] });
  }

  async function createConversation(selectedMode = mode) {
    setError(null);
    try {
      const data = await apiPost<{ conversation: Conversation }>("/teacher/conversations", { mode: selectedMode });
      setActiveId(data.conversation.id);
      await refreshAll();
    } catch (err) { setError(errorMessage(err)); }
  }

  async function removeConversation(id: string) {
    if (!confirm("Excluir esta conversa?")) return;
    setError(null);
    try {
      await apiDelete(`/teacher/conversations/${id}`);
      if (activeId === id) setActiveId(null);
      await refreshAll();
    } catch (err) { setError(errorMessage(err)); }
  }

  async function send(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || !activeId) return;
    setError(null); setSending(true);
    const text = input.trim();
    setInput("");
    try {
      const data = await apiPost<{ conversation: Conversation; remainingToday: number }>(`/teacher/conversations/${activeId}/messages`, { content: text });
      queryClient.setQueryData(["teacher-conversation", activeId], { conversation: data.conversation });
      if (typeof data.remainingToday === "number") setRemaining(data.remainingToday);
      await refreshAll();
    } catch (err) {
      setError(errorMessage(err));
      setInput(text);
    } finally { setSending(false); }
  }

  if (modesQuery.isLoading || conversationsQuery.isLoading) return <Loading label="Carregando Professor IA..." />;
  if (modesQuery.isError) return <ErrorBox message={errorMessage(modesQuery.error)} onRetry={() => modesQuery.refetch()} />;

  const modes = modesQuery.data?.modes || [];
  const conversations = conversationsQuery.data?.conversations || [];
  const active = convQuery.data?.conversation;
  const activeMode = modes.find((m) => m.id === (active?.mode || mode));

  return (
    <div>
      <PageHeader
        title="Professor IA"
        subtitle="Tire dúvidas, peça explicações, correções e pratique com um tutor que conhece seu desempenho real."
        icon={<GraduationCap className="h-5 w-5" />}
        actions={displayRemaining !== null ? <Badge className="bg-violet-100 text-violet-800">Chamadas de IA hoje: {displayRemaining}</Badge> : undefined}
      />

      <div className="grid gap-5 xl:grid-cols-12">
        <aside className="grid content-start gap-4 md:grid-cols-2 xl:col-span-3 xl:grid-cols-1">
          <div className="rounded-2xl border bg-white p-4 shadow-sm">
            <h2 className="mb-2 text-sm font-bold text-slate-800">Modo de estudo</h2>
            <div className="space-y-1.5">
              {modes.map((item) => (
                <button
                  key={item.id}
                  onClick={() => { setMode(item.id); setActiveId(null); }}
                  className={`w-full rounded-xl px-3 py-2 text-left text-sm transition ${mode === item.id && !activeId ? "bg-primary text-white" : activeId && active?.mode === item.id ? "bg-primary/10 text-primary" : "hover:bg-slate-50"}`}
                >
                  <p className="font-semibold">{item.title}</p>
                  <p className={`text-xs ${mode === item.id && !activeId ? "text-white/80" : "text-slate-500"}`}>{item.description}</p>
                </button>
              ))}
            </div>
            <button onClick={() => createConversation(mode)} className="mt-3 flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-3 py-2.5 text-sm font-bold text-white">
              <Plus className="h-4 w-4" /> Nova conversa
            </button>
          </div>

          <div className="rounded-2xl border bg-white p-4 shadow-sm">
            <h2 className="mb-2 text-sm font-bold text-slate-800">Conversas recentes</h2>
            {conversations.length === 0 ? (
              <p className="text-xs text-slate-500">Nenhuma conversa ainda.</p>
            ) : (
              <div className="max-h-80 space-y-1 overflow-y-auto">
                {conversations.map((conv) => (
                  <div key={conv.id} className={`group flex items-start gap-1 rounded-xl p-2 text-sm ${activeId === conv.id ? "bg-slate-100" : "hover:bg-slate-50"}`}>
                    <button onClick={() => setActiveId(conv.id)} className="min-w-0 flex-1 text-left">
                      <p className="truncate font-semibold text-slate-800">{conv.title}</p>
                      <p className="truncate text-xs text-slate-400">{conv.modeTitle} · {formatDateTime(conv.updatedAt)}</p>
                    </button>
                    <button onClick={() => removeConversation(conv.id)} className="rounded p-1 text-slate-300 opacity-0 hover:bg-rose-50 hover:text-rose-600 group-hover:opacity-100" aria-label="Excluir conversa">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </aside>

        <section className="flex min-h-[55vh] flex-col rounded-2xl border bg-white shadow-sm xl:col-span-9 xl:min-h-[70vh]">
          {!activeId ? (
            <div className="flex flex-1 flex-col items-center justify-center p-8 text-center">
              <div className="mb-4 rounded-2xl bg-violet-100 p-4 text-violet-700"><Sparkles className="h-8 w-8" /></div>
              <h2 className="text-xl font-extrabold text-slate-900">{activeMode?.title || "Professor IA"}</h2>
              <p className="mt-2 max-w-md text-sm text-slate-500">{activeMode?.description || "Escolha um modo ao lado e inicie uma conversa."}</p>
              <div className="mt-5 grid w-full max-w-lg gap-2 text-left text-sm text-slate-600">
                {modes.slice(0, 3).map((item) => (
                  <div key={item.id} className="rounded-xl bg-slate-50 p-3"><strong>{item.title}:</strong> {item.placeholder}</div>
                ))}
              </div>
              <button onClick={() => createConversation(mode)} className="mt-6 inline-flex items-center gap-2 rounded-xl bg-primary px-5 py-2.5 font-bold text-white">
                <Plus className="h-4 w-4" /> Iniciar conversa
              </button>
              {error && <div className="mt-4 w-full max-w-md"><ErrorBox message={error} /></div>}
            </div>
          ) : (
            <>
              <div className="flex items-center justify-between gap-2 border-b px-5 py-3">
                <div>
                  <h2 className="font-bold text-slate-900">{active?.title || "Conversa"}</h2>
                  <p className="text-xs text-slate-400">{active?.modeTitle || activeMode?.title}</p>
                </div>
                <button onClick={() => createConversation(active?.mode || mode)} className="rounded-xl border px-3 py-1.5 text-xs font-semibold text-slate-600">
                  + Nova
                </button>
              </div>

              <div className="flex-1 space-y-4 overflow-y-auto p-5">
                {convQuery.isLoading && <Loading label="Carregando mensagens..." />}
                {active?.messages.length === 0 && (
                  <p className="rounded-xl bg-slate-50 p-4 text-sm text-slate-500">{activeMode?.placeholder || "Envie sua primeira mensagem."}</p>
                )}
                {active?.messages.map((msg) => (
                  <div key={msg.id} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                    <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${msg.role === "user" ? "bg-primary text-white" : "bg-slate-100 text-slate-800"}`}>
                      {msg.role === "assistant" && (
                        <p className="mb-1 flex items-center gap-1 text-xs font-bold text-violet-700"><Bot className="h-3.5 w-3.5" /> Professor IA</p>
                      )}
                      {msg.role === "assistant" ? <SimpleMarkdown text={msg.content} /> : <p className="whitespace-pre-line">{msg.content}</p>}
                    </div>
                  </div>
                ))}
                {sending && <p className="text-xs text-slate-400">Professor IA está digitando...</p>}
                <div ref={messagesEnd} />
              </div>

              {error && <div className="px-5 pb-2"><ErrorBox message={error} /></div>}
              <form onSubmit={send} className="flex gap-2 border-t p-4">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void send(e); } }}
                  rows={2}
                  placeholder={activeMode?.placeholder || "Escreva sua mensagem..."}
                  className="flex-1 resize-none rounded-xl border px-3 py-2 text-sm outline-none focus:border-primary"
                />
                <button disabled={sending || !input.trim()} className="flex items-center gap-1 self-end rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-white disabled:opacity-40">
                  <Send className="h-4 w-4" /> Enviar
                </button>
              </form>
            </>
          )}
        </section>
      </div>
    </div>
  );
}

export const Route = createFileRoute("/teacher")({ component: TeacherPage });
