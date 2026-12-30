# SINAN · tuberculose (`sinan_tuberculose`)

## Em uma frase

Notificações de tuberculose do Sistema de Informação de Agravos de Notificação (SINAN),
com diagnóstico, exames e situação de encerramento, que o DATASUS publica em um arquivo
nacional por ano: 2001 a 2019 no diretório final e 2020 a 2025 no preliminar
(listagem de 2026-09-22).

## O que um registro representa

- Uma linha é uma notificação: os campos da notificação individual seguem o Dicionário
  Notificação Individual v5, e os do agravo seguem o Dicionário de Dados de Tuberculose
  (`DICI_DADOS_NET_Tuberculose_23_07_2020.pdf`, campos 31 a 66).
- A transferência abre uma nova notificação: "todo paciente transferido deve ser
  notificado pela unidade que o recebe", com tipo de entrada 5 (`tratamento`), e a
  unidade de origem encerra o caso com `situa_ence` 5 (Manual de Recomendações para o
  Controle da Tuberculose no Brasil, 2ª ed., 2019, pp. 333 e 336). As duas notificações
  devem depois ser vinculadas pelo primeiro nível informatizado. A rotina de vinculação
  mantém "em um único registro" os dados de notificação/investigação da unidade de
  origem e os de acompanhamento da unidade que conclui o tratamento (p. 336); o manual
  recomenda fazê-la depois de concluído o tratamento (p. 337).
- A notificação é acompanhada no tempo, e o arquivo guarda as duas partes na mesma linha.
  A ficha de notificação/investigação vai até o campo 47: as instruções de preenchimento
  (`Tuberculose_v5_instr.pdf`) terminam nele. Os campos 48 a 66 são da Tela de
  Acompanhamento de Tuberculose (`Tuberculose_Acomp_v5.pdf`, Sinan NET, 09/01/2014), que
  o dicionário põe na seção "Acompanhamento" (p. 9 em diante) e para a qual manda
  observar "as regras de utilização do Boletim de Acompanhamento de Tuberculose" (p. 1).
  No arquivo público são `sg_uf_at`, `id_munic_a`, `dt_noti_at`, `sg_uf_2`, `id_munic_2`,
  `bacilosc_1` a `bacilosc_6`, `bac_apos_6`, `tratsup_at`, `nu_comu_ex`, `situa_ence`,
  `transf`, `uf_transf`, `mun_transf` e `dt_encerra`, e, da versão 4.0, `dt_mudanca`,
  `situa_9_m` e `situa_12_m`; a descrição de cada um, fora `dt_encerra`, começa por
  "Campo de acompanhamento do caso".
- O código do agravo é `A169` na maioria das linhas; em `TUBEBR20` 1.513 das 86.160
  linhas trazem `A16.` (contagem de 2026-09-22).

## Datas e geografia

- O ano do arquivo segue o diagnóstico: em `TUBEBR20`, `DT_DIAG` cai em 2020 nas 86.160
  linhas, enquanto `NU_ANO` (ano da notificação) é 2020 em 82.778 e vai até 2026 nas
  demais. Nenhum documento oficial afirma a regra; é observação dos arquivos. O mesmo vale
  para `TUBEBR01` (`DT_DIAG` em 2001 nas 87.265 linhas;
  `evidence/2026-09-22-tubebr01/README.md`) e para `TUBEBR25` (`DT_DIAG` em 2025
  nas 112.482 linhas; `evidence/2026-09-12-sinan-e-dispensacao.md`).
- `SG_UF_NOT`/`ID_MUNICIP` descrevem onde se notificou; `SG_UF`/`ID_MN_RESI`, a residência;
  `SG_UF_AT`/`ID_MUNIC_A`, a unidade de acompanhamento atual.

## Cobertura e modalidade

- `FINAIS`: `TUBEBR01` a `TUBEBR19`; `PRELIM`: `TUBEBR20` a `TUBEBR25`. Um ano está em um
  só diretório, e `_source_release` diz qual.
