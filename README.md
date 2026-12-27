# teste-gp-180

Pesquisa aberta sobre o **Valeton GP-180**: leitura do firmware oficial, do
formato de preset, do ecossistema de editores e do que pode ser aproveitado para
software/firmware próprio. Snapshot de **23/12/2026**.

> **Nada foi gravado no pedal.** Este repositório contém notas, relatórios e
> scripts de validação offline. Não contém firmware, bootloader, dump completo
> do aparelho nem instruções para gravar imagem.

## Leia primeiro

1. [Avaliação de firmware customizado](20-VALETON-GP180/AVALIACAO-FIRMWARE-CUSTOM-2026-12-23.md)
   — o que já funciona no GP-180, o que ainda não foi provado e os caminhos
   possíveis (patch incremental × port do OpenGP150).
2. [Editores, bibliotecários e referências](20-VALETON-GP180/ECOSSISTEMA-EDITORES-E-BIBLIOTECAS-2026-12-23.md)
   — leitura do VLTN Tone Studio, GP200 Studio, valeton-gp150-editor,
   Valeton-GP180-Rev-Eng, gp150-htfw, OpenGP150, gist e driver-fix.
3. [Pesquisa profunda por firmware pronto](20-VALETON-GP180/PESQUISA-FIRMWARE-PRONTO-2026-12-23.md)
   — dois firmwares customizados prontos para GP-180 (Matrix R18 e VFX alpha2),
   hashes, o que cada um oferece e por que nenhum tem validação completa em hardware.
4. [Objetivo: cadeias paralelas, cadeia livre e mais blocos](20-VALETON-GP180/OBJETIVO-CADEIAS-PARALELAS-2026-12-23.md)
   — o que os firmwares prontos não entregam e o caminho técnico para chegar lá.
5. [Plano estilo Tank Pro para GP-180](20-VALETON-GP180/PLANO-ESTILO-TANKPRO-2026-12-26.md)
   — referência NGD6b (20 slots, 4 ramos, cenas, gestos) e a ordem de ataque no GP-180.
6. [Mapa do executor da cadeia — PendSV em b1](20-VALETON-GP180/MAPA-EXECUTOR-CADEIA-2026-12-27.md)
   — 27/12: o laço real não está em `d`; está em `0x0001E208` (PendSV),
   com ordem em `0x2025C5A0`, buffers de bloco e acumulador `0x2025A1C4`.
7. [O que aproveitar do Ampero II Stage](20-VALETON-GP180/APROVEITAMENTO-AMPERO-STAGE-2026-12-27.md)
   — orçamento de DSP, modelo de cenas, kernels C99 e harness Rust do Stage.

## O que já está estabelecido

> **Correção de 27/12:** a região `d` (“MainDSP”) é uma **biblioteca relocável**
> carregada para `0x81400000` pelo loader `0x3EB4`, não um segundo núcleo em
> XIP. O **laço real da cadeia** está em `b1` ITCM: `0x0001E208` (handler
> PendSV). Ele lê a sequência em `0x2025C5A0` e chama por slot o dispatcher
> `0x4300`. O mapa, os buffers e o acumulador final estão em
> [MAPA-EXECUTOR-CADEIA-2026-12-27.md](20-VALETON-GP180/MAPA-EXECUTOR-CADEIA-2026-12-27.md).
> Textos anteriores que dizem “d em XIP” descrevem a hipótese antiga.

- **GP-180 = família NXP i.MX RT10xx / Cortex-M7F**, com RT1046 muito provável
  (schematic do FCC chamado `MIMXRT1046CORE`); a GP-150 tem marcação RT1064. Os
  dois compartilham grande parte do mapa de endereços, das partições de firmware
  e da família de periféricos — mas isso não os torna o mesmo chip nem garante
  pinagem/clock iguais.
- **O container HTFW oficial do GP-180 está decodificado** (LZO1X + CRC-16/MODBUS).
  O projeto já gerou patches de arte/layout aceitos pelo `checkCrc` do Valeton
  Suite; **nenhum foi gravado no hardware**.
- **O `.prst` de 1.128 bytes está mapeado.** 12 blocos de 68 bytes em `0x84`,
  ordem em `0x78`, 15 `float32` LE por bloco, nome em `0x2C`. O CRC-16 foi
  resolvido: polinômio `0xA001` refletido sobre `[0x10:1124]`, big-endian em
  `0x0E`, com seed **`0x2380` na GP-180** e **`0xE011` na GP-150**.
  Conferido em 200/200 `.prst` de GP-180 e 12/12 de GP-150.
- **O VLTN Tone Studio 1.1.0 é o editor mais completo** e o único com validação
  de campo documentada em GP-180: backup dos 200 presets e escrita USB em
  firmware 1.1.1 passaram. Edição por BLE não funcionou em 1.1.1; Bluetooth
  ficou para MIDI de performance.
- **Nenhum editor da lista grava firmware.** O caminho real para firmware
  customizado continua sendo engenharia reversa do app oficial 1.1.1 +
  compactação/CRCs + validação offline; depois mapear code caves, testar um
  patch reversível e só então lógica nova. Bootloader/recuperação do GP-180
  ainda não foram provados.

## O que há nesta pasta

