<div align="right">
  <img src="https://img.shields.io/badge/version-0.8.0-green?style=flat-square" alt="Versão 0.8.0" />
  <a href="README.md">
    <img src="https://img.shields.io/badge/README-EN-blue?style=flat-square" alt="English 🇺🇸" />
  </a>
</div>

# Agent Workbench

**Um harness pragmático de engenharia com IA para o Cursor e o Claude Code.**

O Agent Workbench transforma agentes de código com IA em um fluxo de engenharia de software mais estruturado, rastreável e verificável.

Em vez de otimizar a velocidade de geração de código, ele foca no que realmente importa: entender os requisitos, tomar decisões deliberadas, implementar a solução certa, validar o comportamento e produzir evidências de que o software funciona.

## Por que o Agent Workbench?

Agentes de código com IA geram código rápido, mas velocidade sozinha não garante software bom.

Problemas comuns:
- Implementar requisitos ambíguos.
- Tomar decisões de arquitetura sem documentar os trade-offs.
- Escrever testes que não verificam o comportamento de verdade.
- Repetir revisões e refinamentos desnecessários.
- Perder o contexto do projeto entre sessões.
- Tratar código gerado com sucesso como prova de que o trabalho está pronto.

O Agent Workbench ataca esses problemas com um fluxo de engenharia leve, construído em torno de rastreabilidade, verificação e decisões conscientes de risco.

