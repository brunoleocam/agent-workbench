# Revisão das skills e dos agentes (2026-12-04)

## Quantas são

- **42 skills** no plugin (`skills/`), não 170. As outras pastas com `SKILL.md` no disco são cópias: versões antigas do plugin no cache (`~/.claude/plugins/cache/.../0.6.1` e `0.7.0`), as cópias dos braços do benchmark em `benchmark/runs/*/plugin/` e plugins de exemplo do marketplace que não estão habilitados. Só `agent-workbench` está habilitado em `~/.claude/settings.json`.
- Das 42, **10 são só do usuário** (`disable-model-invocation`): `agent-status`, `architecture-discovery`, `architecture-options`, `architecture-review`, `create-agent`, `create-skill`, `help`, `init-agent-system`, `security-review`, `timeline`. Não custam nada na listagem do modelo.
- **32 são visíveis ao modelo.** Na sessão desta revisão, 16 delas apareceram na listagem **sem descrição** (o orçamento da listagem estourou de novo): `design-discovery`, `feature`, `git-worktree`, `implementation`, `investigation`, `lessons`, `new-project`, `refactoring`, `roadmap`, `root-cause`, `security-best-practices`, `staged-task`, `tdd`, `test-hygiene`, `ui-ux-experiment`, `update-docs`. Uma skill sem descrição não é escolhida pela descrição; na prática está desligada.
- **10 agentes** em `agents/`.

## O que os dados dizem

**Benchmark (fases 3, 4, 7, 8, 9):** 0 de 42 skills usadas em todas as execuções. O único agente usado foi `reviewer`. O braço *lean* (regras, scripts de verificação, `reviewer`, dois hooks, nenhuma skill) igualou ou superou o plugin completo em qualidade dos testes (mutation score) e em manter a spec atualizada (12/12 contra 6/12), com custo menor. O catálogo de skills custava cerca de 9 mil tokens na primeira chamada.

**Uso real nas suas 36 sessões locais (`~/.claude/projects`):**

| Skill do plugin | Chamadas |
|---|---|
| `brainstorm` | 5 |
| `implementation-plan` | 4 |
| `design` | 2 |
| `ui-ux` | 2 |
| `design-system`, `design-review`, `init-agent-system` | 1 cada |
| as outras 35 | 0 |

| Agente | Chamadas |
|---|---|
| `reviewer` | 11 |
| `designer`, `design-reviewer`, `frontend-implementer`, `orchestrator` | 1 cada |
| `implementer`, `planner`, `tester`, `debugger`, `security-reviewer` | 0 |

Limites: amostra pequena (36 sessões, um usuário). O benchmark não testou os fluxos de design, arquitetura, depuração nem o Cursor, então "0 usos" nesses casos é falta de evidência, não prova de inutilidade.

## Skills: proposta

Legenda: **Manter**, **Fundir** (vira seção ou referência de outra), **Cortar**, **Só usuário** (manter, mas tirar da listagem do modelo).

### Fluxo principal

| Skill | Proposta | Motivo |
|---|---|---|
| `brainstorm` | Manter | A mais usada. |
| `implementation-plan` | Manter | Usada; passo natural depois do `brainstorm`. |
| `feature` | Manter | Ponto de entrada do fluxo spec-driven, mesmo sem uso medido (o trabalho passa pelas regras). Revisar se não deveria ser só regra. |
| `new-project` | Fundir em `init-agent-system` ou `brainstorm` | Sobrepõe os dois; 0 usos. |
| `implementation` + `staged-task` + `tdd` + `refactoring` | Fundir em `implementation` (seções TDD, passos, refatoração) | Mesma camada; o inventário 0.7.0 já previa a fusão se houvesse confusão. 4 descrições viram 1. |
| `change-request` | Fundir em `feature` | Situação dentro do fluxo de feature. |
| `update-docs`, `roadmap`, `lessons` | Só usuário | Manutenção de artefatos; o modelo não as chama sozinho. |

### Depuração e qualidade

| Skill | Proposta | Motivo |
|---|---|---|
| `debug` | Manter | Fluxo distinto (causa antes da correção). |
| `bug-fix` + `root-cause` | Fundir em `bug-fix` (o registro de causa vira o último passo) | Previsto no inventário 0.7.0; `root-cause` sozinho nunca roda. |
| `investigation` | Cortar ou fundir em `debug` | O modelo já explora código sem skill; 0 usos. |
| `test-hygiene` | Fundir no agente `reviewer` / regras | É um checklist de revisão de testes, e o `reviewer` já audita se os testes provam os critérios. |
| `code-review` | Fundir no agente `reviewer` | Duplica o agente e **colide de nome** com o `/code-review` nativo do Claude Code. |
| `security-review` | Manter (só usuário), renomear | Colide com o `/security-review` nativo. |
| `security-best-practices` | Manter, mas como referência carregada pelo `security-reviewer` e pelas regras | As 11 referências por stack têm valor; a skill na listagem não. |

### Design e UI

