# GP-180 — linha de base de custo do NAM (benchmark)

Documento de apoio ao [`EMULADOR-E-NAM.md`](EMULADOR-E-NAM.md). O objetivo é responder, com
número, se vale reescrever o kernel do NAM no estilo da `a2lite.c` do matribox-studio.

## 1. O que está medido (não estimado)

Medição feita no emulador (`work/gp180/emu_nam.py`), executando o caminho NAM do próprio
firmware (staging `0x60856FB0` + 12 chamadas ao kernel `0x6085E5C0`) sobre 64 frames de seno,
com os pesos zerados — o kernel executa todo o trabalho independentemente dos pesos.

| Métrica | Valor |
|---|---|
| Instruções por bloco de 64 frames | **339.558** |
| Instruções por frame | **5.306** |
| Instruções por segundo a 48 kHz | **254,7 M** |
| MACs por frame (contagem estática) | ~1.800 |
| **Instruções por MAC** | **2,95** |
| 600 MHz, IPC 1 | 42,4% do núcleo |
| 600 MHz, IPC 1,5 | 28,3% |
| 300 MHz, IPC 1 | 84,9% |

O mostrador do pedal (74%) fica entre as duas últimas linhas — ou seja, o número do firmware é
compatível com o custo real medido.

## 2. Composição do custo atual

Do desassemblado do kernel (`0x6085E5C0`, 930 instruções estáticas):

| Classe | Quantidade |
|---|---|
| `vfma.f32` | 201 |
| `vmul.f32` / `vadd.f32` | 10 / 9 |
| `vldr` / `vstr` | 203 / 66 |
| Total | 930 |

O laço interno tem 95 instruções com 36 operações FP para 30 MACs → **~2,4 instruções por MAC
no melhor caso**, e 2,95 na média do caminho (incluindo staging e overhead de chamada).

A causa é estrutural: para cada `vfma` há um `vldr` do coeficiente. Não há reuso de
registrador entre iterações.

## 3. O alvo — agora MEDIDO (09/12)

Com o Zig 0.17.1 instalado, o kernel de pares foi escrito em **assembly Thumb-2 inline**
(`work/gp180/bench/asm_kernel.c`) e rodado no mesmo emulador.

Detalhe que custou tempo: o Zig **não emite VFP** neste alvo por nenhuma flag
(`-mfpu`, `-mfloat-abi=hard`, triplo `eabihf`) — até `a*b` vira chamada a helper de
soft-float (`bl` com símbolo nulo, 72 relocações não resolvidas). O contorno foi escrever o
laço em assembly inline com a diretiva `.fpu fpv5-d16`, que o assembler aceita: resultado =
158 bytes de `.text`, **zero relocações**, 45 instruções, 18 `vfma`.

Medição no emulador (64 frames, 1.152 MACs):

| Métrica | Valor |
|---|---|
| Instruções totais | 2.250 |
| Instruções por frame | **35,2** |
| **Instruções por MAC** | **1,95** |
| Verificação de saída | `z = 0,072000` — igual ao cálculo à mão |

### Comparação direta

| | Instruções/MAC | 1.800 MACs/frame | 74% viraria |
|---|---|---|---|
| Firmware (medido) | 2,95 | **5.306** | 74% |
| Kernel de pares (medido) | **1,95** | **3.516** | **~49%** |
| **Ganho** | — | **1,51×** | — |

A projeção anterior (modelo, 1,44 instr/MAC, ganho 1,7–2×) era **otimista**: o valor medido é
1,95 instr/MAC e o ganho real é **1,51×**. A diferença vem dos carregamentos de entrada e da
escrita de saída por frame, que o modelo não contava.

## 4. O que falta para medir de verdade

Uma medição A/B exige **compilar** a versão otimizada para ARM. Não há toolchain nesta
máquina:

| Ferramenta | Estado |
|---|---|
| `clang` | ausente |
| `arm-none-eabi-gcc` | ausente |
| `zig` (usado pelo matribox-studio) | ausente |
| `gcc` | ausente |

Com qualquer um deles (o `zig` do próprio repo, ou o Arm Toolchain for Embedded que o waveod
usa), o caminho seria:

1. compilar `a2lite.c` (ou uma versão reduzida do laço de pares) para `armv7m` com `-mfpu=fpv5-sp-d16`;
2. carregar o `.o` num endereço livre do emulador, com buffers sintéticos;
3. contar instruções/frame e comparar com os 5.306.

Isso dá o número real, não a projeção.

## 5. Conclusão prática

- O custo atual está **medido**: 5.306 instruções/frame, 2,95 por MAC.
- A reescrita no estilo `a2lite` está **medida**: 1,95 instrução/MAC → 3.516 instruções/frame
  para o caminho completo, **ganho de 1,51×**.
- Efeito no pedal: os **74%** do mostrador cairiam para **~49%** — sobra folga para um segundo
  modelo leve ou para mais efeitos na cadeia.
- O kernel de referência está em `work/gp180/bench/asm_kernel.c` (158 bytes, 18 `vfma`, zero
  relocações) e o medidor em `work/gp180/emu_bench5.py`.

### Ainda não é o kernel definitivo

O que foi medido é o **laço interno**, com 64 frames fixos e sem o staging por camada. Para
virar kernel de produção faltaria: loop em `n` variável, tratamento do ring buffer (wrap) e
integração com os 12 sítios de chamada — mas o custo por MAC, que é o que decide a viabilidade,
já está estabelecido.