- O ano do arquivo é o ano de `DT_DIAG`: medido em 2026-09-22 em todos os registros de
  `TUBEBR01` (87.265), `TUBEBR20` (86.160) e `TUBEBR25` (112.482), com os SHA-256
  `bd9071632d7e…`, `9ecf487348b6…` e `b5aa111e8dcd…`. Nenhum documento oficial o afirma, e
  os outros anos não foram medidos.
- Dois leiautes: 2001–2018 têm 97 campos e 2019–2025 têm 94. Os três a mais
  (`EXTRAPUL_O`, `AGRAVOUTDE`, `OUTRAS_DES`) são texto livre e entram no lake como vêm.

## Armadilhas

- Os campos de acompanhamento não são da data da notificação. Baciloscopias do 1º ao 6º
  mês, tratamento diretamente observado, contatos examinados, situação de encerramento e
  transferência são preenchidos ao longo do tratamento, e o arquivo traz o valor que o
  caso tinha quando foi gerado. O Guia de Vigilância em Saúde (7ª ed., 2026, p. 1290)
  recomenda usar "mensalmente" o Boletim de Acompanhamento gerado pelo Sinan: ele vai às
  unidades de saúde, volta preenchido e é inserido no sistema, com resultados de exames,
  tipo de tratamento, uso de terapia antirretroviral, avaliação de contatos e situação
  de encerramento. Por isso campos da ficha também mudam depois da notificação: os
  exames registrados como "em andamento" são atualizados pelo boletim (mesma página), a
  cultura (`cultura_es`) pode vir de amostra "para diagnóstico ou acompanhamento"
  (instruções, item 43), e `hiv` e `cultura_es` com 3 (em andamento) passam a 4 (não
  realizado) quando a situação de encerramento é preenchida (dicionário, pp. 6–8). Quem
  modela um desfecho a partir da notificação não deve tratar esses campos como conhecidos
  no diagnóstico.
- O arquivo mistura campos de duas versões da ficha. A última grande atualização foi a
  do Sinan NET 5.0, em 2015 (Rocha et al., 2020): entraram populações especiais, drogas
  ilícitas e tabagismo, benefício de transferência de renda, antirretroviral, teste
  molecular e teste de sensibilidade, o tipo de entrada "pós-óbito" e os encerramentos
  "mudança de esquema", "falência" e "abandono primário"; saíram institucionalizado, teste
  tuberculínico, baciloscopia e cultura de outro material, drogas do esquema e indicação
  de tratamento supervisionado. Os campos que saíram seguem como colunas, descritos pelo
  dicionário do Sinan NET 4.0. Os rótulos de código deste dicionário são os da ficha
  atual: na versão 4.0 `situa_ence` ia de 1 a 7 (7 = TB multirresistente), as
  baciloscopias não tinham o 4 e o tipo de entrada não tinha o 6. Não foi medido em que
  anos cada lista vale.
- Dois campos que o dicionário de 2020 não lista vêm preenchidos no recorte de 3.000
  registros de `TUBEBR20`: `extrapu2_n` (79 registros, códigos de 1 a 10) e `trat_super`
  (2.768). Os outros campos da ficha anterior estão em branco nesse recorte e no de
  `TUBEBR19`.
- As drogas do esquema (`etambutol`, `estreptomi`, `pirazinami`, `etionamida`) não têm
  leitura segura: no dicionário 4.0 (pp. 7–8) o rótulo de cada linha não bate com o nome
  da coluna (a linha "Pirazinamida" traz `ETAMBUTOL`, "Etambutol" traz `PIRAZINAMI`,
  "Etionamida" traz `ESTREPTOMI` e "Estreptomicina" traz `ETIONAMIDA`). Só `rifampicin` e
  `isoniazida` batem.
- `situa_9_m` e `situa_12_m` têm listas de códigos próprias e diferentes entre si: 11 é
  falência na primeira e "continua em tratamento" na segunda. A primeira é o resultado do
  esquema de 6 meses; a segunda, o do esquema de 9 meses, só na forma meningoencefálica.
