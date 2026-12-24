# GP-180 — emulador de funções e caminho NAM (notas de 09/12/2026)

Como rodar código do firmware sem o pedal, o que já foi medido e onde o caminho trava.

## 1. Emulador (Unicorn 2.1.4)

Arquivo: `work/gp180/emu_gp180.py`.

### Receita que funciona

```python
uc = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
uc.ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M7)      # sem isso, VFP = invalid instruction
uc.mem_map(0xE000E000, 0x1000)
uc.mem_write(0xE000ED88, struct.pack("<I", 0x00F00000))   # CPACR: habilita CP10/CP11
uc.reg_write(UC_ARM_REG_PC, addr | 1)           # bit Thumb obrigatório em M-class
uc.emu_start(addr | 1, MAGIC_LR)
```

Três armadilhas, todas silenciosas:

| Sintoma | Causa | Correção |
|---|---|---|
| `UC_ERR_INSN_INVALID` na primeira instrução | `UC_MODE_MCLASS` sozinho emula Cortex-M3 **sem FPU** | `ctl_set_cpu_model(UC_CPU_ARM_CORTEX_M7)` |
| idem, mesmo com o modelo certo | FPU desligada no CPACR | escrever `0x00F00000` em `0xE000ED88` |
| idem, com FPU ligada | `PC` par faz o Unicorn decodificar ARM | `PC = endereço \| 1` |

### Mapa de memória

| Base | Tamanho | Conteúdo carregado |
|---|---|---|
| `0x00000000` | 1 MB | ITCM — metade b1 do payload em `0x28` (220.153 B) |
| `0x20000000` | 1 MB | DTCM — stack (`0x200F0800`) |
| `0x20200000` | 1 MB | OCRAM — buffers de trabalho |
| `0x60000000` | 16 MB | XIP — c em `0x60740000`, d em `0x60800000`, e em `0x609C0000`, f em `0x60A80000` |
| `0x80000000` | 8 MB | SDRAM — metade b2 (5.108.521 B) |

### Convenção de chamada

AAPCS: argumentos 0–3 em `r0`–`r3`, **o 5º na pilha em `[SP+0]`** (não em `SP-4` — esse erro
custou uma rodada: o staging recebia flag nula e retornava em 154 instruções).

`python emu_gp180.py call <endereço> <r0> [r1] [r2] [r3]` chama e imprime `r0`.

## 2. O caminho NAM em emulação

Arquivos: `emu_nam.py` (staging + camadas) e `emu_nam_model.py` (com `.namb`).

### Ligação entre as peças

```
0x60856A88  handler do modelo  — valida a magia "BMAN", monta ponteiros, zera estado
0x60856FB0  staging            — calcula coeficientes e chama o kernel 12x (uma por camada)
0x6085E5C0  kernel             — convolução por camada, ring de 64 amostras, 3 canais
```

Estado global que importa: `0x0006070C` = "há modelo NAM carregado". Se estiver zero, o
staging só aplica ganho e retorna.

### Custo medido (pesos zerados, caminho completo executado)

| Métrica | Valor |
|---|---|
| Instruções para 64 frames | **339.558** |
| Instruções por frame | **5.306** |
| A 48 kHz | **254,7 M instruções/s** |
| MACs por amostra (estático) | ~1.800 |
| Instruções por MAC | **≈ 2,9** |
| 600 MHz, IPC 1 | 42,4% do núcleo |
| 600 MHz, IPC 1,5 | 28,3% |
| 300 MHz, IPC 1 | 84,9% |

Interpretação: o mostrador do pedal (74% medido pelo usuário) fica **coerente** com esse custo
— seja um núcleo a ~300 MHz, seja 600 MHz com IPC ~0,7 por causa do XIP. A estimativa de 14%
feita pelo `nam2namb` conta apenas MACs e ignora as ~1,1 instruções de apoio por MAC.

