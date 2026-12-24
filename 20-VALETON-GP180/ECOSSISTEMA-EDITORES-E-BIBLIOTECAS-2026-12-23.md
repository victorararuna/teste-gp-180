# GP-180 — editores, bibliotecários e referências: o que aproveitar

**Data:** 23/12/2026  
**Escopo:** leitura dos repositórios indicados — VLTN Tone Studio, GP200 Studio
(`src/gp1x0`), valeton-gp150-editor, drewmerc302/valeton-gp50,
Valeton-GP180-Rev-Eng, gp150-htfw, OpenGP150 — mais o gist de presets de fábrica e
o hotone-family-firmware-fix. Nada foi gravado no pedal.

Os clones estão em `work/gp180/ref/`. Os commits usados foram:
`VLTN-Tone-Studio` `c18bf5c` (12/12), `gp200-studio` `9c2b40c` (13/12),
`valeton-gp150-editor` `a3374df` (03/12), `valeton-gp50` `47b2b58` (26/10),
`Valeton-GP180-Rev-Eng` `11edfe5` (02/09), `OpenGP150` `322ce0f` (21/12).
A varredura de inventário foi completa; em documentos muito longos (CHANGELOG,
PERFORMANCE, planos históricos) li as seções pertinentes e o índice.

## 1. Resposta curta

**Para usar e editar a GP-180 hoje, o VLTN Tone Studio é a melhor ferramenta da
lista e a única com validação de campo documentada em GP-180.** Para reaproveitar
código, o núcleo dele (`gp150/lib`) e a versão mais recente do GP200 Studio
(`src/gp1x0`) são as melhores fontes. O `valeton-gp150-editor` é ótimo como
laboratório Python/MIT da GP-150, mas **não tem alvo GP-180**. O
`valeton-gp50` é o ancestral histórico. O gist é só texto de apoio; o
`hotone-family-firmware-fix` é reparo de driver do Windows, não ferramenta de
firmware. **Nenhum editor desta lista gera, compila ou grava firmware.**

## 2. O que cada projeto entrega

### 2.1 VLTN Tone Studio — o mais completo e o mais validado

`grzmol/VLTN-Tone-Studio`, v1.1.0, commit `c18bf5c`, **GPL-3.0-only**.
Electron/React/TypeScript, mas o núcleo da família GP-150/180 é ESM puro,
isomorfo e sem dependências.

- **Suporte:** GP-180 USB PID `0x0188`, interface MIDI 03, 200 presets, 12 módulos,
  três footswitches (A–C), Global EQ e settings. A GP-150 usa o mesmo protocolo e
  o mesmo `.prst` de 1.128 B; o app as distingue pelo nome da porta
  (`app/src/shared/devices.ts`, `docs/DEVICES.md`).
- **Validado em hardware:** `docs/PERFORMANCE.md` §Hardware results registra, em
  GP-180 firmware 1.1.1, backup dos 200 presets (21/10) e escrita USB de preset
  (26/10) **aprovados**. Escrita de User IR **não** está entre os testes de
  hardware documentados. A GP-150 não foi testada em hardware por esse projeto.
- **O que faz:** edição viva de 12 módulos em qualquer ordem; biblioteca de 200
  slots; backup/restore/comparação; import/export `.prst`; settings do pedal e
  Global EQ; três FS no GP-180; NAM A1/A2 → SnapTone; IRs de usuário; simulação
  (`?mock=gp180`); Tone Match e recursos de show/MIDI. O foco recente do app é
  muito maior que editar timbre (stems, setlist, letras etc.).
- **Bluetooth:** só MIDI de performance. Em GP-180 1.1.1 o pedal conectou mas não
  respondeu ao handshake do editor; edição fica em USB (`docs/BLUETOOTH.md`).
- **NAM:** o app **não grava NAM nativo**. Converte `.nam` A1/A2 para o SnapTone
  VTSI de 8.840 B e envia pelo comando `0x1050` o arquivo de 2.696 B aceito pela
  família GP-150. A conversão depende do sinal de excitação proprietário
  `nam_input_wav.wav` e do caminho de clonagem; não é um encoder `.namb` livre.
  A constante `0x1090` (upload de NAM) está em `protocol.mjs`, mas **não** há
  método de sessão/app que a use.
