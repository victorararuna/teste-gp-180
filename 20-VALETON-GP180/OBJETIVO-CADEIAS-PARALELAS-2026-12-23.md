# Objetivo declarado: cadeias paralelas, cadeia livre e mais blocos

**Data:** 23/12/2026  
**Objetivo do usuário:** principalmente **cadeias paralelas** (processamento
simultâneo), além de **cadeia livre** e **aumentar o número de blocos de efeito**.

## Veredito

**Nenhum dos dois firmwares prontos encontrados atende ao objetivo principal.**
O Matrix R18 entrega uma parte de “cadeia livre”; o VFX ajuda a criar efeitos,
mas não altera o roteamento da cadeia. Para cadeias paralelas de verdade e mais
de 12 posições será necessário um firmware próprio — provavelmente partindo do
stock 1.1.1 e mudando o roteamento no DSP, o formato de preset e a interface.

| Capacidade | Stock 1.1.1 | Matrix R18 | VFX firmware alpha2 | O que falta |
|---|---|---|---|---|
| **Cadeias paralelas** | Não: uma única cadeia serial de 12 posições | Não há suporte visível: o Web Suite só tem os 12 slots e um vetor de ordem; não há “parallel”/“route” no HTML | Não: o efeito VFX roda dentro de um bloco existente e devolve um par estéreo; não cria ramos na cadeia | Executor de cadeia no DSP + split/mix + preset/UI |
| **Cadeia livre** | Pode reordenar os 12 blocos, mas o tipo de cada posição é fixo | **Parcial:** tipos selecionáveis e efeitos duplicados; AMP, CAB, N–S e VOL continuam restritos às posições originais e há limites de DSP/RAM | Não muda posições/tipos; permite apenas novo algoritmo dentro de um bloco permitido | Roteamento/tipos sem restrição; estado de preset e UI correspondentes |
| **Mais blocos** | 12 posições fixas | Continua com 12 posições; apenas permite repetir tipos | Os “slots” extras guardam código de plugin e um efeito pode ocupar vários slots de armazenamento; **não são novas posições na cadeia** | Novo estado de cadeia no app e no DSP, com orçamento de CPU/RAM validado |

## O que dá para aproveitar apesar disso

- **Matrix R18:** prova que alterar tipos/duplicar efeitos no app é viável e
  serve de referência para a parte de “cadeia livre”. Como o código não é
  público, não é base de desenvolvimento — só referência ou solução pronta
  parcial.
- **VFX firmware + SDK:** é a via mais rápida para um **paralelo dentro de um
  único bloco**. Um efeito VFX pode dividir o sinal internamente, processar dois
  ramos (por exemplo, dois drivers, dois amps/modelos NAM, dois delays) e somar
  antes de devolver o estéreo. Isso dá um resultado audível de paralelismo, mas:
  - continua ocupando uma das 12 posições;
  - não permite mandar os ramos para blocos diferentes da cadeia;
  - os algoritmos precisam ser escritos/portados para o SDK (limite de 15
    parâmetros por efeito e de 32.000 B por container; as memórias são as do
    bloco escolhido);
  - é uma solução específica (“efeito paralelo”), não um roteador livre.
- **VFX também pode empacotar vários processamentos dentro de um bloco**, o que
  aumenta a contagem lógica de efeitos, mas não cria novos blocos no preset
  nem na interface do pedal.

## Como atacar o objetivo de verdade

### Fase 1 — provar o roteamento paralelo ainda com 12 posições

Começar pelo caso mínimo: uma entrada → dois ramos paralelos → soma → saída,
usando os 12 blocos atuais (por exemplo, até 6 por ramo). O trabalho é localizar
no **MainDSP (`d`)** onde a cadeia em ordem é executada, onde estão os buffers
de cada bloco e onde a soma final acontece. O emulador e as anotações existentes
permitem fazer isso offline. Depois, definir uma extensão de estado que diga
“slot → ramo A ou B”, ordem independente por ramo e ganho de mistura.

### Fase 2 — levar o roteamento ao preset e à interface

O `.prst` atual tem uma única ordem de 12 posições. Precisamos de um novo
record/campo (ou extensão própria) para ramos e mixes. O caminho mais curto é
um editor/companheiro que escreva essa extensão; sem UI no pedal, a
configuração fica limitada. Um preset paralelo não deve ser aceito/acidentalmente
carregado como preset stock sem validação. Testar em um slot de rascunho e
sempre com backup.

### Fase 3 — aumentar o número de blocos

Só depois de o roteamento paralelo funcionar com os 12 atuais. Aumentar posições
exige mudar estrutura de presets e UI, e provar que o DSP tem orçamento para
mais instâncias. O `custo` de cada efeito e o mostrador “DSP %” (que é uma
tabela de custo declarado, não medição de ciclos) podem orientar a conta; a
memória grande de DLY/RVB/MOD também é um limite. Não há garantia de que caiba
mais blocos sem reduzir algo.

## O que precisa ser decidido primeiro

A definição técnica que falta: as cadeias paralelas são **duas vias com a mesma
entrada, somadas na saída**? Quantos ramos (2? 4?), quantos blocos por ramo, e
os ramos devem ser estéreo/fazer pan ou ir para saídas diferentes?

Uma proposta inicial razoável é: **duas vias paralelas, mesma entrada, soma na
saída, usando primeiro os 12 blocos existentes**. Se isso for o desejado, o
próximo passo offline é mapear o executor da cadeia no MainDSP e propor o
mínimo de patch para split/mix.

## Atualização 26/12 — referência Tank Pro

O usuário esclareceu que o alvo é o tipo de arquitetura feita no Tank Pro:
paralelo, cadeia livre, mais blocos, cenas robustas e gestos. O plano de
tradução dessa referência para o GP-180 está em
[`PLANO-ESTILO-TANKPRO-2026-12-26.md`](PLANO-ESTILO-TANKPRO-2026-12-26.md).
