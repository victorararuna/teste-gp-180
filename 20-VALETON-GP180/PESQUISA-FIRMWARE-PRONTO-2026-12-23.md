# GP-180 — pesquisa profunda por firmware pronto e projetos relacionados

**Data:** 23/12/2026  
**Pergunta:** existe firmware customizado já pronto/instalável para a GP-180?

## Resposta curta

**Sim — foram encontradas duas famílias de firmware customizado pronto para a
GP-180, ambas experimentais e ainda sem validação completa em hardware GP-180:**

1. **Valeton Matrix R18 (Simonas)** — firmware fechado, distribuído como binário e
   acompanhado de Suite própria (Web/Android). Adiciona tipos de bloco universais,
   efeitos duplicados e efeitos novos (OC2, 2bandComp, Bass Synth, MiniMoog,
   Stereo Balance). É o mais “produto pronto”: tem página, downloads e até um
   patcher anterior.
2. **VFX firmware alpha2 (ricardojlrufino)** — firmware baseado no stock 1.1.1 que
   adiciona suporte a **efeitos programáveis VFX**, instaláveis sem regravar o
   firmware. É o mais interessante para nós: existe uma especificação aberta,
   SDK em Python/Zig, emulador e um extrator dos 160 efeitos de fábrica.

**Nenhum dos dois deve ser gravado sem backup e recuperação testada.** Os dois
avisam que podem travar/“brickar” o pedal. A validação que fiz aqui foi offline:
hash, tabela HTFW, compressão, CRC global e CRC das sete regiões.

## 1. Verificação dos arquivos que baixei

Clones/downloads em `work/gp180/simonas/` e `work/gp180/vfx/`. Nenhum foi
executado nem enviado ao pedal. Todos foram abertos com o `htfw_repack.py` do
projeto (LZO1X via DLL do Suite e CRC-16/MODBUS).

| Imagem | Arquivo (B) | SHA-256 | Modelo / versão no header | Payload | Regiões alteradas |
|---|---:|---|---|---:|---|
| GP-180 stock v1.1.1 (referência local) | — | — | GP-180 / V1.1.1 | 8.131.192 | — |
| **GP-180 Matrix R18** (`GP180_V1.1.1_Matrix.bin`) | 4.487.041 | `2c67faee38c17b2e82dd85b196221f4dd9e6e4fd64567d1dfd32dffdeaff2deb` | GP-180 / V1.1.1 | 8.727.984 | **b +584 B; d +596.208 B**; c/e/f/g/h com os mesmos CRCs do stock |
| **GP-180 VFX alpha2** (`GP-180_V1.1.1_vfx_v0.1.0-alpha2.bin`) | 5.027.399 | `8dee41164726168220b1f8171a79b1e1351b8966b97708b5d655ab1565a218e1` | GP-180 / V1.1.1 | 8.136.388 | **só b +5.196 B**; c/d/e/f/g/h com os mesmos CRCs do stock |

Para as duas: **CRC global OK e 7/7 CRC de seção OK**. Isso prova apenas que o
container está íntegro e bem formado — **não** que inicializa, que o relógio/
energia estão certos ou que o áudio funciona no GP-180.

Os tamanhos de `b` e `d` acima foram medidos localmente. No VFX, os dois
segmentos de carga do app continuam com os mesmos comprimentos do stock; no
R18 o segmento de SDRAM cresce 583 B. Ou seja, **o VFX é uma alteração pequena
do app principal — 5.196 B na região `b`, sem tocar no DSP (`d`) — e o R18 mexe
tanto no app quanto no DSP.**

## 2. Valeton Matrix R18 — Simonas

Página: <https://simonas.uk/valeton>. O autor é o mesmo da thread
<https://thegearforum.com/threads/custom-firmware-for-gp-150-and-gp-180.12050/>,
de setembro de 2026; a página está ativa em dezembro e já está no R18.

### O que oferece

