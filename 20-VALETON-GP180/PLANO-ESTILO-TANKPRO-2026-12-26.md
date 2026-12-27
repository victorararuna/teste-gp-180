# GP-180 — plano de cadeia paralela, cenas e gestos no padrão do Tank Pro

**Data:** 26/12/2026  
**Alvo:** reproduzir no GP-180 o tipo de arquitetura que estamos fazendo no
Tank Pro (`ramo-b-ngd6`): cadeia paralela e livre, mais blocos, cenas robustas
e gestos de footswitch.

## O que foi feito no Tank Pro (referência conceitual)

Li os documentos do ramo `ramo-b-ngd6`: `NGD5A-SPEC.md`, `NGD6A-SPEC.md`,
`NGD6B-SPEC.md`, relatórios 201–216, `M1-CENAS-BLUEPRINT.md`,
`M1-GESTOS-CPU-BLUEPRINT.md` e `RELATORIO-TAG216.md`.

- **NGD6a/tag201:** 16 posições de efeito — 10 slots stock + 6 slots dinâmicos —
  com ordem arbitrária, pré/pós, um bloco paralelo de 2 a 4 ramos, ganho/mix/
  polaridade por ramo e Dry/Wet por slot estendido.
- **NGD6b/tag202:** 20 posições (10 stock + 10 dinâmicos), pan estéreo por ramo
  e três modos de saída: stereo pan mix, dual split (`L=ramo A / R=ramo B`) e
  wet/dry split (`L=seco / R=wet`).
- **Cenas M1 + NGD6b/tag203:** 4 cenas A–D por preset, troca gapless com
  crossfade nativo (~6,7 ms), armazenamento de enable/parâmetros dos 20 slots,
  fingerprint do preset, persistência em sidecar e comando MIDI CC 69 para
  recall/store.
- **Gestos M1:** footswitch com curto, duplo toque e hold de 800 ms; combos
  (ex.: A+C, A+D) e mudança de modo Scene/Stomp. Há blueprint e protótipo no
  emulador; parte da UI “Palco”/holds/combos ficou no simulador web.
- **Formato:** o preset stock continua válido e a topologia/cenas vivem em
  **sidecar** (NGD6b: 512 B por preset, `magic 0x4E36`, versão, ordem[20],
  branch_of[20], ganhos/mix/pol/pan, descritores dos slots extras, fingerprint
  e CRC). Gravação A/B com CRC, upgrade/downgrade e gate de identidade.
- **Validação:** tudo isso foi construído e testado no **emulador** pi32v2/WASM.
  No `tag216` o estado continua **NO-GO para hardware** até CH341A/recovery e
  `T-FLASH-1`. Não é uma arquitetura validada em silício.

**Nada desse código roda no GP-180:** o Tank Pro é JieLi AC792N, ISA
`pi32v2`; o GP-180 é ARM Cortex-M7 / i.MX RT10xx. O que se aproveita é o
desenho, o modelo de dados, os testes e as regras de segurança — que teriam
de ser implementados novamente em Thumb-2/ARM e na arquitetura do firmware
Valeton.

## Como isso se traduz no GP-180

### O que os firmwares prontos ajudam (pouco para este objetivo)

- **Matrix R18:** somente parte de “cadeia livre” (tipos selecionáveis e
  duplicados, com AMP/CAB/N–S/VOL ainda presos às posições originais).
  Continua uma cadeia única; o Web Suite não tem paralelo/roteamento; nenhum
  cena/gesto visível. Segue com 12 posições.
- **VFX alpha2:** permite efeitos dinâmicos, mas o efeito roda dentro de uma
  posição; não cria ramos, não aumenta a cadeia e não tem camada de cenas. Um
  único VFX pode conter um “rig paralelo” interno (dois ramos somados), mas
  isso é um efeito específico, não um roteador.
- Portanto, o objetivo exige **firmware próprio**, partindo provavelmente do
  stock 1.1.1 + os nossos patches. VFX/SDK podem ser úteis como laboratório de
  efeitos e para testar um efeito paralelo dentro de um bloco, mas não
  substituem o trabalho de roteamento.

### Meta de engenharia proposta

Adotar como norte o NGD6b do Tank Pro, adaptado aos recursos reais do GP-180:

1. **Cadeia paralela:** um bloco paralelo por preset, 2–4 ramos; trecho serial
   antes e depois; ganho, mix e polaridade por ramo; no mínimo pan estéreo.
2. **Cadeia livre:** ordem arbitrária e tipos livres entre as posições; a
   primeira versão pode conservar 12 posições.
3. **Mais blocos:** depois da prova de roteamento, acrescentar slots dinâmicos
   (alvo a validar; 16 e depois 20 são a referência do Tank Pro, **não uma
   promessa** para o GP-180).
4. **Cenas:** 4 cenas A–D por preset, memória de enable/parâmetros, troca
   gapless, persistência com CRC e fingerprint, recall/store.
5. **Gestos:** curto/duplo/hold + combos nos três footswitches A/B/C; se os
   botões/encoders permitirem, mais gestos. Precisamos mapear o input do
   GP-180 antes de prometer combinações ou tempos.

### Ordem de ataque (sem tocar no pedal)

1. **Mapear o executor da cadeia no MainDSP (`d`)**: onde a ordem dos 12 slots
   é percorrida, qual função processa cada bloco, onde estão os buffers e a
   soma. Localizar buffers de estado por bloco e orçamento de RAM/CPU.
2. **Prova em emulador (NGD5a-like):** dois ramos paralelos usando os 12 slots
   atuais; split/mix com ganho/polaridade; comparar contra referência.
3. **Cenas em emulador (M1-like):** snapshot de enable/parâmetros de 12 slots,
   recall com crossfade, fingerprint e persistência em um sidecar/extensão a
   definir. Não mudar topologia/modelos dentro da cena na primeira versão.
4. **Gestos:** mapear o scanner/eventos dos 3 footswitches e botões do GP-180;
   implementar gesto curto/duplo/hold e combos, depois associar a cenas.
5. **Slots extras:** só depois; escolher quantos cabem, como instanciar os
   modelos existentes e qual o teto de CPU/RAM.
6. Só com tudo validado em emulador + recuperação de hardware: gravar.

## Perguntas de projeto

- Topologia: uma entrada, 2–4 ramos, mixer para a saída? Os ramos vão para
  saídas separadas (dual split) ou somados? A referência Tank Pro tem os dois.
- Cena muda **enable + parâmetros** apenas (como no M1), ou também modelo e
  topologia? Começar pela primeira opção é mais seguro e mais próximo do M1.
- Meta de blocos: 16, 20 ou outro número? Isso só se fecha depois de medir a
  RAM/CPU do MainDSP do GP-180.
- Os três footswitches bastam para o mapa de gestos ou quer incluir também os
  botões do painel (PARA, BACK, GLOBAL etc.)?