- **IR:** 20 slots; a sessão envia 2.048 amostras int32 LE (24 bits com sinal);
  o preparador usa 683 amostras a 44,1 kHz e preenche o resto com zero.
  É escrita sem leitura de volta de conteúdo; só listas de nomes.
- **Preset `.prst`:** `gp150/lib/prst.mjs` modela 1.128 B como TLV: `0x3011` →
  `0x3010` → `0xFFFF` → `0x3020` → `0x3030` → `0x3050` → `0x3060` → `0x3070` →
  `0x3080`. Nome em `0x2C` (72 B reservados, máximo 15 ASCII); ordem em `0x78`;
  12 blocos de 68 B em `0x84`; 15 f32 em `+8`; knobs em `0x3B4`; EXP em `0x3C4`;
  máscara de ativos e FS A/B/C em `0x440`. O codec é preservador de bytes
  desconhecidos e tem testes vetoriais.
- **Protocolo:** `protocol.mjs` tem framing 7-bit/nibble, CRC-8 polinômio `0x31`,
  pacotes de 119 B decodificados, ACK/reenvio, comandos de preset/param/modelo/
  globals/IR/SnapTone. O `NOTICE` diz que reencoda 8.980 quadros das capturas
  do GP-180 byte a byte.
- **Ativos diretamente portáteis:** `protocol.mjs`, `prst.mjs`, `session.mjs`,
  `catalog.mjs`, `mock-device.mjs` e testes. O codec documenta que o **checksum
  do `.prst` era desconhecido e é zerado nas edições** — isso foi superado por
  outro projeto (ver §3).

**Armadilha de reúso:** em Node, `fs.readFileSync()` devolve um `Buffer` (que é
`Uint8Array`). O `toBytes()` devolve o próprio objeto e `applyPatchEdits()` faz
`slice()`, que em `Buffer` **compartilha memória**. Resultado observado: o
objeto original é mutado e o checksum antigo não é zerado. Em navegador o
`Uint8Array.slice()` não tem esse problema. Num CLI Node, converta com
`Uint8Array.from(buf)` antes de chamar o codec.

### 2.2 GP200 Studio `src/gp1x0` — pequeno, novo, com dois truques valiosos

`kabir0st/gp200-studio`, branch `PRODUCTION`, commit `9c2b40c`, **GPL-3.0-only**.

- **Não é outra branch:** o suporte é uma página separada `/gp150-gp180`, no
  diretório `src/gp1x0`, dentro do mesmo branch. Publicada em 12–13/12/2026.
- **Ainda não foi testada em GP-150 nem GP-180 reais** — os próprios README,
  guia e cabeçalhos de `src/gp1x0/` dizem isso; só simulador e capturas. A guia
  manda fazer leitura/backup primeiro.
- **Escopo:** abrir/editar `.prst` offline, ler nomes e patch sem trocar o
  patch ativo, backup ZIP dos 200 (somente leitura), edição viva experimental
  (parâmetros e liga/desliga do patch atual) e gravação de **um slot**, opt-in.
  Não tem IR, NAM/SnapTone, Global EQ, reordenar, footswitches, setlist etc.
- **Escrita guardada:** `guardedWrite.ts` só escreve com autorização explícita,
  modelo confirmado, backup do patch antigo salvo em arquivo antes, leitura de
  volta, e restauração do antigo se a conferência falhar. É um bom padrão para
  qualquer automação nossa de testes no pedal.
- **Checksum resolvido:** `prst.ts` define
  `PRST_CHECKSUM_SEEDS = { gp150: 0xE011, gp180: 0x2380 }` e
  `crc16()` sobre `[0x10:1124]`, polinômio `0xA001` refletido,
  armazenado big-endian em `0x0E`. Diz que o seed do GP-180 foi conferido em
  200/200 dumps reais. O do GP-150 veio de fonte externa e não foi validado ali
  — nós validamos em 12/12 arquivos GP-150 do fork (ver §3).
- **Código GP-200:** os `.prst` de 1.224 B, SysEx, 305 modelos e backup são
  outra geração; não servem para GP-150/180. Só utilitários sem formato
  (`zipStore`, diagnóstico MIDI, padrões de teste) são aproveitáveis.

### 2.3 valeton-gp150-editor — laboratório Python/MIT da GP-150

`lucanenni/valeton-gp150-editor`, commit `a3374df` (03/12), **MIT**, fork de
`drewmerc302/valeton-gp50`. Tem todo o trabalho real de GP-150; o upstream
original não tem.

