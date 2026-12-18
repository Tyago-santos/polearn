# Features do frontend

Organização incremental por domínio. As rotas em `src/routes/` são finas e compostas por estes módulos:

- `auth/` — layout de autenticação
- `shell/` — layout autenticado (navegação, idioma ativo, meta diária)
- `learning/` — player de exercícios (7 tipos) e fluxo de lições/prática
- `gamification/` — resumo de XP, conquistas, desafios e domínio

Componentes de UI genéricos permanecem em `src/components/ui*`, serviços de infraestrutura em `src/services/` e hooks em `src/hooks/`.