- Tipos de bloco selecionáveis (ex.: usar DST/PRE em outros slots); “blocos
  universais”, efeitos duplicados, até onde os limites de DSP/RAM permitem.
- Efeitos novos: **OC2**, **2bandComp**, **Bass Synth**, **MiniMoog MIDI Synth**
  (47 controles no app, 15 no pedal) e **Stereo Balance** no Volume.
- `AMP`, `CAB`, `N–S` e `VOL` continuam restritos às posições originais; esses
  slots podem receber outros tipos permitidos.
- Necessita a **Matrix Suite** (Web Suite de 118.100 B que funciona por BLE, ou
  APK ARM64 de 277 MB). Presets Matrix não são compatíveis com o stock nem com
  versões anteriores do mod.
- Página avisa de um bug conhecido: salvar presets stock pelo Suite pode falhar;
  salvar no pedal e recarregar no Suite antes de salvar remoto.

### Validação

A página diz, literalmente: “GP-150 has received user hardware testing; **GP-180
passed offline tests and still needs full hardware validation**.”

Há ainda o **GP-180 Firmware Patcher** anterior (RC1/“PARA”), que só libera
blocos universais em WAH e AMP. A página diz “Tested on a physical GP-180. Works
as intended”, mas o `README.txt` dentro do ZIP baixado diz que “GP-180 RC1 ...
has not been booted on a physical GP-180”. É uma contradição documental; o
patcher é uma alternativa mais conservadora, porém não há como tratar o teste
em hardware como confirmado sem relato externo.

### Limitações para nós

- **Não há código-fonte público** no site; é um binário fechado. Não há licença
  explícita. Não é possível revisar o código nem portar as mudanças legalmente
  sem autorização.
- O R18 GP-180 tem apenas teste offline até onde a página informa.
- Ajuda como **firmware pronto** (se o usuário aceitar o risco), mas não ensina
  diretamente como construir um firmware aberto; o que podemos aprender vem da
  análise do delta binário.

## 3. VFX firmware alpha2 — ricardojlrufino

- Repositório de distribuição: <https://github.com/ricardojlrufino/vfx-firmware>
  (só README na árvore; binários nos Releases).
- Release: `v0.1.0-alpha.2`, 07/12/2026. Assets:
  - `GP-180_V1.1.1_vfx_v0.1.0-alpha2.bin` (5.027.399 B, SHA-256 `8dee…18e1`, o
    que baixei e validei);
  - `GP-150_V1.1.1_vfx_v0.1.0-alpha2.bin`.
- Notas da release: expande o armazenamento de flash para **100 slots NAM**,
  permite **mais de um slot para efeitos VFX** e corrige erro ao selecionar um
  slot VFX no bloco NS/SnapTone.
- Instalação aconselhada pelo release: **Valeton Suite**, após manter o
  firmware oficial. O README geral é só aviso de risco.

### Ecossistema VFX (é o mais importante)

| Peça | URL | Licença | Estado |
|---|---|---|---|
| Especificação VFX | <https://github.com/ricardojlrufino/vfx-guitar-plugin-spec> | MIT | alpha; diz que o firmware GP-150/GP-180 V1.1.1 “fully compatible” com a versão atual |
| SDK de efeitos | <https://github.com/ricardojlrufino/tonefx-vfx-effects-sdk> | MIT | Python/Zig; compila, testa em emulador, mede custo e instala `.vfx` por USB-MIDI |
| Extrator de efeitos de fábrica | <https://github.com/ricardojlrufino/vfx-firmware-effects-extractor> | GPL-3.0-or-later | extrai 160 efeitos da V1.1.1 (GP-150/GP-180) para `.vfx`; instalar os extraídos não foi testado |
| `tonefx-vfx-studio` / `fx-studio` | <https://github.com/ricardojlrufino/tonefx-vfx-studio> | sem licença | repositório **vazio**; `fx-studio` não é público. Não conte com GUI pronta. |
| Marketplace | <https://tonefx-hub.com/> | — | página existe; conteúdo carrega por JS (não avaliado a fundo) |