- **GP-180?** A pesquisa `design/GP150_GP180_SUPPORT.md` inferiu que o app
  Valeton Mobile usa `module150_data.json` para ambos e que a GP-180 seria
  variante de chassi. É indício, não prova. O código é hard-coded para GP-150:
  `findPort` exige “GP-150”, não há perfil GP-180, os tamanhos/porta são fixos.
  **Não é um editor GP-180 operacional.**
- **Muito aproveitável para GP-150 e para aprender a fazer igual na GP-180:**
  `patch/gp150_format.py` (decode/write do `.prst` e checksum),
  `patch/gp150_wire.py` (remontagem), `patch/gp150_catalog.py`,
  `gp150_set_param.py`, `gp150_write_preset.py`, `gp150_snaptone_upload.py`;
  gêmeos JS em `app/static/` e cliente `webmidi_gp150.js`; testes e capturas
  reais em `re/gp150_captures/`; servidor MCP headless (`mcp/`) para automação.
- **Recursos:** Explorer de 200 presets, model picker, reorder, renomear,
  clear, biblioteca com backup ZIP/restore, setlists, edição de settings,
  upload de IR, NAM A2 Lite, SnapTone `.clo`, **profiler de amp** a partir de
  NAM/gravação, conversor GP-50→GP-150 e MCP. Validado em uma GP-150 1.1.1.
- **NAM nativo:** usa o comando `0x1090`; NAM aceito é “lite” WaveNet com
  cabeçalho de 496 B + 1.871 pesos f32 e CRC-32. É a pista mais direta para
  testar upload de NAM nativo na GP-180 (que ganhou A2 Lite na 1.1.1), mas
  nada disso foi exercitado numa GP-180.
- **SnapTone `.clo`:** VTSI de 2.696 B (136 B de cabeçalho + 2.560 de dados),
  com CRC-16/MODBUS no cabeçalho e truncamento para evitar auto-oscilação.
- **Contradições a não herdar:** partes antigas do texto ainda dizem que o
  “core” é MVsilicon B1 sem ferramenta; o `gp150-htfw` identifica RT1064 e a
  análise de firmware ARM é viável. `STATUS.md`/`BACKLOG.md` também se
  contradizem com `BACKLOG_GP150.md`. Use o código e os testes atuais.

### 2.4 drewmerc302/valeton-gp50 — ancestral, não a estrada da GP-180

`drewmerc302/valeton-gp50`, commit `47b2b58` (26/10), **MIT**. É o editor
original GP-5/GP-50, com o site aposentado por falta de hardware. **Não tem
implementação GP-150**: compartilha com o fork documentos de pesquisa idênticos
(`design/GP150_GP180_SUPPORT.md`, `re/HTFW_FORMAT.md`, etc.) e o BACKLOG.
O protocolo e o `.prst` de 507/552 B não valem para a GP-180. Valor: histórico
das descobertas e, via fork, licença MIT.

### 2.5 Valeton-GP180-Rev-Eng — a fonte primária

`majabojarska/Valeton-GP180-Rev-Eng`, `11edfe5`, **GPL-3.0**. É a melhor fonte
factual do GP-180: **200 `.prst` reais**, `effect-wire-schema.json` (348
entradas), registros USB/SysEx, notas de BMAN/NAMB/VTSI e ferramentas de
decodificação. Seu corpus é a base do catálogo do VLTN e dos testes. O objetivo
declarado é editor/PWA, **não modificar firmware**. Vários documentos são
históricos e alguns números antigos já foram superados (por exemplo, o
`GP180.md` local dizia que o CRC-16 do `.prst` não era CRC; ver §3). Confirme
no código/dados antes de citar um campo.

Algumas ressalvas ao usar o acervo:

- os 200 arquivos são apenas **103 conteúdos distintos**: 98 dos slots 101–200
  chamam-se “It's GP-180” e são idênticos exceto pelo índice em `0x04`; os 100
  primeiros é que variam de fato. Use-os como formato/casos de fábrica, não como
  200 sonoridades independentes;
- o `effect-wire-schema.json` traz nomes, `fxid`, faixas e defaults úteis, mas
  os 1.701 registros `wire` repetem um **placeholder genérico**
  (`0x18`, módulo em offset 34, seletor em 39–40, float em 45–52,
  “parameter discriminator pending”). Isso não é o mapa definitivo dos
  parâmetros na SysEx; use VLTN/GP150-editor para o protocolo moderno;
