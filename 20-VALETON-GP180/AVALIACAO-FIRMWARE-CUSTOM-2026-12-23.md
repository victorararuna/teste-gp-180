# GP-180 — avaliação de caminho para firmware customizado

**Data:** 23/12/2026  
**Escopo:** leitura dos cinco documentos desta pasta, inspeção do repositório
`GalangKangin/OpenGP150` (branch `main`, também a `dev`), leitura integral da imagem
enviada e confronto com os 200 arquivos `.prst` do GP-180 e com o catálogo de efeitos
do Valeton Suite 2.1.0. **Nada foi gravado no pedal.**

## Veredito

**Dá para trabalhar em firmware customizado para o GP-180, mas ainda não existe um
firmware customizado pronto para ele.** O OpenGP150 é um projeto sério e muito
relevante, porém é para a **GP-150**. Ele não é um firmware para GP-180 e o próprio
verificador dele bloqueia os pacotes do GP-180.

O caminho de menor risco e maior chance de resultado é **evoluir o firmware oficial
1.1.1 do GP-180** — primeiro com patches de dados/arte, depois com código enxertado
em espaço livre — em vez de tentar portar o OpenGP150 inteiro de uma vez. A imagem é
útil como pista sobre o formato `.prst`, mas **não é um mapa de memória do firmware**
e contém erros materiais; ela não deve ser usada como especificação autoritativa.

## 1. O que o projeto do GP-180 já tem

