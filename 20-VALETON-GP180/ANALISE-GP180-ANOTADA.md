# Valeton GP-180 v1.1.1 — análise completa do firmware (relatório consolidado)

Substitui a versão de 07/12/2026. Aquela análise partiu de uma premissa errada (regiões
recortadas do stream comprimido, decompiladas em endereço de carga incorreto); os números e
conclusões abaixo foram refeitos sobre o payload real. Documentos irmãos:
[`HTFW-FORMATO.md`](HTFW-FORMATO.md) (container, em detalhe) e [`GP180.md`](GP180.md)
(plataforma).

## 1. Sumário executivo

| Item | Situação |
|---|---|
| Container HTFW | **decifrado** — inclui a compressão LZO1X do payload |
| Reempacotamento | **byte-idêntico** ao arquivo oficial; patches aceitos pelo validador da Valeton Suite |
| Integridade | dois CRC-16/MODBUS; **não há assinatura digital** |
| Funções decompiladas | **5.442** (b1 498 + b2 2.478 + d 1.228 + 1.238 criadas em 2ª passada) |
| Funções anotadas | **3.659 de 3.659 elegíveis** (100%) |
| Custo do NAM A2 | **~1.800 MACs/amostra** — bate com a estimativa do tool (1.731, erro de 4%) |
| Mostrador "DSP %d%%" | cadeia rastreada até uma **tabela de custo declarado**, não medição de ciclos |
| Arte de UI | **132 imagens** extraídas e substituíveis |
| Telas LVGL | **15 telas** com geometria e endereços das constantes |

## 2. Método

1. Decodificação do container (escape/CRC/LZO) — `work/gp180/decode_v111.py`,
   `work/gp180/lzo1x.py`.
2. Mapa de carga real — `flat_image.py` (do repo público `gp150-htfw`) revelou que a seção b
   **é copiada em duas metades**, não executada no lugar.
3. Ghidra 12.1.4 headless, `ARM:LE:32:v7`, Thumb, uma importação por região e base.
4. Anotação integral com **Qwen4 35B-A3B local** (llama.cpp em `127.0.0.1:8081`), sem tokens
   externos — `tools/gp180_annotate_qwen4.cjs`.
5. Segunda passada do Ghidra para funções que existiam mas não foram criadas (alvos de
   chamada órfãos) — `work/ghidra/scripts/CreateFuncsAtList.java`.

## 3. O container

```
0x00  "HTFW"
0x04  CRC-16/MODBUS do arquivo, de 0x06 até o fim   (BIG-ENDIAN)
0x06  versão do formato (=1)
0x08  tamanho do arquivo
0x0C  modelo ("GP-180")
0x1C  versão 'V' + major + minor + patch
0x20  release / 0x21 flag de compressão / 0x22 nº de seções
0x24  tamanho do payload descomprimido
0x38  tabela de seções (16 B): u16 CRC, u8 pad, u8 tag, u32 flash, u32 off, u32 len
0xA8  u32 tamanho do payload (repetido)
0xAC  stream LZO1X  ->  8.131.192 B
```

- **Compressão**: LZO1X sobre o payload inteiro. Decodificar em **0xAC** (um byte antes ou
  depois falha). O stream termina em `11 00 00`.
- **CRC por seção**: CRC-16/MODBUS dos dados, gravado com os dois bytes trocados.
- **Verificação**: as 7 seções conferem; e o compressor usado pelo fabricante é o
  `minilzo_plugin.dll` que a Valeton Suite instala — reproduz o stream **byte a byte**.
- **Sem assinatura**: `checkCrc` da própria Suite aceita uma imagem alterada cujos CRCs foram
  recalculados (`0`), recusa a mesma imagem com CRC velho (`0xFFFFFFFF`).

## 4. Mapa de carga (o que roda onde)

| Peça | Arquivo no payload | Endereço | Tamanho | Como executa |
|---|---|---|---|---|
| b1 (app/controle) | 0x28 | **0x00000000** (ITCM) | 220.153 B | copiada |
| b2 (interface/UI) | 0x35C21 | **0x80000000** (SDRAM) | 5.108.521 B | copiada |
| c (dados) | 0x514F4C | 0x60740000 | 339.968 B | XIP |
| d (MainDSP) | 0x567F4C | 0x60800000 | 1.238.000 B | **XIP** (798 auto-referências) |
| e | 0x69633C | 0x609C0000 | 299.008 B | XIP |
| f | 0x6DF33C | 0x60A80000 | 262.144 B | dados (esparsos, 62% 0xFF) |
| g | 0x71F33C | — | 647.036 B | dados de alta entropia |
| h | 0x7BD2B8 | — | 16.320 B | firmware do BT (RISC-V) |