### Estado do teste com modelo real

O `.namb` convertido do usuário (`1966 B15NF RE20 1073.namb`, 7.980 B):

| Campo | Valor |
|---|---|
| magia | `BMAN` (`0x4E414D42`) |
| +0x04 | 1 |
| +0x08 | `0x1F2C` = 7.980 (tamanho total) |
| +0x0C | `0x1F0` (offset do payload — é o `piVar2[3]` usado pelo handler) |
| +0x10 | `0x74F` = 1.871 pesos |
| +0x14 | `0x19D` |
| +0x18 | `0xE68CDB31` (CRC provável) |

**Bloqueio atual**: ao chamar `0x60856A88` com esse descritor, a execução para em
`0x60856EDE` com instrução inválida, e a área de pesos em ITCM
(`0x51ED0..0x522B4`, 2.532 B) permanece **toda zerada**. Ou seja: o handler ainda não foi
convencido a copiar os pesos.

Hipóteses para o bloqueio:

1. O descritor que ele espera é mais largo que um único ponteiro (o código faz
   `piVar2 = *param_2` e depois `piVar2[3]`, sugerindo uma estrutura em dois níveis).
2. Ele espera que o `.namb` esteja em região de flash (XIP), não em OCRAM — pode haver
   checagem de faixa.
3. A instrução inválida é um salto para ponteiro de função não inicializado.

## 3. Áreas de pesos e buffers (ITCM)

O staging chama o kernel com pares fixos (destino, estado, origem, contagem):

| Chamada | Bloco |
|---|---|
| `(0x522B4, 0x604F4, 0x51ED0, 1)` … `(0x558B4, 0x60544, 0x52238, 1)` | 1ª metade das camadas |
| `(0x20217400, 0x6053C, 0x521E8, 0x65)` / `(0x2021A400, 0x60540, …)` | camadas com buffer grande em OCRAM |
| `(0x20220400, …)`, `(0x20223400, …)`, `(0x20229400, …)`, `(0x2022C400, …)` | idem, 2ª e 3ª metades |

Só duas funções referenciam esses endereços: `0x60856A88` e `0x60856FB0`. **Nenhuma função
decompilada escreve os pesos** — o loader que copia do `.namb` para ITCM usa ponteiro
calculado e não apareceu na busca por literal.

## 5. Progresso de 09/12 (tarde): shim de FP64 e handler completo

### O bloqueio era o Unicorn, não o firmware

A parada em `0x60856EDE` era `vcvt.f64.f32 d8, s4` — **conversão para precisão dupla**, que o
modelo Cortex-M7 do Unicorn não implementa. O firmware usa FP64 para calcular coeficientes
(raiz, divisão), o que é legítimo: o Cortex-M7 do RT1046 tem FPU com precisão dupla.

Criado `work/gp180/emu_fp64.py`: um mini-intérprete que intercepta as instruções VFP de 64
bits, executa em Python e retoma a emulação. Cobre:

`vcvt.f64.f32`, `vcvt.f32.f64`, `vfma.f64`, `vmul.f64`, `vadd.f64`, `vsub.f64`,
`vdiv.f64`, `vsqrt.f64`, `vmov.f64`, `vldr.f64`, `vstr.f64`

### Lição técnica: mudar o PC dentro do hook não funciona

`uc.reg_write(PC, novo)` dentro de `UC_HOOK_CODE` é ignorado: o Unicorn continua o bloco
traduzido. A solução que funciona é **parar e retomar**:

```python
def hook(uc, address, size, user):
    if emu_fp64.handle(uc, address, size):   # já escreveu o PC novo
        pass                                  # handle() chamou uc.emu_stop()

pc = addr | 1
while pc != MAGIC_LR:
    uc.emu_start(pc, MAGIC_LR, count=0)
    pc = (uc.reg_read(PC) & ~1) | 1
```

### Resultado

