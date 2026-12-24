# Container HTFW da Valeton GP-180 — formato decifrado

Análise executada em 2026-12-07 sobre `GP-180 Firmware V1.1.1.bin` (5.036.421 bytes,
SHA-256 no `fw/HASHES.md`). **Primeira descompressão/caracterização pública das regiões HTFW** —
até então marcada como lacuna no `GP180.md` (§ "Nenhuma região do HTFW foi descomprimida").

> **ERRATA (08/12/2026).** Duas conclusões das seções 1–3 estavam erradas e foram corrigidas:
> (a) o payload **não** começa em 0xB8 e **não** é código cru — na v1.1.1 ele é um único stream
> **LZO1X** a partir de **0xAC** (ver §8, que é a descrição autoritativa);
> (b) o "codec de transporte por escape" da §3 não existe: a diferença de tamanho era
> compressão LZO. As seções 1–3 ficam como registro histórico do diagnóstico.

## 1. Estrutura do arquivo

```
0x0000  48 54 46 57              "HTFW" (mágico)
0x0004  b7 36 01 00              u32 0x000136B7 = 79.287        [semântica não confirmada]
0x0008  85 d9 4c 00              u32 0x004CD985 = 5.036.421     = tamanho do arquivo .bin
0x000C  "GP-180\0" ...           nome do produto (pad 12 B)
0x0018  56 01 01 01              "V111" — versão (byte 'V' + major + minor + patch)
0x0020  03 01 07 00              release_type=3 ("V"), flags=1, n_regiões=7, 0
0x0024  78 12 7c 00              u32 0x007C1278 = 8.131.192 = soma das regiões (payload de flash)
0x0028  00 × 16                  reservado
0x0038  7 × 16 bytes             TABELA DE REGIÕES (IDs 'b'..'h')
0x00A8  78 12 7c 00              total repetido
0x00AC  00 05                    u16 (flags?)
0x00AE  ff × 8                   marcador de flash apagada
0x00B6  "V111" 00×4              versão repetida no início do payload da região 'b'
0x00BE  28 80 03 00              u32 0x00038028  (ver §3)
0x00C2  ...                      código Thumb do app MainMCU
```

## 2. Tabela de regiões (16 bytes por registro)

Registro = `[u24 x][u8 id][u32 addr][u32 offs][u32 size]`:

| id | x (u24) | addr (NOR) | offs | size (transporte) | tamanho no arquivo | conteúdo |
|----|---------|-----------|------|-------------------|--------------------|----------|
| `b` | 0x001113 | **0x38000** | 0x000000 | 0x514F4C | 3.658.685 | **app MainMCU** (Cortex-M7, Thumb-2, XIP `0x60038000`) |
| `c` | 0x003751 | 0x740000 | 0x514F4C | 0x53000 | 240.715 | recursos (presets/UI) |
| `d` | 0x0063AE | 0x800000 | 0x567F4C | 0x12E3F0 | 846.642 | **app MainDSP** (ARM Thumb, `0x60800000`) |
| `e` | 0x0067A3 | 0x9C0000 | 0x69633C | 0x49000 | 199.313 | recursos 2 |
| `f` | 0x002F95 | 0xA80000 | 0x6DF33C | 0x40000 | \} 76.157 | região f+g **comprimidas** no arquivo |
| `g` | 0x008C2E | 0 | 0x71F33C | 0x9DF7C | / | |
| `h` | 0x00936F | 0 | 0x7BD2B8 | 0x3FC0 | 14.725 | módulo BT (RISC-V, ~12 KB) |

A cadeia de offsets fecha com precisão de bytes: `offs(n+1) = offs(n) + size(n)`, e
`Σ size = 0x7C1278` = total declarado no header.

## 3. Codec de transporte — decifrado por verificação estatística

O `.bin` de distribuição é MENOR que o payload declarado (5,04 MB vs 8,13 MB). Modelo
provado com 4 correspondências exatas de fronteiras:

- O **arquivo é o conteúdo cru** (código Thumb, strings, tabelas — não comprimido).
- O **transporte USB aplica escape de 7 bits**: cada byte `≥ 0x80` do arquivo vira
  **2 bytes** no stream (byte `≥0x80 → lo+2hi ⇒ stream = file + count(≥0x80)`).
- Cada região é paginada em blocos de 4.096 B; cada página perde 19 B de metadados na
  decodificação USB (`1.986 páginas × 4.096 = 8.134.656`; `− 19×1.986 = 8.096.922` =
  **exatamente** o total decodificado pelo repo RE).
- Regiões `c, d, e, f` tiveram seus offsets de início previstos com precisão **exata**
  pela contagem de escapes (`f3('c')=0x514F4C → file 0x37D475 ✓`, `f3('d') → 0x3B80C0 ✓`,
  `f3('e') → 0x486BF2 ✓`, `f3('f') → 0x4B7683 ✓`) — probabilidade de coincidência desprezível.