A tabela de carga de b está nos primeiros 0x28 bytes da seção: dois pares
(flash, tamanho) → (ITCM, SDRAM). Foi isso que corrigiu toda a análise.

## 5. Corpus de funções

5.442 funções decompiladas; 3.659 anotadas (100% das elegíveis, filtro `size ≥ 16` e
decompilação OK; 0 erros do modelo).

| Categoria | Funções |
|---|---|
| `desconhecido` | 2.154 |
| `audio-dsp` | **968** |
| `sistema-eventos` | 208 |
| `preset-nam` | 143 |
| `midi-usb` | 104 |
| `ui-lcd` | 73 |
| `flash-arquivo` | 6 |
| sem tag | 3 |

Distribuição por região (anotadas / desconhecido): b1 487/156, b2 1.646/1.421, d 923/391,
b1_add 145/50, b2_add 197/90, d111_add 261/46.

Índices por categoria: `work/gp180/ghidra_out/{b1itcm,b2sdram,d111,b1_add,b2_add,d111_add}/annotated/`.
Um `.md` por função: nome, endereço, tamanho, chamadas e um parágrafo em PT-BR.

## 6. Achados principais

### 6.1 O kernel do NAM (o que custa o modelo)

`FUN_6085e5c0` @ **0x6085E5C0** (região d, 2.676 bytes): convolução por camada, ring buffer
de **64 amostras**, **3 canais** (12 bytes/frame), stride de 12 e 201 `vfma.f32`.

Contagem a partir do código: 5 laços de 64 iterações × 30 MACs = 9.600 MACs por bloco de 64
frames = **150 MACs/frame**; × 12 camadas = **~1.800 MACs/amostra**.

A ferramenta `nam2namb` estima **1.731 MACs/amostra** para o submodelo `slim 0` — **erro de 4%**.

### 6.2 Por que o pedal mostra 38% e a estimativa dá 14%

Porque medem coisas diferentes:

| Métrica | Valor | O que conta |
|---|---|---|
| Estimativa do tool | 14% | MACs ÷ orçamento teórico do núcleo |
| Contagem de instruções | ~28% | `vfma` + `vldr` por MAC, IPC≈1, código em XIP |
| **Mostrador do pedal** | **38%** | tabela de custo da Valeton (ver 6.3) |

### 6.3 O mostrador "DSP %d%%" é estimativa, não medição

Cadeia completa, rastreada até a raiz:

| Etapa | Endereço | Papel |
|---|---|---|
| Widget | `0x8000450C` | formata `"DSP %d%%"` com um byte de `struct+0xd8+slot` |
| Alimentador | `0x80005AA8` | a cada 10 ciclos: `getter(slot)` → grava em `+0xd8` |
| Getter | `0x8000059C` → `0x0000923C` | lê `tabela + 0x1a08 + slot` |
| Preenchedor | `0x00009170` | percorre **12 slots** e grava o custo de cada um |
| Custo por slot | `0x000042A4` | busca o descritor do módulo e lê um **u16** |
| Tabela | `0x00003E88` | lookup `[slot][campo]` → descritor |

Nenhuma leitura de contador de ciclo (DWT/ITMS/SysTick) aparece nessa cadeia. O "38%" é a
**soma de custos declarados** dos módulos habilitados dividida por um orçamento — um modelo
da Valeton, não uma medida. Serve como indicador relativo; não serve como número de ciclos.

### 6.4 Interface e arte

- **132 imagens** de UI no formato **RGB565 + alpha (3 B/pixel)**. No GP-180 os pixels vêm
  **antes** do descritor de 12 bytes, e os descritores **não estão alinhados a 4 bytes** —
  por isso ferramentas escritas para a GP-150 erram o offset.
  Extrator: `work/gp180/gfx_gp180.py`; saída em `work/gp180/gfx/`.