| Etapa | Estado |
|---|---|
| `0x60856A88` (handler do modelo, com `.namb` real) | **completa** — 31.267 instruções, 7 conversões f64 emuladas |
| Área de pesos ITCM `0x51ED0..0x522B4` | **ainda zerada** |
| `0x60856FB0` (staging) | retorna após **154 instruções** (só o caminho de ganho) |

Ou seja: o handler agora roda até o fim, mas **não copia os pesos**, e o staging continua
saindo antes das 12 chamadas ao kernel.

### Hipóteses para o próximo passo

1. O staging checa um ponteiro/flag que não é o byte `0x6070C` que estamos marcando — o
   decompilado usa `register0x00000054` (`BADSPACEBASE`), sinal de acesso via registro de
   base que a emulação pode não reproduzir.
2. O loader dos pesos não é o handler: pode ser uma função de carga do slot (protocolo USB
   ou boot), que ainda não localizamos.
3. O `.namb` pode ter de estar em flash (XIP) e não em OCRAM: os ponteiros `0x51ED0`/`0x521E8`
   são ITCM, mas a origem da cópia pode ser checada por faixa.

### Linha de base já utilizável

Independentemente dos pesos, o custo do caminho NAM **com pesos zerados** está medido:
**5.306 instruções/frame** (339.558 para 64 frames). Qualquer kernel reescrito pode ser
comparado a esse número no mesmo emulador.

## 7. Rastreio de escritas e a ordem que importa (09/12, fim do dia)

Hook de escrita sobre `0x60400..0x60800` e `0x51ED0..0x522B4` durante handler + staging:

| Quem escreve | O que grava |
|---|---|
| `0x60856AB2..0x60856B24` (handler) | parâmetros convertidos em `0x60554..0x60584` (`0x3C2B8FC3`, `0xC0BE147B`, `0x3F800000`) |
| `0x60856A2C/0x60856A30` (memset auxiliar) | **zera** `0x522B4..` (área de histórico/pesos) |
| `0x60856FE8..0x60857038` (staging) | os mesmos parâmetros em `0x60550..0x60578` |

Ninguém escreve a **tabela de ponteiros de camada** em `0x604F4..0x6054C`: ela permanece
toda zero, e por isso o kernel lê pesos nulos e a saída é silêncio.

### Convenção de argumento do staging (confirmada)

| Convenção | Instruções | Saída |
|---|---|---|
| flag no `r3` (4º argumento) | 154 | sinal presente (só o ganho) |
| flag na **pilha**, `[SP+0]` (5º argumento) | **339.558** | zero (pesos nulos) |

### A ordem importa

Rodar o **handler primeiro** e o staging depois faz o staging sair em 154 instruções — algo
que o handler deixa no estado impede o caminho do kernel. Rodando o staging **sozinho** (com
`0x6070C = 1` escrito à mão), ele percorre as 339.558 instruções e as 12 camadas.

Consequência prática: para medir com modelo, **não** se chama o handler no mesmo emulador.

### O que falta

O **loader** que preenche `0x604F4..0x6054C` com ponteiros para os pesos do `.namb`. Não é o
handler (`0x60856A88`), que apenas zera a área; não é o staging (`0x60856FB0`). Deve ser a
função que carrega o slot de modelo — provavelmente no caminho do protocolo USB ou do boot,
ainda não localizada.

## 9. O loader não está no app ARM (busca exaustiva, 09/12)

Para achar quem preenche a tabela de ponteiros de camada (`0x604F4..0x6054C`) e os buffers
(`0x51ED0..0x522B4`), esgotamos as buscas:

| Busca | Resultado |
|---|---|
| Literais na faixa `0x51E0..0x522FF` em todas as funções | **2 funções**: só `0x60856A88` e `0x60856FB0` |
| Escritas por offset (`+ 0x4F4`, `+ 0x53C`, `0xED0`) | **0** |
| Ponteiros literais (`u32 == 0x0604F4` etc.) em todo o payload | **0** |
| Funções criadas na 2ª e 3ª passadas (alvos de chamada) | **2.208 novas**, nenhuma toca essas áreas |
| Hook de escrita no emulador durante handler + staging | só o próprio handler/staging escrevem (e zeram) |