| Item | Estado | Base |
|---|---|---|
| Container v1.1.1 | Decodificado: LZO1X em `0xAC`, 7 regiões, 8.131.192 B descomprimidos | [`HTFW-FORMATO.md`](HTFW-FORMATO.md#L133-L171) |
| Reempacotamento | Stream recompresso byte-a-byte com o compressor do fabricante; CRCs recalculados | [`ANALISE-GP180-ANOTADA.md`](ANALISE-GP180-ANOTADA.md#L172-L191) |
| Integridade | CRC-16/MODBUS global + por região; **não há assinatura digital** no envelope | [`HTFW-FORMATO.md`](HTFW-FORMATO.md#L103-L132) |
| Modificações já geradas | Arte, posição de widget, 4 bytes em `f` e versão; `checkCrc` do Suite respondeu **0** | [`ANALISE-GP180-ANOTADA.md`](ANALISE-GP180-ANOTADA.md#L153-L164) |
| RE do código | 5.442 funções decompiladas; 3.659 anotadas; 132 imagens de UI; 15 telas LVGL (geometria, sem rótulos) | [`ANALISE-GP180-ANOTADA.md`](ANALISE-GP180-ANOTADA.md#L15-L21) |
| Emulador | Unicorn executa código do firmware; FPU/FP64 contornados por shim; custo do caminho NAM medido | [`EMULADOR-E-NAM.md`](EMULADOR-E-NAM.md#L5-L43) |
| NAM A2 no emulador | Pesos zerados percorrem 12 camadas; **com `.namb` real não se achou o loader** que preenche a tabela de ponteiros | [`EMULADOR-E-NAM.md`](EMULADOR-E-NAM.md#L203-L234) |
| Otimização do kernel NAM | Laço interno reescrito mediu 1,95 instr/MAC (1,51× melhor); é só o laço, ainda não é o caminho NAM integrado | [`BENCHMARK-NAM.md`](BENCHMARK-NAM.md#L43-L111) |
| Gravação em hardware | **Nunca testada**. Bootloader, combinação de recuperação e DFU do GP-180 continuam desconhecidos | [`ANALISE-GP180-ANOTADA.md`](ANALISE-GP180-ANOTADA.md#L182-L189) |

### Leitura crítica dos próprios documentos

Os arquivos são cronológicos e guardam conclusões superadas:

- As §§1–3 de [`HTFW-FORMATO.md`](HTFW-FORMATO.md#L7-L11) descrevem um codec de
  escape que **não existe**; a versão válida é a §8: LZO1X sobre o payload inteiro,
  a partir de `0xAC`.
- Em [`EMULADOR-E-NAM.md`](EMULADOR-E-NAM.md#L118-L157), o bloqueio inicial em
  `0x60856EDE` era FP64 não modelado pelo Unicorn, não um salto inválido do firmware.
  O bloqueio final é outro: o **loader dos pesos**.
- O resultado de 3.516 instruções/frame em [`BENCHMARK-NAM.md`](BENCHMARK-NAM.md#L63-L73)
  é uma **projeção** a partir do laço interno de 1.152 MACs. A linha de base real do
  caminho completo é 5.306 instruções/frame.
- O tamanho da NOR ainda não está fechado: `GP180.md` cogita 8 MB a partir do
  payload, mas o mapa de carga e o XIP vão até `0x60A80000`/16 MB. O próprio material
  usa 16 MB como hipótese. Trate como **[D] até confirmar na placa**.

## 2. OpenGP150 — o que é e por que não é um drop-in

### O que o repositório entrega

- Firmware bare-metal Rust `#![no_std]` para **Valeton GP-150**, alvo Cortex-M7F.
  O README diz i.MX RT1062 (`528–792 MHz`, com `864 MHz` em modo EXTREME); o
  `gp150-htfw`, que mostra a marcação do módulo, identifica **RT1064**. Para o
  nosso ponto (família RT10xx / Cortex-M7F), a divergência de part number entre
  esses dois relatos não muda o essencial — mas também mostra que “mesmo chip”
  precisa de confirmação física.
- Controlador desktop/CLI, app Android, engine DSP estéreo de 12 blocos/48 kHz,
  NAM A2-Lite, IR, whitebox, looper, scenes, bridge MIDI, empacotador `HTFW` e
  ferramentas de recuperação/loader OCRAM.
- Release observada: `v0.5.2-hotfix.2` (21/12/2026), commit `322ce0f`.
- Licença **GPL-3.0-only**. Usar código na distribuição implica obrigações de GPL;
  não é um bloco para incorporar silenciosamente a um binário proprietário.

Li o inventário completo (142 arquivos versionados), os README/docs, o validador e o
empacotador de firmware, o empacotamento da região `0x62`, o mapa de linker, a
inicialização de clock/periféricos, o protocolo de flash e as rotinas centrais de
controle/DSP. Não revisei linha a linha a UI, o Android e os 14 mil linhas de testes.

### Evidência de que não é suporte ao GP-180

1. A **única** ocorrência de “GP-180” no repositório é um rótulo de exibição em
   [`src/model.rs`](https://github.com/GalangKangin/OpenGP150/blob/main/src/model.rs#L476-L481):
   `0x1800 => "GP-180"`. Não há pinmap, partição, calibração de clock, driver ou
   target de build para GP-180.
2. O `--verify-fw` do binário oficial `v0.5.2-hotfix.2` foi executado contra o
   GP-180 v1.0.0 e contra a variante v1.1.1 do projeto. Resultado:
   `BLOCKED ON PHYSICAL HARDWARE` / `device_name 'GP-180' does not match 'GP-150'`.
3. O próprio código do validador bloqueia qualquer imagem cujo nome de dispositivo
   não seja `GP-150` e exige a geometria de app da GP-150
   ([`src/firmware.rs`](https://github.com/GalangKangin/OpenGP150/blob/main/src/firmware.rs#L430-L487)).
4. **Teste de sanidade local, sem gravar nada:** troquei apenas o nome do dispositivo
   no header de uma imagem GP-180 v1.1.1 e recompus o CRC global. O mesmo validador
   passou a dizer `SAFE FOR PHYSICAL GP-150 HARDWARE` (exit 0). Conclusão: esse
   veredito verifica formato e nome; **não é um teste de compatibilidade elétrica ou
   de placa**. Renomear o arquivo não o torna compatível.

### O que um port real exigiria

O OpenGP150 entregue é um único app Cortex-M7F que concentra UI, USB, DSP e
controle. O payload do GP-180 tem duas imagens ARM grandes — o app `MainMCU` e o
`MainDSP` (`0x60800000`, onde está o kernel NAM) — além do blob RISC-V de
Bluetooth. O stock da GP-150 também separa uma seção `d` de DSP em XIP
(`0x60800000`) e o OpenGP150 contorna isso colocando o processamento no app
principal; logo, a existência de duas imagens não é, por si só, uma diferença
exclusiva do GP-180. Ainda assim, não basta trocar nome, linkar com outro linker
script e regravar:

- **Memória e boot:** partir do mapa de carga do GP-180, não do `link.x` da GP-150
  (que aloca ITCM 224 KiB, DTCM 32 KiB, OCRAM 512 KiB e até 28 MiB de BSS em
  `0x80400000`), e validar o loader/FCB do GP-180. O RT1046 tem 1 MB on-chip
  (512 KiB FlexRAM + 512 KiB OCRAM), mas a frequência exata e o SDRAM do GP-180 não
  estão medidos.
- **Placa:** o OpenGP150 fixa 67 configurações de pad, 27 seleções de daisy-chain e
  36 GPIOs em [`iomuxc.rs`](https://github.com/GalangKangin/OpenGP150/blob/main/crates/opengp150-fw/src/iomuxc.rs#L17-L121).
  Áudio: SAI1 + eDMA com ES7243E/ES8156. LCD: LPSPI4, 320×240. Controle:
  dois footswitches, encoders e shift registers. Nada disso está confirmado para o
  GP-180, que tem **três** footswitches, dez botões de módulo e outro painel.
- **DSP:** no GP-180 os algoritmos de áudio estão em um app separado e o catálogo
  oficial tem centenas de efeitos/modelos. Substituir pela biblioteca do OpenGP150
  significaria perder ou reimplementar boa parte do catálogo stock (NAM incluído).
- **Gravação/recuperação:** o fluxo do OpenGP150 pressupõe o bootloader
  `0x84EF:0x0187` e o desenho de pacote da GP-150; o que há mapeado do GP-180 é
  outro ciclo, `11 60/61/6e/6f`, sem teste físico.
- **Clocks/DVFS/PMU:** o firmware mexe em PLLs, DCDC e overclock específicos da
  GP-150. Aplicar isso no GP-180 é risco de travamento/energização errada.

### O que é realmente aproveitável

- **Como referência de engenharia:** o padrão de validação por CRC/modelo, o layout
  de app em dois segmentos (ITCM em `0x0` + SDRAM em `0x80000000`), o tratamento de
  proveniência e os testes. O parser de HTFW já reconhece o mesmo header de app do
  GP-180.
- **Como biblioteca conceitual:** o engine DSP `no_std`, o algoritmo de A2-Lite e a
  ideia de manter hot code em ITCM podem servir depois de um port licenciado sob GPL.
- **Não aproveitáveis como binário:** o `OpenGP150-FW-*.bin` e o `--flash-fw`.

### Adendo 23/12 — a semelhança de endereços ajuda, e bastante

Ela **rebaixa muito o custo de um port**, embora não transforme o binário em
drop-in. O que confere entre as duas plataformas:

- **Mapa de memória on-chip:** ITCM em `0x0`, DTCM em `0x20000000`, OCRAM em
  `0x20200000`, AIPS em `0x40000000`, FlexSPI em `0x60000000` e SDRAM em
  `0x80000000`. As pilhas iniciais vistas nos headers também são `0x20008000`.
- **Layout de atualização:** o app `b` continua no flash em `0x38000` e é copiado
  em dois trechos para ITCM `0x0` e SDRAM `0x80000000`; as partições `c..f` usam
  os mesmos endereços-base `0x740000`, `0x800000`, `0x9C0000`, `0xA80000` nos dois
  modelos. Isso é confirmado para a GP-150 pelo `gp150-htfw` (marcação RT1064) e
  para o GP-180 pelo header v1.1.1 do projeto.
- **Familia de periféricos:** os endereços-base de SAI1 (`0x40384000`), eDMA
  (`0x400E8000`), LPSPI4 (`0x403A0000`), LPSPI1 (`0x40394000`), USB1
  (`0x402E0000`), FlexSPI1 (`0x402A8000`) e SEMC (`0x402F0000`) aparecem no
  próprio payload do GP-180 e são os mesmos que o OpenGP150 já usa. O núcleo é o
  mesmo ARMv7-M/Thumb-2 com FPU; compilador, desmontador e Unicorn são os mesmos.

Isso abre duas portas úteis: **(1)** no caminho A, podemos importar do OpenGP150
mapas de periféricos, convenções de carga e trechos de baixo nível como referência
para achar hooks/code caves; **(2)** no caminho B, o “driver de placa” pode começar
pelos blocos cujo endereço-base já coincide, em vez de reescrever tudo. O que
continua sendo trabalho específico do GP-180: pinmux, PLL/DVFS, codecs, PMU,
teclado/encoders, Bluetooth e a rota de energia — e, principalmente, provar que
o bootloader aceita a imagem e saber como voltar atrás.

## 3. A imagem: o que confirmar e o que descartar

A imagem é um print do Facebook, post de 17/out, intitulado **“Valeton GP-150 /
GP-180 Master Code Dictionary (Firmware V1.0.5)”**. O rodapé vem antes das seções
sociais; não há nada técnico escondido nas partes de “posts relacionados”. O primeiro
ponto: “Firmware V1.0.5” é a versão atribuída à GP-150 nos materiais já usados no
projeto; o GP-180 aparece aqui como V1.0.0 e V1.1.1. Ela fala de **offsets de um
arquivo `.prst`**, não de endereços de execução do firmware.

### Parte que se confirma nos 200 `.prst`

- 200/200 arquivos têm **1.128 bytes**.
- Os blocos ficam a partir de **`0x84`**, com passo **68 (`0x44`)**, 12 blocos:
  `0x84..0x3B3`. Em `+0x00` há um estado de 4 bytes; em `+0x04`, um `fxid` u32 LE; em
  `+0x08..+0x43`, **15 float32 LE**.
- O array de ordem está em **`0x78..0x83`**.
- `0x444` é, de fato, uma máscara: nos 200 arquivos ela é exatamente a máscara dos
  bits dos blocos com status 1.
- Os 36.000 valores de parâmetros conferidos são finitos.

### Onde a imagem não serve

| Afirmação da imagem | Evidência real |
|---|---|
| Nome em `0x22–0x41`, 32 B | Os 200 arquivos têm o nome em **`0x2C`**, até NUL; `0x22` ainda é header. O campo real vai até `0x73` (72 B). |
| `01 00 00 00 = ON`; `03 00 00 06 = OFF` | O status é o u32 em `+0`: só existem `0` (1.658 blocos) e `1` (742). `03 00 00 06` em LE é o **fxid `0x06000003` (“None”)**, presente em 1.803 blocos — e em **199 deles com status ON**. É tipo de efeito, não estado. |
| Alguns “Model IDs” | `Scream OD` (`0x03000008`) e `Tweedy` (`0x07000001`) conferem. Mas `Opto Compressor = 01000004` seria `G-Chorus`; `Boutique Clean = 14000007` seria `J-120 CL`; `2x12 Clean = 0001001A` seria `Twin 2x12`; `Analog/Digi Delay = 1F00000B` seria `Digital Delay S`; `Ethereal RVB = 0800000C` seria `Sweet Space` no catálogo do Suite 2.1.0. Vários nomes não são confiáveis para o GP-180. |
| `SnapTone (NAM): [índice] 00 00 0F` | `0x0F` é a família de **SnapTones de fábrica** (100 variantes no catálogo). Os 20 NAM slots de usuário são `0x10……` (`0x10000000`..`0x10000013`). Os dumps têm `0x0F000028`/`0x0F000029`, não slots NAM. |

**Conclusão sobre a imagem:** bons palpites (bloco de 68 B, 15 floats, array de ordem,
máscara `0x444`), mas com deslocamentos e identificadores errados. Para trabalhar,
use os 200 `.prst` e o `effect-wire-schema.json` do repositório
`majabojarska/Valeton-GP180-Rev-Eng` como fonte, não o print. O script
[`validate_image_claims.py`](../work/gp180/image-review/validate_image_claims.py)
e o resultado [`image-validation.json`](../work/gp180/image-review/image-validation.json)
reproduzem esta checagem.

## 4. Caminhos possíveis

| Caminho | Esforço | Risco | O que entrega | Veredito |
|---|---|---|---|---|
| **A. Patch incremental no stock 1.1.1** | Médio | Médio (offline baixo; gravar é o risco) | Mantém drivers, UI, catálogo, NAM e bootloader de fábrica; permite arte, UI e, depois, lógica enxertada | **Recomendado** |
| **B. Port do OpenGP150 para GP-180** | Alto — projeto próprio | Muito alto | Firmware aberto, DSP/UI/controles reimplementados, catálogo próprio (~8 amps whitebox, efeitos open-source) | Viável como pesquisa; não começar por aqui |
| **C. Só host/editor/gestão de presets** | Baixo | Nulo | Mais valor imediato sem gravar firmware; pode virar ponte para A | Complemento, não substitui firmware |

### Caminho A em concreto

O que já está pronto: desempacotar → editar → recomprimir → corrigir CRCs →
`checkCrc` do Suite aceitar. É a fundação de um **mod de firmware**. O que ainda
falta para ser realmente “custom firmware”:

1. achar **espaço executável livre / code caves** no app v1.1.1 e um ponto de hook
   (isso ainda não foi mapeado no GP-180);
2. validar no pedestal o primeiro patch reversível (o `v111_art.bin` já gerado é o
   candidato natural);
3. só então trocar/estender uma função — por exemplo, o kernel NAM, usando o
   microbenchmark já medido como especificação de desempenho;
4. manter sempre uma imagem de retorno oficial v1.1.1 e só considerar GO quando o
   caminho de recuperação estiver demonstrado.

**Aceleração do NAM** é o primeiro alvo de lógica mais atraente: existe um kernel
real identificado em `0x6085E5C0`, o custo stock está medido (5.306 instr/frame) e
há um laço candidato medido em 1,95 instr/MAC. Ainda não é o kernel de produção:
faltam loop variável, ring buffer e integração nos 12 sítios de chamada. Também
falta o loader de pesos reais no emulador, então a validação A/B precisa de uma
referência confiável ou do próprio pedal.

### Caminho B em concreto

Se o objetivo for um firmware realmente independente, o OpenGP150 é a melhor base
conceitual, mas o trabalho seria criar uma **camada de placa GP-180**: clock,
pinmux, energia/PMU, codecs, controlador de tela, USB, botões/encoders, SDRAM, bootloader
e o protocolo entre `MainMCU`/`MainDSP`. Depois, decidir se o motor roda no
MainMCU (como no OpenGP150) ou se substitui o MainDSP do GP-180. É uma empreitada de
meses, não uma flag de compilação, e perde o catálogo stock a menos que tudo seja
portado. Também há de considerar GPL-3.0-only e a origem proprietária do código
stock.

## 5. Sequência recomendada

**P0 — agora, sem tocar no pedal**

- congelar o oficial v1.1.1 e o oficial v1.0.0 com hash; considerar o 1.1.1 a
  imagem de retorno candidata, caso o meio de gravação de recuperação seja descoberto;
- levantar code caves/hook points do GP-180 v1.1.1 (o que não existe ainda no
  acervo) e escolher uma primeira função pequena, mensurável, para alterar;
- transformar o pipeline de repack/CRC num teste reproduzível que recuse qualquer
  regressão;
- expandir o emulador para validar o candidato de kernel com múltiplos modelos,
  não só pesos zerados.

**P1 — dossier de hardware, antes de qualquer flash**

- obter as fotos internas do FCC (existem como exhibit público, mas o site bloqueia
  a coleta automática; baixar manualmente) e confirmar o chip RT1046, flash, SDRAM,
  codecs, segundo processador, test points UART/SWD e como se entra no modo de
  boot/recuperação;
- medir o que o firmware stock expõe por MIDI/USB e guardar dump completo antes de
  escrever qualquer coisa;
- só com o caminho de retorno provado: testar a imagem de arte, depois um patch
  mínimo de código.

**P2 — primeira modificação de lógica**

- escolher entre funcionalidade nova e otimização NAM; a NAM é a mais medida.
  Critério de GO: patch offline aceito pelo CRC do fabricante + teste no emulador +
  retorno pelo bootloader. Critério de NO-GO: alteração fora do código já
  compreendido, bootloader não testado ou ausência de imagem de retorno.

**P3 — decidir se vale o caminho B**

- só iniciar o port completo se o objetivo for um firmware aberto de longo prazo e
  se hardware/recovery forem documentados. Antes disso, o caminho A entrega valor
  com muito menos risco.

## 6. Fontes e reprodutibilidade

- Documentos locais: [`GP180.md`](GP180.md), [`ANALISE-GP180-ANOTADA.md`](ANALISE-GP180-ANOTADA.md),
  [`HTFW-FORMATO.md`](HTFW-FORMATO.md), [`EMULADOR-E-NAM.md`](EMULADOR-E-NAM.md),
  [`BENCHMARK-NAM.md`](BENCHMARK-NAM.md).
- Repositório do usuário: [OpenGP150](https://github.com/GalangKangin/OpenGP150)
  (commit `322ce0f`; branch `dev`, sem suporte GP-180).
- Referência de hardware/memória da GP-150: [`gp150-htfw`](../work/gp180/ref/gp150-htfw-HEAD/README.md#L689-L700)
  (RT1064 pela marcação; mapa ITCM/DTCM/OCRAM/SDRAM) e o seu `FINDINGS.md`
  (§8 e §32, tabela de carga e partições).
- Presets e catálogo usados no confronto: [Valeton-GP180-Rev-Eng](https://github.com/majabojarska/Valeton-GP180-Rev-Eng).
- FCC: [2AHJS-GP180](https://fccid.io/2AHJSGP180); entre os exhibits há
  “Internal photos” e o schematic chamado `MIMXRT1046CORE`.
- NXP, *i.MX RT1040 Crossover Processors for Extended Industrial Products*,
  rev. 3, 09/2024 (datasheet `IMXRT1040XEC`): o RT1046 tem 1 MB de RAM on-chip
  (512 KB FlexRAM + 512 KB OCRAM) e a família admite variantes de 528/600 MHz.
  Cópia local: [`IMXRT1040_FARNELL_4508724.pdf`](../work/gp180/ref/datasheets/IMXRT1040_FARNELL_4508724.pdf).
- Validação: `work/gp180/image-review/validate_image_claims.py`,
  `image-validation.json` e a cópia da imagem em
  `work/gp180/image-review/WhatsApp-2026-12-23-source.jpg`
  (SHA-256 `4a5ec82d…9c057`).

**Limites do trabalho:** não abri o pedal, não acessei o hardware, não testei
gravação e não executei a suíte Rust do OpenGP150 (não há `cargo` na máquina).
As contagens e resultados de emulação aqui vêm dos documentos/artefatos do
projeto, salvo onde indicado como execução local.

## 7. Atualização — leitura do ecossistema de editores (23/12)

A leitura dos editores/bibliotecários indicados pelo usuário está em
[`ECOSSISTEMA-EDITORES-E-BIBLIOTECAS-2026-12-23.md`](ECOSSISTEMA-EDITORES-E-BIBLIOTECAS-2026-12-23.md).
Dois resultados mudam o que estava escrito acima:

- **O CRC do `.prst` foi resolvido.** É CRC-16 com `0xA001` sobre
  `[0x10:1124]`, big-endian em `0x0E`, com seed por modelo: **GP-180 =
  `0x2380`**, GP-150 = `0xE011`. Verifiquei 200/200 `.prst` de GP-180 e 12/12
  arquivos GP-150 do fork; ver `preset-crc-validation.json` no mesmo diretório
  de `image-validation.json`.
- **As ferramentas de leitura do `gp150-htfw` já funcionam no payload do
  GP-180**: `gfx_index` achou 132 imagens ancoradas, `lv_font` achou 14 fontes,
  `lv_layout` achou 15 telas e `gif_tool` achou o GIF de boot. A ressalva antiga
  de que a ferramenta da GP-150 erraria o descritor no GP-180 não vale para o
  código final do `gp150-htfw` (pixels antes do descritor nos dois).