| Skill | Proposta | Motivo |
|---|---|---|
| `design` | Manter | Usada; pipeline completo. |
| `design-discovery`, `design-directions`, `design-system` | Fundir em `design` como referências por etapa | O pipeline já as chama; uso direto só 1 vez (`design-system`). Reentrar numa etapa continua possível pedindo ao `design`. |
| `design-review` | Manter | Usada; também serve fora do pipeline. |
| `ui-ux` | Manter | Usada. |
| `ui-ux-experiment` | Cortar | Sobrepõe `design-directions`. |
| `apple-design` | Manter como referência do `design`/`ui-ux` | Nicho (202 linhas); não precisa ocupar a listagem. |

### Arquitetura

| Skill | Proposta | Motivo |
|---|---|---|
| `architecture` | Manter | Pipeline; não testado no benchmark. |
| `architecture-discovery`, `-options`, `-system`, `-review` | Fundir em `architecture` como referências | Mesmo padrão do design; 0 usos. |

### Utilitários

| Skill | Proposta | Motivo |
|---|---|---|
| `commit-push` | Manter | Fluxo git com aprovação única; não medido, mas específico do projeto. |
| `git-worktree` | Cortar no Claude Code (manter para o Cursor, se fizer sentido) | O Claude Code tem worktrees nativas. |
| `context-summary` | Só usuário | Útil quando pedido; o `/compact` nativo cobre o automático. |
| `help`, `agent-status`, `timeline`, `init-agent-system`, `create-skill`, `create-agent` | Manter (já são só usuário) | Custo zero na listagem. |

**Resultado:** de 32 skills visíveis ao modelo para cerca de **12** (`brainstorm`, `implementation-plan`, `feature`, `implementation`, `debug`, `bug-fix`, `design`, `design-review`, `ui-ux`, `architecture`, `commit-push`, mais `security-best-practices` se continuar como skill), todas cabendo na listagem com descrição. As outras viram referências, seções ou comandos só do usuário. Nada do conteúdo útil se perde.

## Agentes: proposta

| Agente | Usos | Proposta | Motivo |
|---|---|---|---|
| `reviewer` | 11 + benchmark | **Manter** | O único com uso e efeito medidos; é o centro do braço *lean*. Absorve `code-review` e `test-hygiene`. |
| `security-reviewer` | 0 | **Manter** | Gate de risco alto/crítico, só leitura, papel independente. Não medido, mas o custo só aparece quando há risco. |
| `design-reviewer` | 1 | **Manter** | Revisão independente de UI; só leitura. |
| `orchestrator` | 1 | Manter só se o Cursor / `claude --agent` for prioridade | No Claude Code a sessão principal já orquestra. |
| `designer` | 1 | Fundir na skill `design` | Só executa as skills de design; a sessão principal faz isso com o contexto da conversa (as entrevistas precisam do usuário). |
| `frontend-implementer` | 1 | Fundir em `implementer` ou cortar | Igual ao `implementer` com DESIGN.md; a regra de design pode ir para a skill `ui-ux`. |
| `implementer` | 0 | Cortar (ou manter um só, para paralelizar tarefas) | A sessão principal implementa; o subagente perde contexto. |
| `planner` | 0 | Cortar | `brainstorm` + `implementation-plan` cobrem, e são os mais usados. |
| `tester` | 0 | Cortar | O ganho de mutation score veio do braço *lean*, que não tinha `tester`. |
| `debugger` | 0 | Cortar | Duplica a skill `debug`. |

**Resultado:** de 10 para **3 ou 4** agentes (`reviewer`, `security-reviewer`, `design-reviewer`, e `orchestrator` se o Cursor importar).

## Antes de cortar

1. Decidir se o Cursor continua sendo alvo: muda o destino de `orchestrator` e `git-worktree`.
2. Fazer em uma versão (0.8.0) com entrada no CHANGELOG, como foi feito na fusão de `feature-development` e `lean-investigation`.
3. Rodar `test_system.py` e `run_evals.py`, que podem referenciar skills e agentes pelo nome (`agent-system/agents.json`, `workflow.json`, `/help`).
4. Repetir uma rodada do benchmark médio para confirmar que a listagem menor não piora nada e mede quantos tokens a primeira chamada economiza.

## Aplicado na 0.8.0

Decisão do usuário em 2026-12-04: aplicar, mantendo o suporte ao Cursor. Registrado no ADR-0007 e no CHANGELOG. Diferenças em relação à proposta acima:

- `roadmap` e `lessons` continuam visíveis ao modelo, porque a regra `06` e o `orchestrator` mandam usar o formato e o fluxo delas. São 14 skills visíveis, não 12.
- `new-project` foi para `brainstorm/references/new-project.md`, não para `init-agent-system`.
- `apple-design` foi para `ui-ux/references/apple-design/` (licença MIT mantida).
- `git-worktree` ficou, só sob demanda, por causa do Cursor. `orchestrator` ficou como papel da sessão principal (`claude --agent` e Cursor).
- `security-review` não foi renomeada: no Claude Code as skills do plugin têm prefixo (`/agent-workbench:security-review`), então não há conflito real com o comando nativo.
- O conteúdo útil dos 6 agentes removidos foi para `feature/references/planning.md`, `implementation` (e `references/proofs.md`), `debug`, `design` e `ui-ux`.

Ainda não medido: o benchmark não foi rodado de novo com a 0.8.0.