- Uma pessoa pode ter mais de uma linha, e nem toda repetição é erro (manual, pp.
  336–338). Recidiva e reingresso após abandono são tratamentos diferentes e ficam como
  registros separados. Notificações do mesmo tratamento em unidades diferentes ficam em
  duas linhas enquanto não são vinculadas: a de origem encerrada por transferência e a
  de destino com entrada por transferência. Pela regra do manual há ainda um caso em que
  as duas ficam: quando o paciente passa por um serviço de urgência numa intercorrência
  e segue em tratamento na unidade de origem, o serviço de urgência notifica com entrada
  e encerramento por transferência, e as fichas são marcadas "não listar", sem
  vinculação. A prática pode ser outra. Pelo relato da revisora (marcelaqs, vigilância
  epidemiológica municipal), dentro do mesmo município a pessoa consta uma só vez: a
  vigilância mantém uma ficha e a completa à mão com os dados da segunda, ou não digita
  a segunda; e a vigilância municipal não vê a ficha de outro município, de modo que a
  vinculação entre municípios cabe à Regional de Saúde. O manual prevê análise do
  relatório de duplicidade pelo município, pela regional e pelo estado (p. 336). Quantas
  linhas repetidas sobram no arquivo não foi medido, e o arquivo público não traz
  identificador para juntá-las; linhas com `tratamento` 5 ou `situa_ence` 5 pedem esse
  cuidado antes de serem contadas como casos.
- Os prazos de encerramento explicam por que os anos recentes vêm com `situa_ence` em
  branco: o manual recomenda encerrar em até nove meses os casos em esquema básico (de
  seis meses) e em até 15 meses os de tuberculose meningoencefálica (p. 334).
- Os casos encerrados como TB-DR (7), mudança de esquema (8) ou falência (9) continuam
  em outro sistema, o SITE-TB, que o omnisus não importa (manual, p. 340). No Sinan esses
  códigos são o fim do registro, não o desfecho do tratamento.
- Na população privada de liberdade, o município e a UF de residência registrados são
  os do presídio, "para fins de cálculos de indicadores" (manual, p. 338). Com
  `pop_liber` = 1, `id_mn_resi` não é onde a pessoa morava.
- `tpuninot` é o único campo do agravo sem descrição: nenhum documento lido o cita. Pela
  leitura da revisora (marcelaqs, da prática de vigilância epidemiológica), é o tipo da
  unidade notificante. No recorte de 3.000 registros de `TUBEBR20` vem preenchido em 229,
  com onze códigos distintos (7, 2, 5, 4, 36, 20, 50, 73, 1, 72 e 68). Os onze existem na
  tabela de tipo de estabelecimento do CNES (`TP_ESTAB.CNV`: 7 hospital especializado,
  2 centro de saúde/unidade básica, 5 hospital geral), o que é compatível com essa
  leitura mas não a prova: o arquivo público não traz o código da unidade para conferir
  registro a registro, e o campo fica sem rótulos.
- `tratsup_at` é um campo só para o tratamento inteiro, não um por mês: 1 (sim) diz que o
  tratamento diretamente observado foi feito "durante todo o tratamento", o que pede 24
  doses observadas na fase intensiva e 48 na de manutenção (dicionário, p. 19). O Guia de
  Vigilância em Saúde (7ª ed., pp. 1275–1276) dá a mesma contagem e a frequência: para a
  notificação no Sinan, conta como observado o tratamento com a tomada vista de
  preferência cinco vezes por semana, no mínimo três, inclusive por recursos digitais.
  O campo é de acompanhamento, e o valor só é definitivo com o caso encerrado.