```
20-VALETON-GP180/
  GP180.md                         panorama inicial do produto
  ANALISE-GP180-ANOTADA.md         análise consolidada do firmware 1.1.1
  HTFW-FORMATO.md                  formato do container (com errata incorporada)
  EMULADOR-E-NAM.md                emulador Unicorn e caminho NAM
  BENCHMARK-NAM.md                 medição do kernel NAM
  AVALIACAO-FIRMWARE-CUSTOM-2026-12-23.md
  ECOSSISTEMA-EDITORES-E-BIBLIOTECAS-2026-12-23.md
work/gp180/image-review/
  validate_image_claims.py         imagem do Facebook × 200 .prst reais
  image-validation.json
  verify_preset_crc.py             CRC-16 dos presets, seeds GP-150/GP-180
  preset-crc-validation.json
```

Os cinco primeiros documentos são **snapshots cronológicos** e contêm
conclusões antigas já corrigidas (por exemplo, o “codec de escape” do HTFW não
existia: era LZO1X). Leia as ressalvas dos relatórios de 23/12 antes de usar
algum número deles.

## Reproduzir as duas validações

Os scripts usam só a biblioteca padrão do Python e não incluem dados de
terceiros. Para rodar, clone os dois conjuntos de evidência nos caminhos
esperados:

```bash
git clone https://github.com/majabojarska/Valeton-GP180-Rev-Eng.git work/gp180/ref/Valeton-GP180-Rev-Eng
git clone https://github.com/lucanenni/valeton-gp150-editor.git work/gp180/ref/valeton-gp150-editor
python work/gp180/image-review/validate_image_claims.py
python work/gp180/image-review/verify_preset_crc.py
```

`verify_preset_crc.py` grava `preset-crc-validation.json` ao lado; o resultado
versionado aqui já foi produzido assim.

## Limites e terceiros

- **Não redistribuído aqui:** firmware oficial ou patchado, regiões extraídas,
  dumps/decompilação do firmware, catálogo proprietário do Valeton Suite,
  repositórios de terceiros completos, o print original do Facebook (contém
  dados pessoais de terceiros) e os 200 `.prst` brutos. Os relatórios citam
  esses arquivos como caminhos do workspace de origem; os links para projetos
  externos abaixo são a fonte.
- Fontes principais: [Valeton-GP180-Rev-Eng](https://github.com/majabojarska/Valeton-GP180-Rev-Eng)
  (GPL-3.0), [VLTN Tone Studio](https://github.com/grzmol/VLTN-Tone-Studio)
  (GPL-3.0), [gp200-studio](https://github.com/kabir0st/gp200-studio) (GPL-3.0),
  [valeton-gp150-editor](https://github.com/lucanenni/valeton-gp150-editor)
  (MIT), [gp150-htfw](https://github.com/egorcipa8-debug/gp150-htfw) (MIT),
  [OpenGP150](https://github.com/GalangKangin/OpenGP150) (GPL-3.0-only).
- Nenhuma licença nova é declarada para este snapshot. Marcas e conteúdo de
  terceiros pertencem a seus donos. Use por sua conta e risco; modificação de
  firmware pode anular garantia e danificar o aparelho.

## Atualização: há firmware customizado pronto

A pesquisa de 23/12 encontrou **dois firmwares customizados prontos para a
GP-180**, ambos experimentais e sem validação completa em hardware:

- **Valeton Matrix R18 (Simonas)** — binário fechado com blocos universais,
  efeitos duplicados e efeitos novos (OC2, 2bandComp, Bass Synth, MiniMoog,
  Stereo Balance). O site diz que a **GP-180 passou só em testes offline** e
  ainda precisa de validação em hardware. Exige a Suite Matrix própria.
- **VFX firmware alpha2 (ricardojlrufino)** — firmware baseado no stock 1.1.1
  com suporte a efeitos programáveis VFX. Tem especificação, SDK e extrator de
  efeitos de fábrica abertos (MIT/GPL), mas o alvo GP-180 só tem prova
  `build`; o firmware é alpha e o binário não tem fonte público.

Os arquivos foram baixados e validados offline: modelo GP-180, versão V1.1.1,
CRC global e 7/7 CRC de seção OK. O VFX altera só a região `b` (+5.196 B); o
Matrix R18 altera `b` (+584 B) e `d` (+596.208 B). **CRC válido não é prova de
boot nem de segurança em hardware.** Detalhes, hashes, links e riscos em
[PESQUISA-FIRMWARE-PRONTO-2026-12-23.md](20-VALETON-GP180/PESQUISA-FIRMWARE-PRONTO-2026-12-23.md)
e `work/gp180/firmware-ready-validation.json`.

## Estado curto

**Há firmware customizado pronto para a GP-180** (Matrix R18 e VFX alpha2), mas
nenhum com validação completa em hardware. O caminho mais alinhado a criar
efeitos próprios é o **VFX**: firmware + SDK/spec aberto. O caminho de menor
esforço para funcionalidades prontas é o **Matrix R18**. Continua valendo o
gate: backup, recuperação testada e ensaio controlado antes de gravar. Um
firmware totalmente independente (substituir o stock) ainda não existe; o
OpenGP150 é uma base promissora, mas sem suporte ao modelo.
