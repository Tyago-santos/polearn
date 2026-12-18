import { useState } from "react";
import { Link , createFileRoute } from "@tanstack/react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { BookMarked, Heart, Plus, Search, Sparkles, Trash2 } from "lucide-react";
import { apiDelete, apiGet, apiPatch, apiPost, errorMessage } from "@/services/api";
import { Badge, EmptyState, ErrorBox, Loading, PageHeader, StatCard } from "@/components/ui-helpers";
import { LEVELS } from "@/lib/format";

type VocabItem = {
  id: string;
  vocabularyId: string;
  word: string;
  translation: string;
  pronunciation?: string;
  definition?: string;
  examples?: string[];
  category?: string;
  level?: string;
  favorite?: boolean;
  learned?: boolean;
  mastered?: boolean;
  masteryLevel?: number;
  saved?: boolean;
  custom?: boolean;
  nextReviewAt?: string | null;
  reviewCount?: number;
};

type VocabResponse = {
  language?: { id: string; name: string; flag?: string };
  catalog: VocabItem[];
  myVocabulary: VocabItem[];
  categories: string[];
  stats: { total: number; favorites: number; learned: number; due: number };
};

function VocabularyPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [tab, setTab] = useState<"catalog" | "mine">("catalog");
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showCustom, setShowCustom] = useState(false);
  const [custom, setCustom] = useState({ word: "", translation: "", pronunciation: "", definition: "", example: "", level: "A1", category: "Personalizado" });

  const params = new URLSearchParams();
  if (search.trim()) params.set("search", search.trim());
  if (category) params.set("category", category);
  const queryString = params.toString();
  const vocabQuery = useQuery({
    queryKey: ["vocabulary", queryString],
    queryFn: () => apiGet<VocabResponse>(`/vocabulary${queryString ? `?${queryString}` : ""}`),
  });

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["vocabulary"] });
    await queryClient.invalidateQueries({ queryKey: ["me"] });
  }

  async function save(vocabularyId: string) {
    setError(null); setBusyId(vocabularyId);
    try {
      await apiPost("/vocabulary/items", { vocabularyId });
      await refresh();
    } catch (err) { setError(errorMessage(err)); } finally { setBusyId(null); }
  }

  async function toggleFavorite(item: VocabItem) {
    setError(null); setBusyId(item.vocabularyId);
    try {
      await apiPatch(`/vocabulary/items/${item.vocabularyId}`, { favorite: !item.favorite });
      await refresh();
    } catch (err) { setError(errorMessage(err)); } finally { setBusyId(null); }
  }

  async function remove(vocabularyId: string) {
    if (!confirm("Remover esta palavra do seu vocabulário?")) return;
    setError(null); setBusyId(vocabularyId);
    try {
      await apiDelete(`/vocabulary/items/${vocabularyId}`);
      await refresh();
    } catch (err) { setError(errorMessage(err)); } finally { setBusyId(null); }
  }

  async function addCustom(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiPost("/vocabulary/items", {
        word: custom.word.trim(),
        translation: custom.translation.trim(),
        pronunciation: custom.pronunciation.trim() || undefined,
        definition: custom.definition.trim() || undefined,
        examples: custom.example.trim() ? [custom.example.trim()] : undefined,
        level: custom.level,
        category: custom.category.trim() || "Personalizado",
      });
      setCustom({ word: "", translation: "", pronunciation: "", definition: "", example: "", level: "A1", category: "Personalizado" });
      setShowCustom(false);
      setTab("mine");
      await refresh();
    } catch (err) { setError(errorMessage(err)); }
  }

  if (vocabQuery.isLoading) return <Loading label="Carregando vocabulário..." />;
  if (vocabQuery.isError) return <ErrorBox message={errorMessage(vocabQuery.error)} onRetry={() => vocabQuery.refetch()} />;
  const data = vocabQuery.data!;

  return (
    <div>
      <PageHeader
        title="Vocabulário"
        subtitle="Salve palavras, crie cartões personalizados e revise com repetição espaçada (SM-2)."
        icon={<Sparkles className="h-5 w-5" />}
        actions={
          <Link to="/vocabulary/review" className="inline-flex items-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-bold text-white">
            <BookMarked className="h-4 w-4" /> Revisar ({data.stats.due})
          </Link>
        }
      />

      <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard label="Salvas" value={data.stats.total} />
        <StatCard label="Para revisar hoje" value={data.stats.due} />
        <StatCard label="Aprendidas" value={data.stats.learned} />
        <StatCard label="Favoritas" value={data.stats.favorites} icon={<Heart className="h-4 w-4" />} />
      </div>

      <div className="mb-4 flex flex-wrap items-center gap-2">
        <button onClick={() => setTab("catalog")} className={`rounded-xl px-4 py-2 text-sm font-bold ${tab === "catalog" ? "bg-primary text-white" : "border bg-white text-slate-600"}`}>Catálogo</button>
        <button onClick={() => setTab("mine")} className={`rounded-xl px-4 py-2 text-sm font-bold ${tab === "mine" ? "bg-primary text-white" : "border bg-white text-slate-600"}`}>Meu vocabulário ({data.stats.total})</button>
        <div className="ml-auto">
          <button onClick={() => setShowCustom((v) => !v)} className="inline-flex items-center gap-1 rounded-xl border bg-white px-4 py-2 text-sm font-semibold text-slate-700">
            <Plus className="h-4 w-4" /> Adicionar palavra
          </button>
        </div>
      </div>

      {showCustom && (
        <form onSubmit={addCustom} className="mb-5 grid gap-3 rounded-2xl border bg-white p-5 shadow-sm sm:grid-cols-2">
          <input required value={custom.word} onChange={(e) => setCustom({ ...custom, word: e.target.value })} placeholder="Palavra ou expressão *" className="rounded-xl border px-3 py-2 text-sm" />
          <input required value={custom.translation} onChange={(e) => setCustom({ ...custom, translation: e.target.value })} placeholder="Tradução *" className="rounded-xl border px-3 py-2 text-sm" />
          <input value={custom.pronunciation} onChange={(e) => setCustom({ ...custom, pronunciation: e.target.value })} placeholder="Pronúncia (ex.: /həˈloʊ/)" className="rounded-xl border px-3 py-2 text-sm" />
          <input value={custom.definition} onChange={(e) => setCustom({ ...custom, definition: e.target.value })} placeholder="Definição" className="rounded-xl border px-3 py-2 text-sm" />
          <input value={custom.example} onChange={(e) => setCustom({ ...custom, example: e.target.value })} placeholder="Frase de exemplo" className="rounded-xl border px-3 py-2 text-sm sm:col-span-2" />
          <div className="flex flex-wrap items-center gap-2 sm:col-span-2">
            <select value={custom.level} onChange={(e) => setCustom({ ...custom, level: e.target.value })} className="rounded-xl border bg-white px-3 py-2 text-sm">
              {LEVELS.map((lv) => <option key={lv} value={lv}>{lv}</option>)}
            </select>
            <button className="rounded-xl bg-emerald-600 px-5 py-2 text-sm font-bold text-white">Salvar palavra</button>
            <button type="button" onClick={() => setShowCustom(false)} className="rounded-xl border px-4 py-2 text-sm text-slate-600">Cancelar</button>
          </div>
        </form>
      )}

      {error && <div className="mb-4"><ErrorBox message={error} /></div>}

      {tab === "catalog" ? (
        <>
          <div className="mb-4 flex flex-wrap gap-3">
            <div className="relative flex-1 sm:max-w-xs">
              <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Buscar palavra..." className="w-full rounded-xl border bg-white py-2 pl-9 pr-3 text-sm" />
            </div>
            <div className="flex flex-wrap gap-2">
              <button onClick={() => setCategory("")} className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${category === "" ? "bg-slate-900 text-white" : "border bg-white text-slate-600"}`}>Todas</button>
              {data.categories.map((cat) => (
                <button key={cat} onClick={() => setCategory(cat)} className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${category === cat ? "bg-slate-900 text-white" : "border bg-white text-slate-600"}`}>{cat}</button>
              ))}
            </div>
          </div>
          {data.catalog.length === 0 ? (
            <EmptyState title="Nenhuma palavra encontrada" description="Tente outra busca ou categoria." />
          ) : (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {data.catalog.map((item) => (
                <div key={item.vocabularyId} className="flex flex-col rounded-2xl border bg-white p-4 shadow-sm">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-lg font-extrabold text-slate-900">{item.word}</p>
                      {item.pronunciation && <p className="text-xs text-slate-400">{item.pronunciation}</p>}
                    </div>
                    <Badge>{item.level}</Badge>
                  </div>
                  <p className="mt-1 font-semibold text-primary">{item.translation}</p>
                  {item.definition && <p className="mt-1 text-sm text-slate-500">{item.definition}</p>}
                  {(item.examples || [])[0] && <p className="mt-2 text-xs italic text-slate-500">“{(item.examples || [])[0]}”</p>}
                  <div className="mt-4 flex items-center justify-between">
                    <span className="text-xs text-slate-400">{item.category}</span>
                    <button
                      disabled={item.saved || busyId === item.vocabularyId}
                      onClick={() => save(item.vocabularyId)}
                      className={`rounded-lg px-3 py-1.5 text-xs font-bold ${item.saved ? "bg-emerald-50 text-emerald-700" : "bg-primary text-white"} disabled:opacity-70`}
                    >
                      {item.saved ? "Salva ✓" : "Salvar"}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      ) : data.myVocabulary.length === 0 ? (
        <EmptyState title="Seu vocabulário está vazio" description="Salve palavras do catálogo ou crie suas próprias palavras para revisar depois." />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {data.myVocabulary.map((item) => (
            <div key={item.vocabularyId} className="rounded-2xl border bg-white p-4 shadow-sm">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-lg font-extrabold text-slate-900">{item.word}</p>
                  <p className="font-semibold text-primary">{item.translation}</p>
                </div>
                <div className="flex gap-1">
                  <button onClick={() => toggleFavorite(item)} disabled={busyId === item.vocabularyId} className="rounded-lg p-2 hover:bg-slate-100" aria-label="Favoritar">
                    <Heart className={`h-4 w-4 ${item.favorite ? "fill-rose-500 text-rose-500" : "text-slate-400"}`} />
                  </button>
                  <button onClick={() => remove(item.vocabularyId)} disabled={busyId === item.vocabularyId} className="rounded-lg p-2 hover:bg-rose-50" aria-label="Remover">
                    <Trash2 className="h-4 w-4 text-slate-400" />
                  </button>
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                <Badge>{item.level}</Badge>
                <Badge>Domínio {item.masteryLevel ?? 0}%</Badge>
                {item.learned && <Badge className="bg-emerald-100 text-emerald-800">Aprendida</Badge>}
                {item.custom && <Badge className="bg-violet-100 text-violet-800">Personalizada</Badge>}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export const Route = createFileRoute("/vocabulary/")({ component: VocabularyPage });