**Conclusão**: o app ARM (Cortex-M7) não é quem carrega os pesos na ITCM. As hipóteses que
sobram:

1. **DMA**: um transferidor (eDMA/FlexSPI) copia do flash para ITCM; o destino viria de um
   registrador, sem literal visível.
2. **Outro núcleo/chip**: os pesos chegam por um handoff (o Bluetooth RISC-V da região h, ou
   um DSP separado) para uma área compartilhada, e o app só consome.
3. **Carga em tempo de boot pelo bootloader**, fora das regiões que decompilamos.

Nenhuma dessas é verificável só com análise estática do app; a (1) é a mais provável, porque o
padrão de três buffers grandes em OCRAM (`0x20217400`, `0x2021A400`, `0x20220400`…) sugere
transferência por DMA, não cópia por software.

### Corpus final

| Conjunto | Funções |
|---|---|
| b1 (ITCM) + adicionais | 498 + 270 + 566 |
| b2 (SDRAM) + adicionais | 2.478 + 555 + 1.271 |
| d (MainDSP) + adicionais | 1.228 + 413 + 371 |
| **Total (com sobreposição entre passadas)** | **≈ 7.650** |

## 11. Rastreio do DMA (09/12, fim)

Busca por registradores de transferência em todas as ~7.650 funções:

| Periférico | Endereço | Funções que tocam |
|---|---|---|
| eDMA | `0x400E8000` | **1**: `FUN_0000D1E0` |
| FlexSPI | `0x402A8000` | 0 |
| SAI (áudio) | `0x40380000` | 1: `FUN_00021786` |
| NVIC/SCB | `0xE000E000` | 8 |

`FUN_0000D1E0` é um **helper genérico de canal de DMA**: recebe `(buffer, base, canal)`,
valida `canal < 0x20`, checa se a base é `0x400E8000`, calcula o TCD em
`base + canal*0x20 + 0x1000`, zera os campos e habilita a interrupção do canal no NVIC.

Chamadores: `0x00022590`, `0x00014C48`, `0x000227D8` (e ele próprio).

**O que isso descarta**: um DMA com destino literal em `0x604F4` — não existe esse literal em
lugar nenhum do firmware. Se os pesos chegam por DMA, o destino é **calculado** (base + offset
de struct), o que exige reconstruir a struct do descritor de modelo — trabalho de análise de
fluxo de dados, não de busca por constante.

## 12. Situação e opções

O caminho "tocar áudio do `.namb` dentro do emulador" está bloqueado não por falta de
ferramenta, mas por uma peça de firmware que não conseguimos localizar estaticamente: quem
preenche `0x604F4..0x6054C` e `0x51ED0..0x522B4`.

O que **está pronto e é utilizável hoje**:

- emulador funcional (FPU, FP64, memória mapeada, chamada de função arbitrária);
- custo do caminho NAM medido: **5.306 instruções/frame** (linha de base para qualquer kernel
  novo);
- todas as funções do app decompiladas (≈7.650) e 3.659 anotadas em PT-BR.

Opções daqui:

1. **Emulação de boot completa** — mapear o bootloader e rodar a imagem do zero; é o único
   caminho que reproduz a carga do modelo, mas exige emular FlexSPI, clocks e SDRAM.
2. **Seguir o protocolo** — achar o handler de "carregar slot NAM" no caminho USB/editor e
   reproduzir o pacote; aí o loader aparece em execução.
3. **Usar o emulador só para benchmark** — sem áudio real, mas já permite medir e comparar um
   kernel reescrito contra a linha de base de 5.306.