- a análise chama o `.prst` de “offsets fixos”; a visão mais nova (VLTN e
  GP200 Studio) mostra que são **registros TLV** cujos campos caem nos mesmos
  offsets. O arquivo é o mesmo; não é outro formato;
- na parte NAM, **NAMB** (7.980 B, `BMAN`, versão 1, 1.871 pesos f32 contíguos
  em `+0x1F0`, CRC-32/IEEE em `+0x18`) é diferente do **BMAN transmitido**
  (8.123 B), que é uma projeção — nos 17 pares, 67 B removidos e 210 zeros
  acrescentados; os pesos não ficam contíguos. O `gp180_bman.py` ainda escreve
  array contíguo em `0x1EC` e deve ser tratado como scaffold histórico;
  `gp180_namb.py`/`verify_namb_bman.py` são a evidência mais nova;
- há duas descrições de IR a conciliar: o VLTN envia 8.192 B de int32 LE
  (2.048 amostras) e o corpus do RE descreve 1.348 amostras int16 BE em 8.150 B.
  É uma diferença real de comando/formato a testar, não ignore;
- o canal “famílias `0x24`/`0x70`” nos relatórios antigos e o `Device150`
  (comandos `0x1040`, `0x1050`, `0x3011`…) do VLTN vêm das mesmas capturas,
  mas em camadas de decodificação diferentes. Para operação, use o codec novo
  do VLTN, não tente reinventar o enquadramento a partir do texto antigo.

### 2.6 gp150-htfw — referência de baixo nível e de edição de UI

`egorcipa8-debug/gp150-htfw`, **MIT**. Traz investigação de hardware realmente
confirmada na GP-150 (módulo com marcação **i.MX RT1064**, não RT1062 como diz o
README do OpenGP150), mapa de memória, tabela de carga e o **GP-150 Studio**
em Python: imagens, descritores, textos/fontes, GIF de boot, layout LVGL e
recompilação com CRC-16/MODBUS. Reconstrução já foi **gravada e iniciou em
GP-150 real**.

**A boa notícia:** as ferramentas de leitura foram experimentadas, sem escrita,
sobre o payload do GP-180 v1.1.1 e funcionaram. `flat_image.load_table` leu os
dois segmentos (220.153 B → ITCM; 5.108.521 B → `0x80000000`);
`gfx_index.scan` achou 139 candidatos, sendo **132 com a relação de endereço
esperada**; `lv_font.find` achou **14 fontes** com os mesmos glyph counts, bpp,
alturas e tamanhos da tabela GP-150; `lv_layout.Layout` achou as **15 telas**
(10.034 chamadas); e `gif_tool.find` achou o GIF de boot 320×240 em payload
`0x217145` (507.202 B, GP-150: 474.509 B). Ou seja, parsers/índices de
imagem, fonte, layout e GIF são diretamente aproveitáveis; os limites,
endereços e decisões de escrita são específicos da imagem.

Atenção: o README ainda contém frases antigas dizendo descritor antes dos
pixels; o `FINDINGS.md` §§32–36 e o código final já corrigiram para
**pixels antes do descritor**, o que também vale no GP-180. A edição de
imagem/fonte/layout no GP-180 ainda não foi testada em hardware, e a
reescrita LZO depende do DLL do fabricante.

### 2.7 OpenGP150 — firmware aberto alternativo, só GP-150

`GalangKangin/OpenGP150`, `322ce0f`, **GPL-3.0-only**. Já analisado no
relatório principal: firmware bare-metal completo para GP-150, sem suporte
GP-180. É base de estudo para DSP/NAM/whitebox/UI e para ideias de HAL, mas
não é um caminho de firmware pronto. Ver [`AVALIACAO-FIRMWARE-CUSTOM-2026-12-23.md`](AVALIACAO-FIRMWARE-CUSTOM-2026-12-23.md).

### 2.8 Gist de presets de fábrica — texto de apoio, não engenharia

`NotoriousREV/GP-180_Factory_Presets.md` é um Markdown com **100 nomes** de
presets (001–100), uma tabela de 11 modelos de amp “confirmados” e, para o
resto, “likely references” por artista/banda. Não contém bytes, `.prst`,
parâmetros, cadeia, IR ou IDs. A última atualização diz firmware v1.0.0.
Um comentário aponta que 096–100 não usam AC Sim como o texto sugere.

