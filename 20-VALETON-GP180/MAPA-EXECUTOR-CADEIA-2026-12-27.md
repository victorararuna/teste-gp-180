# GP-180 — mapa do executor da cadeia (PendSV em b1)

**Data:** 27/12/2026  
**Estado:** descoberta estática; o laço ainda não foi executado no emulador.  
**Objetivo:** onde a ordem dos slots é percorrida, quais buffers são passados e
onde ocorre a soma — primeiro passo para paralelo, cadeia livre e mais blocos.

## 1. Achado principal (e correção de premissa)

O laço que percorre a cadeia **não está na região `d`**. Ele é o **handler
PendSV da região `b1` (ITCM), em `0x0001E208`**. A tabela de vetores em
`b1` tem `0x38 → 0x0001E209` (Thumb).

A região `d` é uma **biblioteca de algoritmos relocável**, não um aplicativo
autônomo de segundo núcleo. O carregador `FUN_00003EB4` recebe:

```
r0 = 0x81400000          (destino em SDRAM; literal em 0x27290)
r1 = 0x00200000          (limite de tamanho)
r2 = 0x60800000          (cabeçalho/imagem a carregar)
```

O call site é `0x000271F2`, dentro de `FUN_00026E70` (inicialização). O
cabeçalho em `0x60800000` tem `0x14 = 12` grupos e `0x0C = 0x12E3F0` bytes;
os 12 grupos têm contagens `24, 5, 27, 2, 59, 4, 1, 5, 18, 15, 12, 1`
(173 descritores de efeito no total — é um catálogo de algoritmos, não a
ordem de slots). O loader confere soma de bytes, tamanho e relocaliza os
ponteiros internos.
Depois da carga, **um endereço anotado em `d` como `0x608xxxxx` corresponde a
`0x814xxxxx`** (deslocamento `+0x1AC00000`). Ex.: `0x60856FB0 → 0x81456FB0`.
Isso explica por que não se achavam ponteiros absolutos para os algoritmos
no payload: eles são corrigidos pelo loader.

> A anotação anterior “`d` MainDSP = segundo núcleo ARM em XIP” era uma
> hipótese. O carregador e a ausência de periféricos em `d` indicam
> biblioteca chamada pelo mesmo MainMCU. A prova definitiva seria um trace
> em hardware; a evidência estática é forte.

## 2. O laço, instrução a instrução

`FUN_0001E208` fica em `b1` (`0x0001E208..0x0001F15C`, 3.930 B). O trecho
principal (endereços do binário em `b1`, decompile `b1itcm`) é:

```
0x1EB36  BL 0x8DE8      ; count = *(u32 *)(0x2025BB8C + 0x9FC)
0x1EB3A  AND FP, R0,#0xFF
...
0x1EB90  BL 0x467C      ; slot = byte[0x2025AB8C + 0x1A14 + k]
0x1EB9A  BL 0x4664      ; param_ptr = 0x2025AB8C + slot*0x3C + 0x1A38
0x1EBA4  BL 0x463C      ; enabled = (*(u32 *)(0x2025BB8C+0xA00) >> slot) & 1
0x1EBB8  ADD R1, SP,#0x940
0x1EBBC  MOV R0, slot
0x1EBBE  BL 0x4300       ; dispatch(slot, &state)
...
0x1EBD4..0x1EBDA        ; k++, cmp k,count, BLO 0x1EB8E
```

O loop usa um **contador**, não percorre os 12 bytes sempre. O contador
`0x2025C588` é preenchido no init por `FUN_00004104()`, que devolve o campo
`+0x14` do contêiner carregado (12 grupos), e é limitado a 12 por
`FUN_00026E70`. Os 12 valores são, na prática, a **sequência de slots que o
PendSV executa**.

### Endereços de estado relevantes

| Símbolo lógico | Endereço | Conteúdo |
|---|---|---:|
| `stateA` | `0x2025AB8C` | cópia do preset em RAM a partir de `stateA+0x200`; também tabela de parâmetros |
| `stateB` | `0x2025BB8C` | flags/estado do motor; base usada por `get_count` e `get_enabled` |
| **ordem usada pelo loop** | `0x2025C5A0` | `stateA+0x1A14`, 12 bytes (lida por `0x467C`) |
| parâmetros por slot | `0x2025C5C4` | `stateA+0x1A38`, 12 × `0x3C` B (15 floats/slot) |
| contador do loop | `0x2025C588` | `stateB+0x9FC`, u32 (0..12) |
| máscara de enable | `0x2025C58C` | `stateB+0xA00`, bit `slot` = enable |
| flags especiais do CAB | `0x2025C894` | `stateA+0x1D08`; `0x4650(0/1)` |