- `TUBEBR01` (2001) veio migrado do Sinan Windows: `MIGRADO_W` = 1 em 87.211 das 87.265
  linhas, e 32 campos codificados trazem `0`, código que a página de cada um não lista
  (`CS_RACA` em 72.165 linhas). Os demais arquivos de 2002–2018 não foram medidos;
  deles só se sabe que têm o mesmo leiaute de 97 campos.
- `DOENCA_TRA` não é decodificado: o arquivo de definição do TabWin a marca "variável
  utilizada até versão Sinan 4.2" e no arquivo completo `TUBEBR20` ela traz 0 a 6
  (7 registros com 6).
- `POP_SAUDE` e `POP_IMIG` trazem `3` (304 e 51 linhas no recorte de 3.000 de
  `TUBEBR20`), código fora da lista 1, 2, 9 do dicionário (pp. 2–3).
- `SITUA_ENCE` tem dois caracteres no arquivo; 10 = Abandono Primário (pp. 19–20).
- `TUBEBR19` (2019) grava os códigos de um caractere alinhados à direita, com espaço à
  esquerda: `situa_ence` é `' 2'`, não `'2'`, em 92.504 dos 95.849 registros, e o mesmo
  vale para `cs_escol_n`, `tpuninot`, `id_pais`, `id_regiona`, `id_rg_resi`,
  `extrapu2_n` e `situa_9_m`. O lake guarda o código como publicado; o rótulo tira o
  espaço, mas um filtro por código não: em SQL, compare `trim(situa_ence)`. `TUBEBR17`,
  `TUBEBR18` e `TUBEBR20` não têm espaço à esquerda
  (`evidence/2026-11-29-sinan-codigos-alinhados/`, issue #146).
- `TUBEBR18` traz `situa_ence` `'03'` (150 registros) e `'04'` (66), ao lado de `'3'` e
  `'4'`. O dicionário só lista `'3'` e `'4'`, então os dois ficam sem rótulo; nenhum
  documento lido diz se `'03'` é o `'3'`.
- A idade (`nu_idade_n`) só é interpretada para o `TUBEBR20` preliminar auditado
  (`x-analytics.validated_sources`).

## Como usar

```python
import omnisus as sus

alvo = "ducklake:./data/raw/omnisus.ducklake"  # o padrão de Lake.local() e load()
print(sus.available_releases("sinan_tuberculose", refresh=True))  # ano -> final ou prelim
escopos = sus.available("sinan_tuberculose", years=[2020])
relatorio = sus.import_dataset(
    "sinan_tuberculose", scopes=escopos, target=alvo, policy="skip_same", run_id="tb-2020"
)
```

Passo a passo com Chagas, hanseníase, tuberculose e dengue, análise e procedência:
[notebooks/sinan.py](https://github.com/raphaelfh/omnisus/blob/main/notebooks/sinan.py)
[![Open in molab](https://molab.marimo.io/molab-shield.svg)](https://molab.marimo.io/github/raphaelfh/omnisus/blob/main/notebooks/sinan.py).

## Fontes

- Dicionário de Dados – SINAN NET – Versão 5.0, Tuberculose
  (`DICI_DADOS_NET_Tuberculose_23_07_2020.pdf`), Ministério da Saúde:
  <https://portalsinan.saude.gov.br/images/documentos/Agravos/Tuberculose/DICI_DADOS_NET_Tuberculose_23_07_2020.pdf>
  — consultado em 2026-09-22; 328.708 bytes; SHA-256
  `0e0aac57f975343917552225cfd920c88f096f99cba46968c5bca6f46c291b08`. Registro:
  `sinan-0e0aac57f975`.
- Tuberculose: instruções para o preenchimento da ficha de notificação/investigação –
  Sinan NET 5.0 (`Tuberculose_v5_instr.pdf`), Ministério da Saúde:
  <https://portalsinan.saude.gov.br/images/documentos/Agravos/Tuberculose/Tuberculose_v5_instr.pdf>
  — consultado em 2026-12-29; 286.103 bytes; SHA-256
  `55ac24f87b0dcc9b827a04784ca90d92c9d7361eb87ac451f8ca8fdc4beb9dde`. Registro:
  `sinan-55ac24f87b0d`.
- Dicionário de Dados – SINAN NET – Versão 4.0, Tuberculose, Ministério da Saúde
  (GT-Sinan), PDF gerado em 14/10/2010; cópia hospedada pelo NEPAS da UFSC:
  <https://nepas.ufsc.br/files/2012/09/DICION%C3%81RIO-DE-DADOS-%E2%80%93-SINAN-NET-%E2%80%93-VERS%C3%83O-4-.-0.pdf>
  — consultado em 2026-12-29; 292.311 bytes; SHA-256
  `24c47f8e502510ef57461d772be6f1a01532ef0180c39b610648efbb9c4831a3`. Registro:
  `sinan-24c47f8e5025`.
- Rocha MS, Bartholomay P, Cavalcante MV, Medeiros FC, Codenotti SB, Pelissari DM, et al.
  Sistema de Informação de Agravos de Notificação (Sinan): principais características da
  notificação e da análise de dados relacionada à tuberculose. Epidemiol Serv Saude.
  2020;29(1):e2019017. <https://doi.org/10.5123/S1679-49742020000100009>
- Manual de Recomendações para o Controle da Tuberculose no Brasil, 2ª edição
  atualizada, Ministério da Saúde, 2019, capítulo 10.2 (O Sinan), pp. 332–339, e 10.3.2,
  p. 340:
  <https://www.gov.br/saude/pt-br/centrais-de-conteudo/publicacoes/svsa/tuberculose/manual-de-recomendacoes-e-controle-da-tuberculose-no-brasil-2a-ed.pdf>
  — consultado em 2026-12-29; 3.759.027 bytes; SHA-256
  `7578aba6cdd520237144bf1686c56ca4a887e62bc38b66f42e8827d28a2feeab`. Registro:
  `sinan-7578aba6cdd5`.
- Guia de Vigilância em Saúde, 7ª edição, Ministério da Saúde, 2026
  (`guia_vigilancia_saude_7ed.pdf`), capítulo Tuberculose, "Tratamento diretamente observado"
  (pp. 1275–1276) e "Acompanhamento e encerramento dos casos" (p. 1290):
  <https://bvsms.saude.gov.br/bvs/publicacoes/guia_vigilancia_saude_7ed.pdf>
  — consultado em 2026-12-29; 18.594.532 bytes; SHA-256
  `532fc0e9867de8d6db57561361be0cf8a74f4172fca0c02c4722f48a8f28f55f`. Registro:
  `sinan-532fc0e9867d`.
- Tela de Acompanhamento de Tuberculose, Sinan NET, 09/01/2014
  (`Tuberculose_Acomp_v5.pdf`), Ministério da Saúde:
  <https://portalsinan.saude.gov.br/images/documentos/Agravos/Tuberculose/Tuberculose_Acomp_v5.pdf>
  — consultado em 2026-12-29; 11.927 bytes; SHA-256
  `b0e9d0ef283bb9525b5192eeca76ad611947d315929f383005a27769bec1867b`. Registro:
  `sinan-b0e9d0ef283b`.
- Dicionário de Dados – SINAN NET – Versão 5.0, Notificação Individual:
  <https://portalsinan.saude.gov.br/images/documentos/Agravos/NINDIV/DIC_DADOS_Notificacao_Individual_v5.pdf>
  — SHA-256 `b3e0561c7a2d0a83d717286e07d01ca75b0d4499a38d3b3ba2b602a4fc983004`.
- `TAB_SINANNET.zip`, `TuberculNET5_0.def`:
  <ftp://ftp.datasus.gov.br/dissemin/publicos/SINAN/AUXILIAR/TAB_SINANNET.zip> — SHA-256
  `cad66ee387810de6f7b00560d8e827f2970d016cf363787523691d4f5454c8be`.
- [Bases e argumentos](../datasets.md#sinan), página gerada do registro da biblioteca.