### O que o VFX permite criar

- Efeito em C nativo, com até 15 parâmetros, em até 9 blocos: PRE, WAH, DST,
  AMP, NR, EQ, MOD, DLY, RVB. **NS, CAB e VOL** não são extensíveis.
- Processamento estéreo em blocos de 64 frames a 48 kHz; estado e buffers no
  espaço fornecido pelo alvo. Custo declarado de 1 a 100 (limite do preset 100).
- Container de até 32.000 B; um slot simples tem 7.980 B; pode ocupar vários
  slots. O SDK compila com Zig para `thumb-freestanding-eabihf` (Cortex-M7 com
  FPv5) e tem emulador próprio.
- No GP-180, `target.json` lista todos os blocos com `proof: "build"` e nenhum
  com `proof: "device"`. (O README do alvo diz que o nível `gp150` é
  build+emulador; as provas em pedal citadas são só da GP-150.) Portanto
  **não há prova de hardware GP-180 neste projeto**.
- O README do SDK diz que foi desenvolvido/testado em Linux e que Windows/macOS
  não estão verificados. A instalação usa MIDI do sistema; no Windows isso é
  uma incógnita prática.
- O extrator dos 160 efeitos de fábrica gera 233 “slots” somados, acima dos 150
  disponíveis, e um efeito excede o limite de 32.000 B; não cabem todos. Nem a
  instalação desses `.vfx` extraídos foi testada.

### Riscos

- Repositório do firmware sem licença declarada e **sem fonte público**; SDK,
  spec e extrator são abertos, mas o binário do firmware não é construível a
  partir deles.
- O próprio autor classifica como alpha e alerta que o pedal pode travar,
  inclusive no boot.
- O release `alpha2` altera a geometria de armazenamento para “100 NAM slots” —
  mexer em geometria de flash pode reformatar/era user data; não há aqui um
  backup completo de NAM/IR documentado. Back up ao menos os 200 presets com o
  VLTN antes de considerar.
- O `vfx-firmware-GP5_50` do mesmo autor documenta, em menos de um mês, bugs de
  VFX que só apareceram no pedal (inclusive congelamento ao sobrescrever efeito);
  isso é um alerta realista para GP-180, cuja prova é apenas build/emulador.

## 4. Outros resultados da busca

- **`kolelan/gp-180`** — <https://github.com/kolelan/gp-180>: guia russo da
  GP-180 (V1.0.0), **CC0 1.0**, com manual traduzido, ~580 arquivos de
  documentação de módulos/efeitos, IR acústicos, NAM/SnapTone, receitas e presets
  para mandolim/guitarra acústica. **Não contém firmware**; é útil como
  documentação de uso, catálogo de modelos e fonte de presets/QA.
- **`andripermanahadi41-glitch/gp180`** — aparente fork/reuso do GP-200 Studio
  renomeado para GP180, em trabalho interrompido: o `GP180_PORTING_NOTES.md` diz
  `PROTOCOL_VERIFIED = False`, `.prst` ainda é o de 1.224 B do GP-200, IDs SysEx
  do GP-200, catálogo extraído do Suite mas não instalado. **Não é firmware e
  não é uma base confiável de protocolo.** Tem `gp180_suite/module_data.json`,
  mas isso já está coberto pelo `Valeton-GP180-Rev-Eng`/VLTN.
- **`andripermanahadi41-glitch/gp-180-tone-pro` e `lab-gp180`** — apps
  Android de edição/gerador de tons; sem firmware pronto; pouco relevantes.
- **`biancacchino/gp180-presets`** — repositório **vazio**.
- **`OpenGP5`**, **`frost-gp5`**, **`gp100-mods`**, patchers de GP-200 e vários
  editores encontrados: são de outras gerações (GP-5/GP-100/GP-200) e **não
  suportam GP-180**. Servem só como referência de métodos.
