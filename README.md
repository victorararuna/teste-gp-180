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

## O que já está estabelecido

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

## Estado curto

**Dá para fazer um firmware customizado “incremental” do GP-180** a partir do
oficial 1.1.1: arte/UI, presets e, com trabalho adicional de code caves/hook,
otimização de kernel ou novas funções. **Não existe ainda um firmware
totalmente independente pronto para GP-180** — o OpenGP150 é uma base
promissora de baixo nível, mas ainda sem suporte ao modelo.
