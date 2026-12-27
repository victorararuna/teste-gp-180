# O que o avanço do Ampero II Stage deixa aproveitar no GP-180

**Data:** 27/12/2026  
**Escopo:** leitura do estado atual do projeto Ampero II Stage V1.7.0 via
Graphify, Claude-Mem e documentos técnicos; não altera o alvo do GP-180.

## Fontes consultadas

- Graphify: `graphify_status` → **4.481 nós, 9.574 arestas, 304 comunidades**;
  consultas BFS sobre `scheduler.rs`, `dsp_table.rs`, `stage_dsp.c`, `ipc.rs`,
  `dsp_mods.py` e `BudgetMode`.
- Claude-Mem (`Custom Firmware`): observações **#850** (custos DSP),
  **#852/#859** (plano e resultados da rodada 4), **#899** (orçamento E0),
  **#931** (plano mestre offline), **#950** (pipeline Rust),
  **#961** (verificação/Graphify) e **#1154** (catálogo 609) — entre outras.
- Documentos: `30-AMPERO-HOTONE/ARQUITETURA-E-CHECKLIST-STAGE.md` e
  `docs/PLANO-MESTRE-OFFLINE.md`, `SPEC-ALOCADOR-DUAL-CORE-E0.md`,
  `SPEC-MEMORIA-E-PRESET-E0.md`, `SPEC-OVERLOAD-E-FOOTSWITCHES-E0.md`,
  `SPEC-DSP-C99-E-E3-SHARC.md`, `SPEC-PROTOCOLO-IPC-SHARC-E-ESP32.md`.

## O que o Stage já tem (estado de 27/12)

- E0 (MIMXRT1052) decompilada: 1.391 funções de ROM; preset de 8.828 B com
  12 slots de cadeia, 5 cenas e parâmetros por cena (25 floats/slot).
- Catálogo completo: 18 módulos, 50 subgrupos, 609 algoritmos e seus pesos
  float32; tetos dual-core 460/660, EQ global +25, overload calculado na E0.
- Simulador Rust fiel do alocador, com rigs de 16 a 30 blocos; mostra que a
  regra de fábrica soma blocos em bypass e recusa cedo, enquanto a contagem
  “só cena ativa” cabe em 30 blocos simulados (32%–58% de pico, ainda sem
  prova física). O teto continua sendo decisão de bancada.
- Pipeline Rust `tools/stage/stage_core`: HTFW, presets, IPC, tabela DSP,
  Thumb-2, patch dry-run, WAV, DSP C99/Rust e CLI de verificação. 19 testes,
  `no_std` para `thumbv7em-none-eabihf`, paridade C99↔Rust `0.000e0`.
- IPC E0↔ADSP-21573 codificado; 22 comandos; preset de 12 slots com ordem,
  estado, tipo/algoritmo, custo, 25 floats, e blocos de split/mixer/rota.
  **A ponta SHARC+ e troca de cenas em hardware não foram validadas.**
- Footswitches: 7 holds por preset, 1 combine click, enum `FS_FUNC_*` de 21
  códigos; só parte do scanner/gesto físico está mapeada.
- C99 portátil dos kernels `UniversalBlend` (156 B de estado),
  `TankProChorus` (16.580 B), `BossFlanger` (8.392 B), sem alocação dinâmica.
  A taxa do Stage é **44,1 kHz**.

## O que aproveitar no GP-180 (ordem de valor)

### 1. Metodologia de orçamento DSP e o modelo “cena ativa” — alto valor

O Stage transforma carga de DSP em **pesos por algoritmo** e preceitos de
alocação, não em “blocos”. O GP-180 também usa uma tabela de custo declarado
para mostrar `DSP %`; o análogo do Stage é:

- achar no GP-180 a `GetAlgorithmRunTime` (se existir) e a soma dos 12 slots;
- verificar se a soma ignora ou não o `on/off` (no Stage, ignora — daí o
  overload cedo);
- usar `BudgetMode` “só cena ativa” para simular quantos blocos caberiam
  antes de um gate de overload;
- separar **peso declarado** de **ciclos medidos**. No GP-180, o próprio
  relatório anterior já dizia que `DSP %` é tabela de custos, não contador.

O que copiar é o desenho de `tools/stage/stage_core/src/scheduler.rs`
(modelo, testes, `sim-rigs`, binary search de folga), não os pesos do Stage.
O GP-180 é um só motor (não há o dual-core A/B do ADSP-21573), então o modelo
precisa ser adaptado para um único pool ou para orçamento por ramo.

### 2. Cenas: o layout e a troca por delta — alto valor

O Stage tem exatamente o dado que falta no `.prst` do GP-180:

```
params[5 cenas][12 slots][25 floats]
on_off[5 cenas][12 slots]
```