- O `gp150-htfw`, `OpenGP150`, `VLTN-Tone-Studio`, `GP200 Studio` e
  `Valeton-GP180-Rev-Eng` já analisados não mudaram o quadro: continuam sem
  suporte a firmware GP-180 (VLTN/GP200 apenas editam dados).

### Cobertura da busca (para calibrar o “não achei”)

Consultei a API do GitHub (busca de repositórios, código e README; releases,
tags, issues, forks e histórico), Brave Search em inglês/chinês, a thread do
The Gear Forum, a página da Simonas e o site do ToneFX; tentei também GitLab
(0 resultados), Codeberg (bloqueado por rate limit), Gitee (erro TLS) e Reddit
(HTTP 403 via API). As buscas no GitHub por `GP-180`/`GP180`/`Valeton Matrix`/
`VFX`/`RT1046` não revelaram outro firmware para GP-180 além dos dois acima.

## 5. O que isso muda na prática

- **Já existe caminho de firmware pronto**, ao contrário do que o relatório
  anterior dizia. Os melhores candidatos são Matrix R18 (mais recursos de
  pronto) e VFX alpha2 (mais aberto e alinhado a criar nossos próprios efeitos).
- **O caminho mais poderoso para nós é VFX:** partir do firmware oficial 1.1.1,
  aplicar o alpha2 (quando houver recuperação), e então usar o SDK para
  desenvolver/instalar efeitos com nossa marca sem substituir o firmware
  inteiro. Antes disso, podemos compilar exemplos e rodar no emulador, extrair
  os 160 efeitos de fábrica e estudar a spec — tudo offline.
- **Matrix R18 pode servir como atalho de funcionalidade:** se o objetivo for
  ter mais módulos/efeitos prontos (OC2, synth, etc.), R18 entrega isso agora;
  mas é opaco, requer Suite própria e tem menos validação em hardware.
- **Ainda falta recuperação.** Os dois projetos pressupõem que você consiga
  voltar ao stock. O bootloader/modo de recuperação do GP-180 não está
  documentado nos nossos materiais. Isso continua sendo o gate antes de
  qualquer flash.

## 6. Próximos passos offline recomendados

1. Baixar (se ainda não) os assets e conferir os SHA-256 acima.
2. Instalar o SDK em ambiente Python/Zig e rodar `vfx-sdk new/test` com um efeito
   mínimo; ver se o emulador do alvo `gp150` aceita o GP-180 como `build`.
3. Rodar o extrator de efeitos no `GP-180 Firmware V1.1.1.bin` oficial e
   inspecionar alguns `.vfx` (só leitura); ver o que exatamente ele extrai.
4. Inspecionar o delta do VFX alpha2 contra o stock: a região `b` ganhou 5.196
   B, sem alterar `d`. Localizar o código anexado e os pontos de hook pode nos
   ensinar como implementar o nosso próprio loader sem usar firmware de
   terceiro.
5. Na linha Matrix, comparar b/d e mapear onde entraram os efeitos novos; serve
   como referência para a nossa integração de DSP, mas não há fonte/licença.
6. Só depois: confirmar recuperação do GP-180, backup de presets e ensaio
   controlado do firmware escolhido.

## 7. Fontes

- Simonas / Valeton Matrix R18: <https://simonas.uk/valeton>
- Thread: <https://thegearforum.com/threads/custom-firmware-for-gp-150-and-gp-180.12050/>
- VFX firmware: <https://github.com/ricardojlrufino/vfx-firmware/releases>
- VFX spec: <https://github.com/ricardojlrufino/vfx-guitar-plugin-spec>
- VFX SDK: <https://github.com/ricardojlrufino/tonefx-vfx-effects-sdk>
- Extrator de efeitos de fábrica: <https://github.com/ricardojlrufino/vfx-firmware-effects-extractor>
- Guia russo da GP-180 (CC0): <https://github.com/kolelan/gp-180>
- GP180 Studio WIP: <https://github.com/andripermanahadi41-glitch/gp180>