Uso legítimo: documentação de UI, nomes de exibição, descrições, QA de
apresentação. **Não use para preencher modelo/parâmetro de um preset.**

### 2.9 hotone-family-firmware-fix — só bancada Windows 11

`cesardamien/hotone-family-firmware-fix`, **MIT**. Surgiu de uma GP-180 presa
em 0% na atualização; `README.pt-BR.md` e `docs/SUPPORTED-DEVICES.md` dão
GP-180 v1.0.0–1.1.1 como confirmada em Windows 11 25H2. PIDs: `0188` normal e
`0189` bootloader. O sintoma é conflito `usbmidi2.sys` × `wdma_usb.inf` em
Windows MIDI Services; o script força o driver legado via API do Windows.

**Não é ferramenta de firmware** e não deve ser executado por rotina. O script
altera associações de driver e duas chaves de política, tenta também IDs
genéricos de áudio/MIDI (pode atingir outras interfaces) e não tem rollback
automático. Se a GP-180 não conectar ou o update travar em 0%, primeiro use o
diagnóstico e o *Device › Diagnostics* do VLTN; só então considere o procedimento,
preferencialmente em máquina de teste com exportação das chaves. A troca de
driver não desbloqueia firmware customizado.

## 3. O checksum do `.prst` foi resolvido — e confere na GP-180

O VLTN diz que o algoritmo do campo `0x0E–0x0F` era desconhecido e zera o
campo nas edições. O fork da GP-150 o resolveu para a GP-150:

```
CRC-16, polinômio 0x8005 refletido (0xA001), sem XOR final
bytes 0x10..0x463 inclusive (1124 exclusivo), big-endian em 0x0E
init GP-150 = 0xE011
```

O `src/gp1x0/prst.ts` do GP200 Studio traz `PRST_CHECKSUM_SEEDS` com **GP-180 =
`0x2380`**. Independentemente, conferi com
[`verify_preset_crc.py`](../work/gp180/image-review/verify_preset_crc.py):
**200/200 `.prst` do GP-180 dão match com seed `0x2380`; 0/200 com `0xE011`.
12/12 arquivos GP-150 do fork dão match com `0xE011`.** Resultado:
[`preset-crc-validation.json`](../work/gp180/image-review/preset-crc-validation.json).

Consequência prática: ao gerar ou editar um `.prst` para a GP-180, podemos
gravar o CRC correto em vez de zerar o campo. O zero continua aceito e o CRC
**não é autenticação/MAC** (qualquer pessoa recria com o algoritmo). É
integridade, não assinatura.

## 4. O que aproveitar, em ordem de utilidade

| # | Ativo | Uso concreto no nosso projeto | Licença / cuidado |
|---|---|---|---|
| 1 | `VLTN gp150/lib/{protocol,prst,session,catalog}.mjs` | CLI/backend para inspecionar, validar, comparar e preparar `.prst`; ler/gravar presets e globals com ACK/readback; gerar casos de teste para emulador e para o firmware patchado | GPL-3.0-only; converter `Buffer`→`Uint8Array` em Node; versão 1.1.0 |
| 2 | `gp200-studio/src/gp1x0/prst.ts` (seed `0x2380`) | Escrever CRC correto dos `.prst` GP-180; validar autoria dos 200; detectar modelo pelo seed | GPL-3.0-only; código não testado em hardware, mas o CRC foi conferido 200/200 por nós |
| 3 | `gp200-studio/src/gp1x0/guardedWrite.ts` | Modelo para qualquer ferramenta que escreva no pedal: opt-in, backup antes, readback, restore | GPL-3.0-only; o rollback depende do mesmo protocolo que pode ter falhado |
| 4 | `VLTN gp150/lib/session.mjs` + `prst.mjs` | Backup automático dos 200 antes de qualquer ensaio; escrever preset/Global EQ em slot de rascunho; reproduzir o que o aparelho faz | hardware real só em GP-180 1.1.1 para backup/USB; upload IR não testado |
| 5 | `valeton-gp150-editor/patch/gp150_format.py` e `gp150_snaptone_upload.py` | Referência Python para CRC/escrita/SnapTone e pista de upload de NAM nativo `0x1090` (A2 Lite 496 B + 1.871 pesos) | MIT; projeto é só GP-150, sem alvo GP-180; validar antes de escrever |
| 6 | `gp150-editor/mcp` e `app/static/webmidi_gp150.js` | Automação headless e cliente WebMIDI de referência para ferramenta própria | MIT; adaptar porta/`findPort` e confirmar modelo |
| 7 | `Valeton-GP180-Rev-Eng` (200 `.prst`, `effect-wire-schema.json`, capturas) | Corpus de regressão, nomes/faixas de modelo, validação de formato e documentação | GPL-3.0; não redistribuir conteúdo proprietário extraído do Suite sem checar |
| 8 | `gp150-htfw` — `flat_image`, `gfx_index`, `lv_font`, `lv_layout`, `gif_tool`, `tools/thumb_imm` | Escanear e preparar edição de imagens, fontes, strings, layout e GIF de boot do GP-180; as sondas de leitura já acharam 132 imagens, 14 fontes, 15 telas e o GIF de boot no payload v1.1.1 | MIT; as sondas foram de leitura; escrita no GP-180 não foi testada. Usar `FINDINGS` final/código, não frases antigas do README |
| 9 | VLTN `snaptone/` (pipeline A1/A2 → VTSI) e `userir/` | Preparar SnapTones/IRs para testar áudio em vez de mexer no DSP stock | GPL-3.0; conversão usa sinal proprietário; não é NAM nativo; provenance do código de clonagem merece revisão |
| 10 | gist e driver fix | Apenas documentação de presets e triagem de Windows 11 | gist é especulativo; fix é condicional e mexe em drivers/registro |