`FUN_0000AE84` copia `/stateA+0x278..+0x283/` para `+0x1A14..+0x1A1F` (ordem
de trabalho) e `/stateA+0x2B4..+0x583/` para `+0x1A38..` (parâmetros). A
cópia do `.prst` em `stateA+0x200` dá a correspondência geométrica
`0x278 = 0x78+0x200` (ordem) e `0x2B4 = 0xB4+0x200` (parâmetros do bloco 0).
**Ainda não localizei o parser que escreve a cópia em +0x278 a partir do
arquivo**, mas a geometria e o consumidor (`0x467C`) encaixam.

## 3. O dispatcher de slot e o estado que ele recebe

`FUN_00004300(slot, state)` (`b1 0x4300`) é minúsculo:

```c
if (slot < 12) {
    obj = *(u32 *)(0x20266760 + slot*4);     // tabela de 12 objetos
    if (obj)
        (*(void(**)(...))(obj + 0x20))(...);
}
```

A tabela é o global `_DAT_00004338` (`0x20266760`), também usada por
`FUN_000042E2` para o método `obj+0x1C` (aplicação/atualização de parâmetros).
Os objetos associados têm assinatura/magic `0xFFAA55AA` (`0x4100`) e são
carregados pela via de `FUN_00004074`/`FUN_00003EB4`. **Quais são exatamente
os 12 ponteiros de processo em `obj+0x20` (e se apontam para algoritmos da
`d` relocada) é o próximo elo a desreferenciar em runtime.**

O `state` de `0x4300` é montado no stack em **`SP+0x940`**:

| Offset | Valor | Uso provável |
|---:|---|---|
| `+0x00` | `SP+0x0000` | buffer principal, `float[128]` = 64 frames estéreo intercalado (512 B) |
| `+0x04` | `SP+0x0D68` | buffer auxiliar, `float[133]` (532 B) |
| `+0x08` | `0x40` (u16) | nº de frames (64) |
| `+0x0C` | `stateA + slot*0x3C + 0x1A38` | parâmetros escalados do slot |
| `+0x10` | byte enable | vem de `0x463C` (máscara `stateB+0xA00`) |
| `+0x14` | `60000/BPM` | intervalo/tempo (u32) |
| `+0x18` | 0 (u16) | campo de tempo/tap |
| `+0x1C` | timestamp | marca de tempo de `0x22E08` |

O slot **CAB (índice 6)** tem tratamento especial: o loop geral o pula quando
as flags de `0x4650(0/1)` estão ligadas, e o PendSV o chama separadamente em
`0x1EC3E`/`0x1ED06` com troca de canais — o mesmo padrão de `cab_isolate` da
fonte aberta Ampero Mini. Os demais slots usam o loop normal.

### A cadeia stock é in-place

`0x4300` recebe **o mesmo ponteiro de buffer principal** para cada slot
chamado; os processos dos slots trabalham sobre esse buffer. Não há “soma de
12 saídas” entre slots: é uma cadeia serial in-place. O que existe depois é
uma **mixagem de barramentos/estágios** já no fim do PendSV.

## 4. Buffers e soma final

- **Buffer principal:** `afStack_fc8` = `float[128]` em `SP+0` (comparável ao
  `float_audio_buff` do Ampero Mini). É o 1º argumento passado a cada slot.
- **Buffer auxiliar:** `afStack_260` em `SP+0xD68` (`float[133]`); é o 4º
  argumento e está presente em todo o loop. O papel semântico exacto ainda
  não foi confirmado (não chamar de “dry” sem prova).
- Outros buffers de trabalho do mesmo handler: `afStack_cb8` (396 floats),
  `afStack_660` (128), `auStack_460` (128), `afStack_260` (133). Vários são
  zerados a cada bloco no começo do caminho (linhas ~240–247 do decomp).