- Região `h`: `f4('h') − arquivo = 4.331` bytes escapados = 36,1% — coerente com código.
- Regiões `f+g`: 76.157 B no arquivo ↔ 909.180 B no transporte (≈12×) → conteúdo
  esparso/comprimido (a destravar; provável área de trabalho NAM/DSP majoritariamente vazia).

## 4. Arquitetura do dispositivo (confirmada por conteúdo)

- **MainMCU = NXP i.MX RT1046 (Cortex-M7)** — FCC `MIMXRT1046CORE` — roda XIP da NOR
  16 MB (`literal pools` com 3.224 endereços `0x600xxxxx`, dispersos até `0x60F`).
- **MainDSP = segundo núcleo ARM** (Thumb-2 fingerprint igual ao `MainMCU.bin` do Ampero
  Mini, cujo `MainDSP.bin` também é ARM) — mesmo padrão da Ampero Mini (Hotone abriu o
  fonte: `hotonelabs/AmperoMini`, licença Source Available Non-Commercial v1.0).
- **Módulo BT com firmware RISC-V** (região `h`, 12 KB — taxa de opcodes RV32 34,7% vs
  10–19% das regiões ARM; compatível com SoC BLE áudio RISC-V). Strings `"GP-180 Audio"`/`"BLE"`.
- **APP header** (padrão do Ampero Mini `pack_usb.py`): `rom_start, rom_len, sdram_start,
  sdram_len, 0x55555555, 0xAAAAAAAA, 0xA5A5A5A5` — no GP-180 o `rom_start` esperado
  `0x00038028` aparece no início da região `b` (a variante de 7 u32 ainda não está
  mapeada byte a byte; o código Thumb começa em `file 0xC2`).
- Strings newlib (`SIGABRT: Abnormal termination`, `RTMEM: Out of heap`), abort() em
  Thumb puro em `file 0x1DA0`, tabela de UI com UTF-8 chinês em `file 0x1232xx`,
  catálogo de modelos (`Yellow OD`, `BBD Delay S`, `EV53 CH1`, `Marshell50Plus`...) em
  `file 0x33xxxx–0x3Exxxx`.

## 5. Implicação para custom firmware

- **Não há assinatura.** A integridade são dois CRCs, ambos confirmados contra o código da
  Valeton Suite (`5868USB.dll`) e verificados nos dois firmwares oficiais (§7).
- A região `b` (MainMCU) está **crua** no `.bin` — patches de UI/protocolo são possíveis
  recalculando os CRCs com `work/gp180/htfw_gp180.py` (§7).
- Falta decifrar: compressão da seção `f` no v1.1.1 (§8), semântica do u24 e do `0x136B7`,
  ACK/reboot final, e o formato do APP_HEADER de 0x28 bytes da região `b`.

## 6. Pipeline executado nesta sessão

| Etapa | Ferramenta | Saída |
|---|---|---|
| Extração das regiões | `work/gp180/extract_regions.py` | `work/gp180/regions/*.bin` |
| Ghidra headless (ARM:LE:32:v7, BinaryLoader, base 0x60038000/0x60800000) | `work/gp180/run_headless.ps1` + `work/ghidra/scripts/ExportGP180.java` | `work/gp180/ghidra_out/{b,d}/decomp_index.txt + decomp_all/*.c` |
| Anotação Ollama (qwen3:8b, todas as funções) | `tools/gp180_annotate.cjs b\|d` | `work/gp180/ghidra_out/{b,d}/annotated/*.md + INDEX.md` |

## 7. Integridade — decifrada e validada (08/12/2026)

Verificado em duas frentes: (a) leitura do código da Valeton Suite
(`C:\Program Files\Valeton Suite\Valeton Suite\assets\5868USB.dll`, export `checkCrc`,
decompilado com Ghidra em `work/gp180/suite_dump/5868USB_funcs.c`); (b) cálculo sobre os dois
firmwares oficiais.

**São dois CRCs, e nenhum é assinatura.**

| Nível | Algoritmo | Cobertura | Onde fica |
|---|---|---|---|
| Arquivo | CRC-16/MODBUS (poly 0xA001, init 0xFFFF) | tudo a partir do offset **0x06** até o fim | `0x04..0x05`, **big-endian** |
| Seção | CRC-16/MODBUS | dados da seção | 2 primeiros bytes do registro, **byte-swapped** |

Consequências verificadas:

- `crc16(file[6:])` bate com o u16 em 0x04 nas duas versões (v1.0.0 = `0x0B8D`,
  v1.1.1 = `0x36B7`).
- Os **7 CRCs de seção da v1.0.0 batem** com os dados armazenados.
- Chamando `checkCrc` da DLL pelo `ctypes`:
  - v1.0.0 original → **0** (válido);
  - v1.0.0 com um byte trocado e sem refazer CRC → **0xFFFFFFFF** (recusado);
  - v1.0.0 com "V100"→"V101" e **CRCs recalculados** → **0 (aceito)**;
  - v1.1.1 original → **0**.
- O container **não tem assinatura digital**: a aceitação é só CRC. Se o bootloader do pedal
  faz o mesmo (a testar no hardware), patch de firmware é viável.