- **15 telas LVGL v8**. Setters identificados por frequência de chamada:
  `set_size` @ `0x800318CC` (300 chamadas, inclui 320×240) e `set_pos` @ `0x80031806`.
  `lv_layout.py show` lista cada widget com o **endereço de cada constante**.
- **Lacuna**: nenhum rótulo de texto foi resolvido (0 labels nas 15 telas) — o esquema de
  fonte/string do GP-180 não é o que o tool espera.

### 6.5 NAM → NAMB

`nam2namb.py` converte via `convertNamToNambAtPath` do `5868USB.dll`. Testado com
`1966 B15NF RE20 1073.nam`: 7.980 bytes, 3 canais, 1.871 pesos, 48 kHz, −26,24 LUFS.

## 7. Patches demonstrados (todos aceitos pela Suite)

| Patch | Arquivo gerado | `checkCrc` |
|---|---|---|
| 4 bytes arbitrários na seção f | `work/gp180/v111_patched.bin` | **0** |
| Arte: imagem 152×92 → cartão "CFW TEST" | `work/gp180/v111_art.bin` | **0** |
| Layout: widget 6 da tela 13, x 259 → 200 | `work/gp180/v111_layout.bin` | **0** |
| Versão "V100"→"V101" na v1.0.0 | `work/gp180/v100_patched.bin` | **0** |

Ciclo completo: `art_patch.py` (substitui pixels) → `htfw_repack.py` (recomprime com o
minilzo da Suite e refaz os dois CRCs) → `checkCrc` da DLL.

## 8. Ferramentas

| Arquivo | Função |
|---|---|
| `work/gp180/lzo1x.py` | decodificador LZO1X (validado contra o DLL do fabricante) |
| `work/gp180/decode_v111.py` | decodifica o payload e valida as 7 seções |
| `work/gp180/htfw_repack.py` | unpack/repack/patch nos dois dialetos (cru e LZO); `roundtrip` byte-idêntico |
| `work/gp180/htfw_gp180.py` | validação e patch do dialeto cru (v1.0.0) |
| `work/gp180/gfx_gp180.py` | lista e extrai as 132 imagens |
| `work/gp180/art_patch.py` | troca uma imagem e reempacota |
| `work/gp180/lv_gp180.py` | ponte para o `lv_screen` do repo |
| `work/gp180/cycles_nam.py`, `kernel_l5.py` | contagem de instruções/MACs do kernel NAM |
| `work/ghidra/scripts/CreateFuncsAtList.java` | cria e decompila funções ausentes |
| `tools/gp180_annotate_qwen4.cjs` | anotação com o Qwen4 local (checkpoint por arquivo) |

## 9. Limites, riscos e lacunas

**Riscos**

- **Nada foi gravado no pedal.** Toda validação foi contra o binário e contra o `checkCrc` da
  Suite. A aceitação pelo bootloader do aparelho é o único passo não testado.
- O projeto OpenGP5 documenta uma **falha de fábrica no updater do DSP da GP-5** (pedal preso
  em modo de atualização, recuperação só abrindo o chassi). Não há dado sobre a GP-180, e o
  bootloader dela não está mapeado. Patch de arte/layout é reversível; patch de código no DSP
  não é, sem plano de recuperação.

**Lacunas**

1. Rótulos de texto das telas (fontes/strings) não resolvidos.
2. ~2.900 alvos de chamada continuam sem função criada (filtramos só os com ≥2 chamadas; 1.238
   viraram funções).
3. Semântica dos campos `0x20` (release/flags) e do u32 `0x06`.
4. Compressão de `g`/`h` não é LZO (dados de alta entropia / firmware de outro chip).
5. Não há medição real de ciclos do DSP: o mostrador é estimativa (§6.3).
6. O mapa de structs das funções de UI permanece por nomear campo a campo.

## 10. Próximos passos sugeridos

1. **Validação no hardware** — primeiro com um patch de arte (reversível), tendo o firmware
   oficial à mão.
2. Resolver rótulos de UI (fontes LVGL) para fechar o mapa das 15 telas.
3. Anotar os alvos de chamada restantes (filtro ≥1 chamada) e revisar as funções `desconhecido`
   com o índice já existente.
4. Calibrar o custo declarado: comparar a tabela de custo da Valeton com os MACs medidos para
   descobrir o fator usado por eles (o que explicaria 38% vs 1.800 MACs).