Mais: a troca de cena é feita por **delta de estado** (`0x30010009` envia os
12 on/off; parâmetros são atualizados por slot) e há flag de dirty para
sincronização. É o mesmo conceito que o Tank Pro implementou por sidecar.

Para o GP-180: começar com 4 cenas A–D de **enable + parâmetros** (a ordem e
os modelos ficam fixos no preset), e armazenar seus snapshots numa extensão
do `.prst` ou sidecar próprio. O layout do Stage de 5 cenas pode guiar a
estrutura, mas o `.prst` de 1.128 B do GP-180 certamente não tem esses campos
hoje. Não importar o protocolo `0x30010009` do Stage (é outro aparelho).

### 3. Kernels C99 já validados — alto valor e aplicação imediata

`tools/stage/dsp_c99/stage_dsp.c` + `.h` são C99 portátil, sem malloc,
estado explícito, testado com paridade exata contra Rust:

- `StageUniversalBlend`: 156 B, mix de potência constante + HPF no wet;
- `StageTankProChorus`: 16.580 B, precisa de preset e modos mono-safe;
- `StageBossFlanger`: 8.392 B.

Isso é candidato direto a **VFX effects** (SDK do firmware VFX) e a
exercício de port para o GP-180, sobretudo num primeiro passo de “efeito
paralelo dentro de um bloco”. Ressalva: o GP-180 roda **48 kHz** (Stage é
44,1 kHz), o block é de 64 frames estéreo e o VFX limita código/memória por
bloco; os buffers de delay/fase precisam ser recalculados e medidos.
`dsp_mods.py`, `verify_c99.c`, `process-wav` e `bench-dsp` são a base de teste
a adaptar.

### 4. Rust `stage_core`: harness, Thumb-2 e patch dry-run — médio a alto valor

- `thumb2.rs` (BL, B.W, MOVW/MOVT, LDR/STR, VFP etc.) e `patch.rs` podem ser
  a base de um patch builder do GP-180, com aplicação/reversão em memória.
  O GP-180 também é Cortex-M7; bom alvo de `no_std`.
- O padrão de 19 testes + CLI reproduzível + saída JSON é modelo para o
  harness `gp180_*` (nosso `emu_chain_map.py` ainda é protótipo isolado).
- `htfw.rs` e CRC do container podem ser comparados com o nosso Python; lembrar
  que o número de seções e o layout GP-180 são diferentes (aqui d é
  biblioteca relocável, não firmware SHARC).

### 5. Footswitches e UX de cena — médio valor

O Stage documenta `stomp_click[7]`, `stomp_hold[7]`, `combine_click` e o
enum `FS_FUNC_*` (21 valores), com código de cena 27..31 e CTRL. Isso é um
formato de preset/teste útil, mas **o Stage não tem combos arbitrários nem
scanner físico fechado**. Para o objetivo “gestos mais interessantes”, o
desenho do Tank Pro (curto/duplo/hold, combos A+B, modo cena) continua
melhor referência. O Stage ajuda na persistência (campos de hold/combine no
preset) e na validação de valores de ação.

### 6. O que não se aproveita diretamente

- Endereços, opcodes, `E3` SHARC+ (`.ldr`, 44,1 kHz, blocos #202/#348),
  tabela de custos do Stage (18 módulos/609 algoritmos), enum `FS_FUNC_*` e
  protocolo IPC `0x3001xxxx`: são específicos do Stage.
- O “30 blocos” do Stage é **simulação offline**, não implementação provada
  em hardware; a própria checklist mantém o gate físico.
- O GP-180 não tem o par de núcleos A/B nem a HAL do ADSP-21573; o
  particionador `FUN_0004a0a0` do Stage não se aplica literalmente. O que se
  aplica é o método: pesar algoritmos, considerar só o que está ativo e
  medir no alvo.

## Aplicação concreta recomendada

1. **Primeiro uso**: pegar `stage_dsp.c/.h` e o `verify_c99` e rodar os três
   kernels num harness de 48 kHz; ver o que cabe dentro de um bloco VFX.
   `UniversalBlend` é o menor e mais direto.
2. **Segundo**: construir o orçamento do GP-180 por algorithm-cost, com
   sonda sobre a tabela de custo do firmware oficial (funções já conhecidas
   do mostrador DSP) e comparar “todos os slots” × “só cena ativa”.
3. **Terceiro**: usar o modelo de cena do Stage para o sidecar de 4 cenas
   A–D do GP-180, com snapshots de enable + 15 floats/slot e troca por delta.
4. **Quarto**: aproveitar `thumb2.rs`/`patch.rs` do `stage_core` no patch
   builder do GP-180; não importar os binários/SHARC.

**Nota:** este documento cobre o que *é aproveitável*; não altera o mapa do
executor do GP-180 nem valida qualquer escrita no pedal.