Funciona melhor que o agente sozinho? Veja [o que o benchmark mostrou](#o-que-o-benchmark-mostrou).

## Filosofia de engenharia

O princípio que guia o projeto é a **Minimum Effective Engineering (MEE)**, a engenharia mínima eficaz:

Usar o mínimo de processo, complexidade, agentes e tokens necessário para entregar software com o nível adequado de qualidade e segurança.

Isso significa:
- O processo acompanha a complexidade e o risco.
- O risco de segurança é avaliado separadamente da complexidade de implementação.
- Requisitos e critérios de aceite ficam claros antes da implementação.
- Testes precisam produzir evidência significativa.
- Revisões focam em problemas relevantes, não em refinamento sem fim.
- O trabalho para quando os critérios de aceite são atendidos e os riscos relevantes estão controlados.

O objetivo não é mais processo. É menos retrabalho e resultados mais confiáveis.

## Como funciona

```text
     Intenção do usuário
            |
            v
  Requisitos e especificação
            |
            v
  Decisões de arquitetura
            |
            v
  Planejamento de tarefas
            |
            v
       Implementação
            |
            v
     Testes e evidências
            |
            v
 Revisão de código e segurança
            |
            v
    Gate de verificação
            |
            v
     Estado do projeto
```

O fluxo se adapta à complexidade e ao risco de segurança da tarefa. Mudanças pequenas não exigem o processo completo.

Em tarefas médias ou maiores, validadores determinísticos verificam especificações, tarefas, resultados de teste e evidências de conclusão. As revisões dos agentes fazem a avaliação semântica complementar.

## O que está incluído?

| Componente | Função |
|---|---|
| Rules | Princípios de engenharia persistentes, limites de segurança e economia de tokens |
| Skills | Fluxos reutilizáveis para features, planejamento, implementação, depuração, revisões e mais |
| Agents | A sessão principal como orchestrator, mais três revisores independentes (código, segurança, design) |
| Hooks | Contexto da sessão, estado do projeto e timeline de desenvolvimento |
| Scripts | Validação determinística, execução de testes, coleta de evidências e avaliação |
| References | Guias de código seguro sob demanda para as stacks suportadas |

### Verificação e evidências

O harness tem quatro ferramentas principais de validação:

- `validate_spec.py`: valida a estrutura e a rastreabilidade da especificação.
- `validate_tasks.py`: valida tarefas, dependências e definições de verificação.
- `check_proofs.py`: executa os testes e grava o exit code real, a saída e o fingerprint do workspace.
- `validate_verification.py`: avalia se as evidências, revisões e condições das tarefas exigidas foram atendidas.

As provas ficam presas ao estado do workspace, o que ajuda a detectar quando o código muda depois que os testes rodaram.

Desde a 0.7.0 o gate é imposto, não só recomendado:

- `classify_floor.py` mede o diff do git (arquivos, linhas, superfícies de ataque) e recusa uma complexidade declarada abaixo do piso, a menos que uma justificativa fique registrada. Chamar uma mudança M de S não desliga mais os gates em silêncio.
- No Claude Code, o hook `Stop` mantém uma feature M+ trabalhando até `validate_verification.py` sair com 0. Ele para de bloquear e pergunta a você depois de `max_revisions` tentativas, ao atingir o orçamento de custo da feature (US$ 25 por padrão, `overrides.stop_gate` no `layout.json`) ou quando a sessão para de novo sem mudar nada. Saídas: `AGENT_WORKBENCH_STOP_GATE=off`, ou um `STOP_GATE_WAIVED` registrado com o seu motivo.
- `ci_gate.py` roda as provas e o gate de cada feature M+ alterada num pull request; `init_project.py --with-ci` instala um workflow do GitHub Actions para isso.
- `check_mutation.py` (opcional, arquivos Python) quebra o código que um TEST lista em `Mutate:`, uma mudança por vez, e grava a fração de mutantes que os testes matam; com `mutation_min_score` na spec, o gate exige esse valor. Um TEST sem asserção não passa mais.

### Grafo do workflow

O workflow também está declarado como dado, em `agent-system/workflow.json`: nós de agente, de script e de decisão humana, arestas condicionais por classe, complexidade, risco e interface, um grupo de revisão em paralelo que se junta no gate e um limite de revisões. Três scripts trabalham com ele:

- `validate_workflow.py` — valida a estrutura do grafo e o imprime como diagrama Mermaid.
- `next_step.py` — roteador determinístico: dado o nó atual e o resultado, diz qual nó vem depois. Num nó humano, para com a pergunta a fazer a você, e depois de `max_revisions` gates reprovados (3 por padrão) escala para você em vez de repetir o ciclo.
- `metrics.py` — execuções, tempo, tamanho das respostas e tokens por agente, além de gates e revisões por feature, lidos da timeline. Os tokens vêm dos transcripts de subagente do Claude Code (só os números); o Cursor não envia; desde a 0.7.0 também as skills usadas, as classificações com rebaixamentos e os bloqueios e escalonamentos do Stop gate.

Cada veredito dos validadores também deixa um rastro de decisão (nó do grafo, caminhos dos artefatos lidos e fingerprint do workspace), mostrado por `timeline_view.py --feature <slug>`.

### Segurança

Segurança é tratada como uma dimensão independente do risco de engenharia.

O projeto inclui:
- Regras de engenharia segura.
- Referências de código seguro por stack.
- Uma skill e um agente dedicados à revisão de segurança.
- Redação de segredos nos logs e saídas relevantes.
- Guardrails para execução de comandos.

**Importante:** os guardrails de comandos são proteções de melhor esforço, não uma sandbox nem uma fronteira de segurança contra código malicioso. Arquivos de teste executam o que contêm e precisam ser revisados antes da execução.

## Início rápido

### Requisitos

- Cursor ou Claude Code
- Python 3, disponível como `python` no PATH (os hooks chamam `python`)
- Git

### Instalação

#### Cursor

Windows (PowerShell):

```powershell
git clone https://github.com/brunoleocam/agent-workbench "$env:USERPROFILE\.cursor\plugins\local\agent-workbench"
```

Linux:

```bash
git clone https://github.com/brunoleocam/agent-workbench ~/.cursor/plugins/local/agent-workbench
```

Recarregue a janela do Cursor com `Developer: Reload Window`.

Depois abra **Customize** e confira se as rules, skills e subagents do plugin estão disponíveis.

#### Claude Code

O repositório também é um marketplace do Claude Code. No terminal:

```bash
claude plugin marketplace add brunoleocam/agent-workbench
claude plugin install agent-workbench@agent-workbench
```

Dentro de uma sessão do Claude Code, os mesmos passos são:

```text
/plugin marketplace add brunoleocam/agent-workbench
/plugin install agent-workbench@agent-workbench
```

Abra uma sessão nova (ou rode `/reload-plugins`). Para conferir o que foi carregado:

```bash
claude plugin details agent-workbench
```

No Claude Code, todo comando tem o prefixo do plugin: `/agent-workbench:feature` em vez de `/feature`, e os subagents aparecem como `agent-workbench:reviewer`, `agent-workbench:security-reviewer` e `agent-workbench:design-reviewer`.

Para trabalhar no próprio plugin, carregue o seu clone só por uma sessão, sem instalar:

```bash
claude --plugin-dir /caminho/para/agent-workbench
```

### Inicializar um projeto

Na raiz do seu projeto, rode:

```text
/init-agent-system
```

No Claude Code, rode `/agent-workbench:init-agent-system`.

Isso cria o estado, a timeline e o roadmap do projeto sem substituir a documentação existente nem hooks não relacionados.

No Claude Code, plugins não têm rules sempre ativas. Por isso o init também grava uma versão condensada das rules `00` a `08` no `CLAUDE.md` do projeto, num bloco gerenciado entre os marcadores `<!-- agent-workbench:begin -->` e `<!-- agent-workbench:end -->`. Ele cria o `CLAUDE.md` se não existir e acrescenta o bloco ao final se o arquivo já existir. Texto fora dos marcadores nunca é alterado. Commite o `CLAUDE.md` junto com o projeto para versionar as rules com ele.

Cloud Agents não carregam plugins locais. Use `/init-agent-system` com `--for-cloud` ao preparar um projeto para esse ambiente.

### Atualização

#### Cursor

Confira a versão instalada em `.cursor-plugin/plugin.json` (campo `version`) e compare com o selo no topo desta página no GitHub.

1. Baixe a versão nova na pasta do plugin.

   Windows (PowerShell):

   ```powershell
   git -C "$env:USERPROFILE\.cursor\plugins\local\agent-workbench" pull --ff-only
   ```

   Linux:

   ```bash
   git -C ~/.cursor/plugins/local/agent-workbench pull --ff-only
   ```

   Se o pull recusar por causa de alterações locais, rode `git status` na pasta do plugin e guarde (stash) ou descarte essas alterações antes de tentar de novo.

2. Recarregue a janela do Cursor com `Developer: Reload Window`. Rules, skills, subagents e hooks vêm do plugin, então já ficam atualizados.

3. Em cada projeto inicializado, rode `/init-agent-system` de novo. Ele atualiza os scripts gerenciados em `.agent-system/scripts/` e adiciona chaves novas ao estado, mantendo o estado, a timeline, o roadmap, a documentação e os hooks existentes. Num projeto inicializado antes de o estado sair de `.cursor/`, essa execução move `.cursor/agent-system/` e `.cursor/timeline/` para `.agent-system/`.

Em projetos preparados com `--for-cloud`, as cópias de rules e subagents nunca são sobrescritas. Para atualizá-las, apague as cópias que vieram do plugin (rules `00` a `08` e os subagents) e rode `/init-agent-system` com `--for-cloud` de novo.

#### Claude Code

1. Atualize o marketplace e o plugin:

   ```bash
   claude plugin marketplace update agent-workbench
   claude plugin update agent-workbench@agent-workbench
   ```

2. Reinicie o Claude Code. A atualização vale para as sessões novas.

3. Em cada projeto inicializado, rode `/agent-workbench:init-agent-system` de novo. Ele atualiza os scripts gerenciados e substitui só o conteúdo do bloco gerenciado no `CLAUDE.md`: edições dentro do bloco se perdem, edições fora dele são mantidas.

#### Diferenças no Claude Code

- Rules: só as rules `00` a `08` chegam ao Claude Code, pelo `CLAUDE.md`. `economia-de-tokens` é exclusiva do Cursor.
- Hooks: o Claude Code roda `hooks/claude-hooks.json`, que alimenta a mesma timeline dos hooks do Cursor.
- Estado: o projeto guarda o estado em `.agent-system/` e `.agent-system/timeline/` nos dois editores, então um projeto inicializado num editor continua no outro.
- `--for-cloud` e `/roadmap visual` (Canvas) são exclusivos do Cursor.

Novo na 0.8.0: menos skills e agentes, depois que o benchmark e o uso real mostraram que a maioria nunca era escolhida. As 42 skills viraram 24 (14 que o agente pode escolher, 10 só sob demanda), então todas as descrições voltam a caber na lista de skills do agente; as etapas de design e de arquitetura viraram referências de `/design` e `/architecture`; `tdd`, `test-hygiene`, `staged-task` e `refactoring` foram fundidas em `/implementation`; `root-cause` em `/bug-fix`; `investigation` em `/debug`; `change-request` em `/feature`; `new-project` em `/brainstorm`; `ui-ux-experiment` e `apple-design` em `/ui-ux`; `code-review` no subagent `reviewer`. Os 10 agentes viraram 4: a sessão principal planeja, implementa, testa e depura, e os subagents `reviewer`, `security-reviewer` e `design-reviewer` fazem as revisões independentes; o `orchestrator` continua para `claude --agent` e o Cursor. Nenhum conteúdo foi descartado. Rode `/init-agent-system` de novo em cada projeto; com `--for-cloud`, apague antes as cópias antigas dos subagents.

Novo na 0.7.0: o gate passa a ser imposto (piso de classificação, o loop de objetivo do hook `Stop` no Claude Code, o check de pull request e a prova de mutação opcional; veja Verificação e evidências). No Claude Code a sessão principal é o único orquestrador. `feature-development` foi unida a `/feature` e `lean-investigation` a `/debug`; as rules de MCP exclusivas do Cursor foram removidas. Rode `/init-agent-system` de novo em cada projeto para receber os scripts novos.

Novo na 0.6.1: nada que o fluxo produz fica na raiz do repositório. O contrato de arquitetura é `docs/architecture/ARCHITECTURE.md` e o de design é `design/DESIGN.md`. Um contrato que uma versão anterior deixou na raiz continua sendo lido (o `validate_architecture.py` avisa) até você movê-lo.

Novo na 0.6.0: o estado do projeto saiu de `.cursor/agent-system/` e `.cursor/timeline/` para uma pasta neutra, `.agent-system/`, e o Claude Code não cria mais a pasta `.cursor`; rodar `/init-agent-system` de novo move uma instalação existente e reescreve os comandos de hook do Cursor. O pipeline de arquitetura chegou em duas fases: as skills `architecture`, `architecture-discovery`, `architecture-options`, `architecture-system` e `architecture-review`, o lint de infraestrutura (`lint_infra.py`, para Dockerfiles, Compose e Kubernetes) e o validador do contrato `ARCHITECTURE.md` (`validate_architecture.py`). Os agentes dedicados chegam numa versão seguinte.

Novo na 0.5.0: o workflow virou um grafo declarado (`workflow.json`) com um roteador (`next_step.py`) que para nas suas decisões e escala para você depois de 3 gates reprovados; os vereditos dos validadores deixam um rastro de decisão (`timeline_view.py --feature`); o `metrics.py` mostra tempo, tokens e revisões por agente e por feature; lições podem ser promovidas para um repositório global compartilhado pelos seus projetos; e chegaram o pipeline de design de UI/UX (`/design`, três agentes de design e o lint anti-slop) e a checagem de deriva do plano (`check_drift.py`). Rode `/init-agent-system` de novo em cada projeto para receber os scripts novos, o `workflow.json` e a chave `revisions` no estado.

Desde a 0.4.0, subagents sem a linha `model:` herdam o modelo da sessão nos dois editores. Para fixar um modelo no Cursor, acrescente `model:` ao arquivo do agente.

Comandos renomeados na 0.3.0 (e unidos na 0.7.0): `investigacao-enxuta` (depois lean-investigation) hoje é parte de `/debug`, `resumo-de-contexto` agora é `/context-summary` e `tarefa-em-etapas` (depois staged-task) hoje é parte de `/implementation`.

## Como usar o Agent Workbench

### Como os comandos funcionam

- Digite `/` no chat e escolha o comando (no Claude Code, os comandos começam com `/agent-workbench:`). Você pode escrever o contexto depois dele, por exemplo `/feature adicionar exportação CSV no relatório de vendas`.
- Cada comando cuida de uma fase. A próxima fase não começa sozinha, a menos que o próprio comando diga qual vem depois.
- Mudança trivial não precisa de comando. Basta pedir; o agente classifica o pedido (classe, complexidade de XS a XL e risco de segurança) e ajusta o processo a ele.
- Rules e subagents são aplicados automaticamente. O agente principal planeja, implementa, testa e depura ele mesmo com as skills, e em tarefas médias ou maiores delega as revisões independentes a `reviewer`, `security-reviewer` (quando o risco pede) e `design-reviewer` (em interfaces).
- Em trabalhos maiores, abra um chat novo para cada fase. Em projetos inicializados, o estado atual fica em `docs/progress/CURRENT.md` e `docs/progress/ROADMAP.md`, então o chat novo continua de onde o anterior parou.

### Fluxos recomendados

Feature nova, da ideia ao merge:

```text
/brainstorm
/implementation-plan
/git-worktree
/implementation
/update-docs
/commit-push
```

A revisão independente entre `/implementation` e `/update-docs` é feita pelo subagent `reviewer`; peça pelo nome, ou deixe o agente principal chamá-lo em trabalho médio ou maior.

Feature num sistema existente, num fluxo guiado único:

```text
/feature
```

Repositório novo: `/brainstorm`, que termina com a estrutura do projeto depois que você aprova o desenho.

Bug:

```text
/debug
/bug-fix
```

Interface nova (ainda sem `DESIGN.md`):

```text
/design
/ui-ux
```

O `/design` roda as etapas (entrevista, três direções, `DESIGN.md`, revisão) em ordem e para onde você precisa responder ou escolher. Diga o nome de uma etapa para rodar só ela. O `/ui-ux` compara 2 ou 3 variantes de uma tela dentro de um design existente quando você ainda não escolheu, e tem uma referência de movimento para arrastar, swipe, sheets e molas.

Pedido grande sem spec formal: `/implementation`, que divide em etapas verificáveis.

Conversa longa, antes de trocar de chat:

```text
/context-summary
```

### Referência dos comandos

Desde a 0.8.0 são 24 skills: 14 que o agente pode escolher sozinho e 10 que só rodam quando você chama (marcadas *sob demanda*). As outras foram fundidas; a última linha do `/help` diz para onde foi cada comando antigo.

Instalação e estado do projeto:

- `/init-agent-system` (sob demanda) — instala estado, timeline e roadmap no projeto atual sem substituir configuração existente nem criar documentos vazios. Rode na raiz do projeto. Use `--for-cloud` para copiar também rules e subagents para Cloud Agents.
- `/agent-status` (sob demanda) — mostra agentes, skills, rules, hooks e o estado atual do workflow.
- `/roadmap` — mostra a fase e a tarefa atuais, o que falta e o que está bloqueado. Também cria ou atualiza o roadmap, e `/roadmap visual` o mostra como Canvas. Exige `/init-agent-system`.
- `/timeline` (sob demanda) — mostra o histórico de eventos (só acrescenta) de um projeto inicializado.
- `/lessons` — propõe, lista, confirma ou rejeita lições do projeto. Só você confirma uma lição, e só lições confirmadas entram no contexto do agente. Você também pode promover uma lição confirmada para um armazenamento global, compartilhado por todos os seus projetos (`~/.agent-workbench/`); ela é recusada se citar caminho, URL, segredo ou o nome do projeto, e um projeto pode desligar as lições globais com `"global_lessons": false` no `layout.json`.
- `/help` (sob demanda) — mostra o guia de comandos.

Planejamento:

- `/brainstorm` — para uma ideia ainda crua. Faz uma pergunta por vez, propõe alternativas e termina com um desenho aprovado por você. Não escreve código nem plano. Num repositório novo, depois cria PRD, arquitetura, especificação, tarefas e progresso; não cria `AGENTS.md`.
- `/feature` — feature num sistema existente: análise de impacto, especificação, tarefas, implementação, testes e revisão. Também trata escopo novo descoberto no meio da tarefa (change request): atualiza a especificação ou cria uma dependência antes de continuar.
- `/implementation-plan` — para um desenho aprovado. Produz um plano com caminhos reais, exemplos de código e comandos de verificação, escrito para quem não conhece o repositório.
- `/architecture` — pipeline de arquitetura para um sistema novo ou uma mudança estrutural: entrevista com estimativa de capacidade, duas ou três opções, `ARCHITECTURE.md` com estágios de escala e ADRs, e revisão do código e da infraestrutura contra o contrato. Diga o nome de uma etapa para rodar só ela (registrar um ADR, passar ao próximo estágio, revisar um Dockerfile).

Implementação:

- `/implementation` — um passo por vez: uma tarefa do plano, um pedido grande dividido em 3 a 7 etapas verificáveis, ou uma refatoração que mantém o comportamento. Teste primeiro (red, green, refactor), com testes que provam comportamento e são determinísticos.
- `/git-worktree` (sob demanda) — cria uma cópia isolada do repositório para trabalhar. Pede sua concordância e nunca faz push.

Bugs:

- `/debug` — reproduz a falha e encontra a causa com evidência; não chuta correção. Também investiga como uma parte do sistema funciona, sem mudá-la.
- `/bug-fix` — correção mínima depois que a causa foi confirmada, com teste de regressão e, para um defeito não trivial, o registro de causa raiz.

Interface:

- `/design` — pipeline de design para uma interface nova: entrevista, três direções renderizadas, `DESIGN.md` com tokens e revisão. Pula as etapas aprovadas e para onde você precisa responder ou escolher.
- `/design-review` — autocrítica em seis eixos, checklist P0/P1/P2, regras de microcopy e o lint anti-slop, relatados em prosa.
- `/ui-ux` — constrói uma interface com os estados vazio, erro, carregando e sucesso, e verifica o fluxo; antes compara 2 ou 3 variantes quando você ainda não escolheu. Segue o `DESIGN.md` quando existe, roda o lint antes de entregar e segue sua referência de movimento no estilo Apple para arrastar, swipe, sheets e molas.

Qualidade e segurança:

- `/security-review` (sob demanda) — auditoria de segurança de uma feature ou do repositório inteiro pelo subagent `security-reviewer`, com as referências da stack. Produz um relatório com achados SEC e não corrige nada sem sua autorização. Não é o subagent `security-review` nativo do Cursor.
- `/security-best-practices` — orientação de código seguro para a stack detectada, carregando só a referência dela. Distingue vulnerabilidade de hardening.
- A revisão de código é o subagent `reviewer`: compara requisitos, especificação, critérios de aceite, testes e código, com uma Verification Audit (o teste falharia se o requisito estivesse errado?). Cada achado tem severidade e evidência.

Documentação e entrega:

- `/update-docs` (sob demanda) — alinha a especificação, um ADR novo ou o progresso com o que mudou. Não reescreve ADR aceito.
- `/commit-push` — branch antes de editar; com os testes verdes, uma única aprovação sua para commit, push, PR e merge. Sem aprovação, nada sai da sua máquina.
- `/context-summary` (sob demanda) — resumo de até 10 linhas (objetivo, decisões, arquivos, próximos passos) para colar num chat novo. Não relê arquivos nem escreve nada.

Extensão do harness:

- `/create-skill` (sob demanda) — cria uma skill nova no seu perfil e a inclui no `/help`. Não cria a skill dentro do repositório aberto, a menos que você peça.
- `/create-agent` (sob demanda) — cria um subagent especializado e registra quando o orchestrator deve delegar a ele.

O lint anti-slop, `agent-system/scripts/lint_design.py`, reprova (P0) índigo padrão, gradiente roxo/azul, emoji como ícone, card arredondado com faixa lateral, texto de preenchimento, métrica inventada e serviço de imagem placeholder, e avisa (P1/P2) sobre cor e fonte fora dos tokens, `transition: all`, foco removido e movimento sem reduced-motion. Cor declarada nos tokens ou na seção de cor do `DESIGN.md` é a marca e passa; cores listadas como proibidas na seção 9, não. No Claude Code, o hook roda o lint em cada arquivo de UI editado e mostra o resultado ao agente sem bloquear.

## O que o benchmark mostrou

Rodamos as mesmas tarefas com o Claude Code sozinho e com o plugin, avaliadas por testes ocultos que o agente nunca viu. Quatro tarefas (APIs HTTP pequenas, de uma a cinco sessões), três execuções por braço, Claude Sonnet 5.5; a tarefa de cinco sessões foi repetida com o Claude Haiku 5.5. **Até agora o benchmark não mostra que o Agent Workbench produz código mais correto.**

| Pergunta | Resultado |
|---|---|
| Código mais correto? | **Não.** Com o Sonnet, o Claude Code sozinho passou em todos os testes ocultos nas quatro tarefas; o plugin não fez melhor em nenhuma. Com o Haiku, ele passou em mais testes que o plugin. |
| Custo e tempo | Maiores com o plugin: cerca de 2 a 4 vezes com o Sonnet; com o Haiku, cerca de 8 vezes o custo e 4 vezes o tempo. |
| Os testes do próprio agente pegam mais bugs? | **Às vezes.** Fração de bugs injetados que os testes do agente pegam: maior com o plugin na tarefa de três sessões (0,79 contra 0,61), sem diferença nas tarefas simples e média. Na tarefa de cinco sessões com o Sonnet, contando só os bugs que os testes ocultos também detectam, a configuração reduzida (abaixo) pegou 93% contra 76% do Claude Code sozinho; o plugin completo (78%) não diferiu. Com o Haiku, o Claude Code sozinho já estava em 100%. |
| A spec se mantém atualizada entre sessões? | Só em parte. Na tarefa de cinco sessões, a spec da funcionalidade acompanhou as mudanças em 12 de 12 sessões posteriores com a configuração reduzida e em 6 de 12 com o plugin completo. |

A *configuração reduzida* é um braço do benchmark com as regras centrais, os scripts de verificação, o agente revisor e dois hooks, sem skills. Não é uma opção de instalação.

Problemas que o benchmark encontrou:

- Com o Haiku, nas cinco execuções com plugin que chegaram até lá, o agente acrescentou uma regra que não estava na spec e quebrou um comportamento especificado. Agora um achado de revisão que mudaria comportamento especificado vai para o usuário. Essa correção **ainda não** foi medida com agentes.
- Uma funcionalidade cujo gate escalou para o usuário não é verificada de novo nas sessões seguintes, e a spec dela pode ficar desatualizada. Não corrigido.

Limites: três execuções por braço, um tipo de projeto, dois modelos, specs e testes ocultos escritos por IA, versões do plugin que mudaram entre as rodadas. Não testado: equipes, revisão humana, bases de código grandes já existentes, Cursor e os fluxos de design, arquitetura e depuração. Detalhes (em inglês): [benchmark](benchmark/README.md) e [relatórios das fases](docs/progress/).

## Aprovação humana e automação

O Agent Workbench automatiza o trabalho repetitivo de engenharia, mas não delega todas as decisões a um agente.

A aprovação humana continua importante para:
- Decisões de especificação e de arquitetura.
- Mudanças no comportamento de negócio.
- Mudanças sensíveis de segurança e permissões.
- Infraestrutura nova e operações destrutivas.
- Aceitação de riscos residuais.
- Commit e push, quando autorizados explicitamente.

Agentes podem propor decisões e mudanças, mas as decisões importantes continuam sob controle humano.

## Documentação

| Documento | Descrição |
|---|---|
| [Agent System](agent-system/README.md) | Arquitetura, fluxos, agentes e validação |
| [Formato dos artefatos](agent-system/docs/artifacts.md) | Formatos de especificação, tarefas e evidências |
| [Referência da CLI](agent-system/docs/cli.md) | Comandos e opções dos scripts |
| [Contratos dos agentes](agent-system/docs/contracts.md) | Responsabilidades e passagens entre agentes |
| [Decisões de arquitetura](docs/architecture/ADR/) | Decisões de arquitetura e trade-offs |
| [Documentação de segurança](docs/security/) | Revisões de segurança e limitações aceitas |
| [Progresso do projeto](docs/progress/) | Estado atual da implementação e roadmap |

## Testes e avaliações

Rode a suíte de testes automatizados:

```bash
python agent-system/scripts/test_system.py
```

Rode as avaliações determinísticas:

```bash
python agent-system/scripts/run_evals.py
```

As avaliações verificam o comportamento do harness com fixtures de projeto controladas. Elas não avaliam automaticamente a qualidade das decisões do modelo de IA nem do código gerado.

A implementação atual foi testada no Windows e no Linux (WSL2). O macOS ainda não foi testado. O CI (`.github/workflows/ci.yml`) roda a suíte de testes e as evals no Ubuntu e no Windows, com Python 3.10 e 3.13.

## Licença

MIT.

Os materiais de referência de segurança são documentação original do projeto, baseada em fontes oficiais, como a OWASP e a documentação dos frameworks. Veja as fontes em cada referência.