- **Acumulador final planar:** `0x2025A1C4`. No fim do handler, há um loop
  (instruções `0x1F02E..0x1F052`) que, para cada frame `i=0..63`:

  ```
  *(float *)(0x2025A1C4 + 4*i)       += afStack_fc8[2*i]      // L
  *(float *)(0x2025A1C4 + 0x100 + 4*i) += afStack_fc8[2*i+1]   // R
  ```

  (o `+0x100` é 64 floats: os dois canais são planares, L e R).
- Depois disso o mesmo loop aplica ganho/fade, limita e grava a saída
  empacotada em `iStack_cbc`: um buffer duplo em
  **`0x202590E0` / `0x202592E0`** (cada um 0x200 B), selecionado pelo
  alternador em `0x20258048` (`_DAT_0001E61C[2]`), que é invertido a cada
  bloco.
- Há ainda somas internas por volta das linhas 754–764 e 798–805 do
  decompilado (mistura de até quatro contribuições no buffer principal).
  São mixagens dos barramentos do próprio motor stock, **não** um roteador
  de cadeias paralelas arbitrárias.

## 5. Por que isso destrava o paralelo

O `state` passado a `0x4300` é **construído no stack**, com os ponteiros de
buffer nos campos +0x00/+0x04. Isso sugere que o dispatcher aceita ser
chamado com **outro par de buffers** sem tocar nos algoritmos da biblioteca
relocada:

1. copiar o sinal do buffer principal para 2–4 buffers de ramo;
2. para cada ramo, percorrer os slots a ele atribuídos (pela nova tabela de
   routing) com `0x4300(slot, state_do_ramo)` — usando o mesmo dispatcher;
3. somar os buffers dos ramos no buffer principal, com ganhos/polaridade/pan,
   antes do pós-processamento.

O ponto de entrada natural para o patch é o laço `0x1EB36..0x1EBDA` (ou o
bloco em volta de `0x1EBEE` etc.que faz o CAB). Hoje o loop sempre chama
`0x467C(k)` (ordem) e `0x4300`; para paralelizar é preciso substituir essa
iteração simples por outra que conheça o roteamento.

**Aumentar o número de blocos é um segundo problema:** a tabela de objetos
tem 12 entradas, a ordem tem 12 bytes, os parâmetros são 12 × 0x3C e o
`init` limita o contador a 12. Para ter mais posições é preciso criar
instâncias extras (tabela/ordem/params/flags próprios) e mexer nesses
limites; não basta trocar o contador. O caminho de menor risco continua:
primeiro paralelo e routing usando os 12 slots existentes; depois slots
extras.

## 6. O que ainda falta (curto prazo)

1. Executar o **loader `0x3EB4`** no emulador com destino `0x81400000` e
   inspecionar a tabela de objetos em `0x20266760`: resolver
   `table[slot]`, `[obj+0x20]` e os alvos relocados em `d`.
2. Um trace no emulador do PendSV (`0x1E208`) — ou de um caminho mínimo que
   monte o `state` do stack — confirmando os 12 despachos, os argumentos e
   o acumulador `0x2025A1C4`.
3. Confirmar o parser que leva `.prst+0x78 → stateA+0x278 → +0x1A14` (hoje
   a correspondência é geométrica e consistente, mas o writer não foi lido).
4. Só então: protótipo de 2 ramos com buffers adicionais e mix; preservar o
   write‑back do buffer principal para o pós-processamento.

## 7. Evidência bruta

- `work/gp180/flat/gp180.00000000.bin` (b1): vetor `0x38 = 0x0001E209`;
  `FUN_0001E208`; calls em `0x1EB36/0x1EB90/0x1EBBE`; Ponteiro literal
  `0x27290 = 0x81400000` usado em `0x271EA`; call do loader em `0x271F2`.
- Decompilados:
  `ghidra_out/b1itcm/decomp_all/0x0001e208.c`, `0x00004300.c`,
  `0x00003eb4.c`, `0x0000ae84.c`; `b1_all/decomp_all/0x0000467c.c`,
  `0x00008de8.c`, `0x0000463c.c`, `0x00004664.c`.
- Decisão de estado: `stateA = 0x2025AB8C`, `stateB = 0x2025BB8C`,
  `order = stateA+0x1A14`, `params = stateA+0x1A38`, `count = stateB+0x9FC`,
  `enable mask = stateB+0xA00`.
- `work/gp180/chain-executor-map.json`: os mesmos dados em forma legível por
  máquina.