## 5. O que isso muda no plano de firmware

**Ajuda muito o caminho de testes, não o de código executável.** Com VLTN/GP200
Studio podemos:

1. fazer backup restaurável dos 200 presets e das configurações antes de qualquer
   ensaio; restaurar/verificar por readback;
2. usar edição viva de parâmetro/modelo como estímulo observável para emular ou
   rastrear os caminhos do firmware stock (ex.: qual comando `0x3033` chega e
   como o DSP reage), sem gravar imagem;
3. importar `.prst` de teste com CRC correto para o emulador e para o aparelho
   (inclusive NAM mode, ordem de blocos, FS C);
4. validar que o nosso parser/writer continua igual ao comportamento oficial
   antes de testar um patch de firmware.

**Não ajuda a achar code caves, assinar/empacotar imagem ou recuperar o pedal.**
Nenhum desses editores contém DFU/bootloader/flash de firmware. A única base de
firmware aberto continua sendo a OpenGP150 (GP-150, código/GPL) e o pipeline de
engenharia reversa local. O `gp150-htfw` mostra como a Valeton trata
imagem/texto na GP-150, mas não é um firmware alternativo.

## 6. Lacunas que continuam abertas

- backup/restore de **preset** não é backup do firmware; o bootloader e o modo
  de recuperação do GP-180 continuam não documentados;
- upload de IR na GP-180: rota e código existem no VLTN, mas não há teste de
  hardware documentado; obter/ler o IR de volta tampouco;
- NAM nativo: o VLTN só grava SnapTone convertido; o fork GP-150 tem upload
  `0x1090`, mas não foi testado em GP-180; achar o loader de pesos no emulador
  continua sendo trabalho separado;
- BLE no GP-180: handshake do editor não respondeu em fw 1.1.1; só MIDI de
  performance foi validado;
- o CRC do `.prst` é integridade frágil (qualquer um recalcula), não é
  autenticação; e o campo permitido para “sem CRC” é 0;
- as licenças GPL-3.0-only de VLTN, GP200 Studio, Valeton-GP180-Rev-Eng e
  OpenGP150 exigem copyleft em derivados distribuídos; gp150-htfw, editor
  GP-150 e fix são MIT, mas catálogos/conteúdo de fábrica têm origem separada.

## 7. Próximo passo sugerido

Antes de qualquer flash, montar um **workbench offline de GP-180** com os
módulos puros do VLTN e a regra de escrita guardada: `backup`, `inspect`,
`diff`, `validate crc`, `preview patch`. Isso é útil tanto para preparar o
teste de hardware do caminho A quanto para estudo do firmware. Depois, com o
pedal conectado e autorização explícita, a primeira operação é **somente
leitura** (identificar modelo, 200 nomes, backup), seguida de leitura de um
preset — não de gravação.