Ferramenta: `work/gp180/htfw_gp180.py` (`info` / `check` / `patch`) recalcula tabela,
`size_field` e CRC global ao regravar uma seção.

## 8. A compressão da v1.1.1 — LZO1X sobre o payload inteiro (RESOLVIDO 08/12/2026)

O `comp_flag` (byte 0x21) muda tudo: **na v1.1.1 o payload inteiro é um único stream LZO1X**,
não seções comprimidas separadas.

```
0x00..0x38   header (0x04 = CRC global BE, 0x08 = tamanho do arquivo, 0x21 = comp_flag)
0x38..0xA8   tabela de 7 seções (16 B cada)
0xA8         u32 = tamanho do payload descomprimido (0x7C1278 = 8.131.192), repetido
0xAC..EOF    stream LZO1X  ->  8.131.192 B de payload cru
```

O stream termina em `11 00 00` (marcador de fim do LZO1X). Chave: **decodificar em 0xAC**, não
em 0xA8/0xB8 — começar um byte antes ou depois falha imediatamente.

Verificação: as 7 seções do payload descomprimido conferem **todas** com o CRC-16/MODBUS da
tabela. Ferramentas: `work/gp180/lzo1x.py` (decodificador, validado 6/6 contra a DLL da
Valeton Suite) e `work/gp180/decode_v111.py` (extrai as 7 regiões para
`work/gp180/regions_v111/`).

| seção | tipo | flash | offset no payload | tamanho | CRC |
|---|---|---|---|---|---|
| b MainMCU | 0x62 | 0x0038000 | 0x000000 | 5.328.716 | 0x1113 ✓ |
| c | 0x63 | 0x0740000 | 0x514F4C | 339.968 | 0x3751 ✓ |
| d MainDSP | 0x64 | 0x0800000 | 0x567F4C | 1.238.000 | 0x63AE ✓ |
| e | 0x65 | 0x09C0000 | 0x69633C | 299.008 | 0x67A3 ✓ |
| f | 0x66 | 0x0A80000 | 0x6DF33C | 262.144 | 0x2F95 ✓ |
| g | 0x67 | — | 0x71F33C | 647.036 | 0x8C2E ✓ |
| h (BT RISC-V) | 0x68 | — | 0x7BD2B8 | 16.320 | 0x936F ✓ |

**Correção importante sobre a análise anterior.** As regiões que foram para o Ghidra em
07/12 (`regions/b_mcu_arm.bin`, `d_dsp_arm.bin`, …) foram recortadas do *stream comprimido*,
não do payload: b tinha 3.658.685 B em vez de 5.328.716 B e os bytes eram, em boa parte,
tokens LZO. Isso explica a taxa altíssima de decompilação inválida na região b — não era só o
scan de prólogo. As anotações de b e d precisam ser refeitas sobre `regions_v111/`.

A v1.0.0 (`comp_flag = 0`) continua sendo o dialeto cru, útil para montar imagens de teste:
Σ tamanhos = tamanho do arquivo e as 7 seções conferem.

## 9. Reempacotamento completo — inclusive comprimido (08/12/2026)

O compressor do fabricante está instalado junto com a Suite:
`C:\Program Files\Valeton Suite\Valeton Suite\minilzo_plugin.dll` (exports `startCompress` /
`startDeCompress`). Chamado por `ctypes` sobre o payload cru, ele produz **exatamente** o
stream que veio no `.bin` — 5.036.249 bytes idênticos, byte a byte.

Com isso o ciclo fecha:

| Etapa | Resultado |
|---|---|
| unpack da v1.1.1 (LZO) | 8.131.192 B, 7 CRCs de seção OK |
| repack sem alteração | **byte-idêntico ao arquivo oficial** (5.036.421 B) |
| patch de 4 bytes na seção f + recompressão | 5.036.450 B, CRCs recalculados |
| `checkCrc` da Valeton Suite na imagem alterada | **0 (aceita)** |
| verificação do patch após descomprimir | `41 42 43 44` no offset esperado |

Ferramenta: `work/gp180/htfw_repack.py` (`info`, `roundtrip`, `unpack`, `repack`, `patch`).
`work/gp180/htfw_gp180.py` faz o mesmo para o dialeto cru.
Artefatos: `v111_patched.bin` (v1.1.1 alterada e aceita), `v100_patched.bin` (idem v1.0.0).

### Corroboração externa

O repositório público [`egorcipa8-debug/gp150-htfw`](https://github.com/egorcipa8-debug/gp150-htfw)
(engenharia reversa do container a partir de imagens da GP-150) descreve o mesmo formato:
CRC-16/MODBUS do arquivo a partir do offset 6 em big-endian, CRC-16/MODBUS por seção, e
payload LZO1X com prefixo u32 do tamanho descomprimido — chegando ao mesmo `minilzo_plugin.dll`.
A conclusão é independente das duas frentes (lá GP-150 V1.0.5/V1.1.1, aqui GP-180 V1.0.0/V1.1.1),
o que dá bastante confiança de que o dialeto é da família, não específico de um modelo.
