# SIM · óbitos (`sim_obitos`)

## Em uma frase

Declarações de Óbito do Sistema de Informações sobre Mortalidade (SIM), com estrutura
documentada pela Coordenação-Geral de Informações e Análise Epidemiológicas da
Secretaria de Vigilância em Saúde do Ministério da Saúde e arquivos publicados pelo
DATASUS, um por UF e ano.

## O que um registro representa

- O dicionário da biblioteca descreve a base como declarações de óbito
  (`src/omnisus/data/dicionarios/sim_obitos.yaml`, `title`). Nenhum dos 868 arquivos
  `DO<UF><ano>` do servidor, de 1996 a 2026, traz `numerodo`, o número da DO: os cabeçalhos
  foram lidos em 18/11/2026 (`evidence/2026-11-18-sim-colunas-do/`). O dicionário não
  declara chave primária. `contador` está nos 868 arquivos; não foi conferido se identifica
  o mesmo registro de uma publicação para outra.
- `tipobito` separa óbito fetal (1) de não fetal (2) e é campo obrigatório
  (Estrutura do SIM 2025, p. 1).
- O documento define óbito fetal como a morte antes da expulsão ou extração completa
  do corpo da mãe, independentemente da duração da gravidez
  (Estrutura do SIM 2025, p. 1).
- `causabas` é a causa básica da DO, com 4 caracteres (Estrutura do SIM 2025, p. 5).
- O dicionário liga `causabas` à tabela CID-10 (`aux_cid10`, código sem ponto, como o
  arquivo grava; todos os códigos do exemplo de 2023 resolvem)
  (`src/omnisus/data/dicionarios/sim_obitos.yaml`), e o
  diretório final é `/dissemin/publicos/SIM/CID10/DORES`
  ([Bases e argumentos](../datasets.md#onde-fica-no-servidor)).
- As linhas A a D e a Parte II guardam os CIDs informados em cada linha da DO
  (Estrutura do SIM 2025, p. 4–5).
- A importação grava as colunas do arquivo com nomes em minúsculas e acrescenta
  `ano`, `uf` e `_source_release` a cada linha
  (`src/omnisus/sources/datasus_ftp/staging.py`, `dbc_bytes_to_parquet`).

## Datas e geografia

- `dtobito` é a data em que ocorreu o óbito, no formato ddmmaaaa, e é campo
  obrigatório (Estrutura do SIM 2025, p. 1).
- Em óbito fetal, a data de nascimento (`dtnasc`) e a data do óbito devem ser iguais
  (Estrutura do SIM 2025, p. 1).
- `dtatestado` é a data em que o atestado foi assinado (Estrutura do SIM 2025, p. 5).
- `dtcadastro` é a data do cadastro do óbito, e `dtrecebim` a data do recebimento
  (Estrutura do SIM 2025, p. 6).
- `difdata` é a diferença entre a data do óbito e a data do recebimento original da DO
  (Estrutura do SIM 2025, p. 7).
- As colunas `ano` e `uf` vêm do nome do arquivo (`DOSP2024.dbc` → SP, 2024), não de
  `dtobito` (`tests/unit/sources/datasus_ftp/test_filenames_golden.py`;
  `src/omnisus/sources/datasus_ftp/staging.py`).
- Numa importação real de Roraima, nenhum registro de 2022 ou 2023 tinha ano de
  `dtobito` diferente do ano do arquivo
  (`evidence/2026-09-10-marimo-real/verification.json`, `quality`;
  `evidence/2026-09-10-notebook-dados-reais.md`, "Validações concluídas").
- `codmunres` é o município de residência, com 7 caracteres; em óbito fetal, vale o
  município de residência da mãe (Estrutura do SIM 2025, p. 3).
- `codmunocor` é o município onde ocorreu o óbito, com 8 caracteres
  (Estrutura do SIM 2025, p. 3).
- `lococor` diz o local de ocorrência: 1 = hospital, 2 = outros estabelecimentos de
  saúde, 3 = domicílio, 4 = via pública, 5 = outros, 6 = aldeia indígena,
  9 = ignorado (Estrutura do SIM 2025, p. 3).
- A importação não ajusta o comprimento dos códigos de município: o staging
  preserva os códigos publicados. Confira o comprimento antes de fazer junções.

## Cobertura e modalidade

Arquivos anuais por UF, de 1996 em diante, no diretório final
`/dissemin/publicos/SIM/CID10/DORES` e no preliminar
`/dissemin/publicos/SIM/PRELIM/DORES`; veja
[Bases e argumentos](../datasets.md#onde-fica-no-servidor).

Um ano pode estar em só um dos dois diretórios. Para saber qual:

```python
import omnisus as sus

publicados = sus.available_releases("sim_obitos", ufs=["RR"], refresh=True)
```

### Subconjuntos nacionais e a era CID-9

| Linha | Prefixo | Diretório | Cobertura |
| --- | --- | --- | --- |
| `sim_obitos_fetais` | `DOFET` | `SIM/CID10/DOFET` | 1996–2025, um arquivo nacional por ano (`DOFET23.dbc`) |
| `sim_obitos_externos` | `DOEXT` | `SIM/CID10/DOFET` | idem |
| `sim_obitos_infantis` | `DOINF` | `SIM/CID10/DOFET` | idem |
| `sim_obitos_maternos` | `DOMAT` | `SIM/CID10/DOFET` | idem |
| `sim_obitos_cid9` | `DOR` | `SIM/CID9/DORES` | 1979–1995, por UF, ano com dois dígitos (`DORRR79.DBC`) |

Os subconjuntos não leem `SIM/PRELIM/DOFET`: em 2026-09-22 o ano de 2025 estava nos dois
diretórios, com o mesmo tamanho e data, e a biblioteca recusa um escopo publicado duas
vezes; os arquivos preliminares de 2026 ficam de fora até o DATASUS remover a cópia.
`DOREXT` (2013–2025, no mesmo diretório; 2025 e 2026 no preliminar) fica de fora: nenhum
documento registrado diz o que é. No arquivo de 2021, os 411 registros do `DOREXT21` têm
`codmunres` começando por `90`, e a coluna `codpaisres` só existe nos `DOREXT`; 69 são de
causa externa, e nenhum deles está no `DOEXT21` (`evidence/2026-12-09-sim-dorext/`). A
hipótese é que sejam óbitos de residentes no exterior, de qualquer causa; nenhum documento
diz isso. Se for assim, quem soma os arquivos por UF, ou usa `sim_obitos_externos`, não
conta esses óbitos. Importar o
`DOREXT` é decisão em aberto (#309). `DORBR79`–`DORBR95` são o Brasil, não uma UF.

`sim_obitos_infantis`, `sim_obitos_maternos` e `sim_obitos_externos` usam os campos de
`sim_obitos`, copiados por `scripts/metadados/gerar_subconjuntos_sim.py`: os
registros do DOINF, DOMAT e DOEXT são registros do DO. Os três subconjuntos têm as
mesmas regras de idade, sexo e datas do `sim_obitos`, validadas no arquivo inteiro de 2023
de cada um: DOMAT23, DOINF23 e DOEXT23 (`evidence/2026-12-18-validacao-sim_obitos_maternos-domat23/`
e `evidence/2026-12-21-validacao-*`, #177). No DOINF23, as idades abaixo de um ano (minutos,
horas, dias e meses) dão 0 ano completo, como no `sim_obitos`. Em 11 anos de 1996 a 2024, os 7.999
residentes de RR com um único par no DORR (mesmas data e hora do óbito, nascimento, sexo e
causa básica) são iguais a ele, exceto `CONTADOR`, a numeração do arquivo.
Em 2010 e 2015 o subconjunto deixa vazios `CODBAIRES`, `CODBAIOCOR` e `NUDIASOBIN`, que o
DO preenche; nenhum campo traz um valor não vazio diferente
(`evidence/2026-09-23-sim-subconjuntos/`). O DOFET é outro registro e o CID-9 é
outra era: os dicionários deles partem do inventário físico do descritor DBF de uma fixture
real (`scripts/gen_dicionario.py`). Os rótulos de categoria vêm do CNV do TabWin quando o DEF
liga o campo e todo valor não branco da fixture é chave do mapa
(`sources/cnv/vinculos.json`); calendários, cadastros e faixas não são copiados. `sexo`
fica sem rótulo no DOFET: `SEXO.CNV` rotula só com as letras M, F e I. No CID-9 os mapas
vêm do pacote do TabWin da própria era, `SIM/CID9/TAB/OBITOS_CID9_TAB.zip`
(`sim-tab-bcac6e41514a`), cujo `OBITO.DEF` liga 22 campos, `sexo` incluído, a CNVs que
rotulam 0 como Ignorado, como o leiaute do Manual do Usuário do TAB (`MTAB16M.pdf`, pp. 80 a
84 do PDF). O `ESTCIV.CNV` do pacote do CID-10 dava a 5 o rótulo "U.Estável", que não
existe no leiaute de 1979 a 1995; ali, 5 é "Outro". Os vínculos vêm de linhas X do DEF
(issue `def-liga-por-linha-x` de `estcivil`).

No DOFET, `dtobito`, `dtatestado`, `dtinvestig`, `dtcadastro`, `dtrecebim`, `dtrecoriga`,
`dtcadinf` e `dtconcaso` são datas `ddMMyyyy`, como no DO. A Estrutura do SIM 2025 descreve
o registro da DO, que inclui o óbito fetal (`TIPOBITO` 1), e dá esse formato às oito; não
nomeia o arquivo DOFET, e a revisora leu o documento como válido para ele (issue
`formato-sem-documento` de cada campo, resolvida em 2026-12-10). Os 29 DOFET de 1996 a 2024
confirmam o formato (`evidence/2026-12-10-sim-dofet-datas/`): nenhum valor lê só como
`yyyyMMdd`, e só 468 `dtobito` de 1996 a 2000 e de 2003 guardam o ano ou o mês e o ano, sem
o dia (issue `data-sem-dia`). Os cinco registros da fixture de DOFET14 trazem
`dtrecorig` em `ddMMyyyy`, também observado no censo dos 29 arquivos. O tipo público
`string` é preservado nesta alteração de privacidade.

Onze colunas do DOFET não estão em nenhuma Estrutura do SIM: as do cartório (`codcart`,
`codmuncart`, `numregcart`, `dtregcart`) e `dtrecorig`, que os arquivos do DO por UF e os
subconjuntos também trouxeram de 2011 a 2013, e `medico` e as linhas `linhaa_o` a
`linhaii_o`, que só o DOFET traz, de 2014 em diante (`evidence/2026-11-18-sim-colunas-do/`).
O Dicionário de dados da tabela DO da SVS descreve as onze, e a Estrutura do SIM da CGIAE
com o ano inicial de cada campo descreve as cinco primeiras (issue
`fora-da-estrutura-do-sim`, resolvida). Nos 29 DOFET elas só têm valor de 2011 a 2014; de
`DOFET15` em diante vêm vazias (`evidence/2026-12-10-sim-dofet-datas/colunas.csv`).
`medico` é o nome do médico: `DOFET14` publica 31.403 valores (issue `nome-de-pessoa`).

Por privacidade, o omnisus exclui `CRM` e `MEDICO` dos arquivos do SIM antes de gravar
os registros no lake (#321). Os dicionários documentam as colunas do arquivo de origem.
A política `skip_same` recusa publicar de novo um escopo do parser anterior, mesmo
quando o SHA-256 do arquivo é igual. Uma importação com `replace` regrava apenas os
escopos solicitados e preserva os snapshots anteriores. Para trabalhar sem esses campos,
importe os escopos em um lake novo.

Doze colunas que o servidor publica só em alguns anos não estavam em nenhum dicionário do SIM,
embora o import já as carregasse como publicadas: as do cartório (`codcart`, `codmuncart`,
`numregcart`, `dtregcart`) e `dtrecorig`, de 2011 a 2013; `codbaires` e `codbaiocor`, até
2010; `crm`, de 2014 a 2018; `numerodn` (só no DO), `ufinform`, `tpassina` e `expdifdata`.
Elas passam a ser declaradas, com a descrição do Dicionário de dados da tabela DO da SVS e
da Estrutura do SIM da CGIAE com o ano inicial de cada campo; `tpassina` e `expdifdata` não
têm descrição em nenhum documento (issue `sem-descricao`). Cada uma tem a issue
`so-em-alguns-anos`, com os anos e o preenchimento medido
(`evidence/2026-12-10-sim-colunas-nao-declaradas/`).

`crm` é o número do médico atestante no CRM e o identifica: o `DOBR2014` o traz em
1.183.152 dos 1.227.039 registros (issue `identificador-de-pessoa`). O DOFET96 e o DOFET98
trazem ainda 23 colunas do leiaute de antes de 1996 (`areares`, `baires`, `codigo`,
`instrucao`, `tipoparto`, `tipoviol` e outras), únicos dos 1.011 arquivos a tê-las; o
dicionário do DOFET as declara com a descrição da Estrutura da CGIAE
(`evidence/2026-12-10-sim-dofet-leiaute-antigo/`). Nove têm tabela de códigos no documento,
que o dicionário não aplica (issue `tabela-nao-aplicada`).

No CID-9, as três datas seguem texto, sem formato de data. `dataobito` e `datareg` gravam 6
algarismos (`aammdd`, como `951210`), sem o século (issue `data-aammdd-sem-seculo`).
`datanasc` tem 8 algarismos em 911 dos 963 valores preenchidos de `DORRR95` e só os 4 do
ano em 52, como `1945` (issue `data-incompleta`). O Manual do Usuário do TAB
(`MTAB16M.pdf`, `SIM/CID9/DOCS`, registrado como `sim-163079b12443`) confirma: `DATAREG` e
`DATAOBITO` são `aammdd` e `DATANASC` é `aaaammdd` (p. 80 do PDF); quando não se sabe a data
inteira, o dia ou o mês faltante fica com zeros ou em branco (p. 86). O mesmo manual, nas
pp. 80 a 84, descreve campo a campo os arquivos de 1979 a 1995, e é a fonte das descrições de
`sim_obitos_cid9`; `contador`, `racacor` e `etnia` não estão nele. `racacor` e `etnia` estão no
arquivo de ajuda do CD-ROM de 1979 a 1998, `MORT98.HLP`, da mesma pasta (`sim-057f761988f5`),
campos 48 e 49. Ali `racacor` tem 1 amarela, 2 branca, 3 indígena, 4 parda e 5 preta: os
códigos não querem dizer a mesma cor que no `sim_obitos` (issue `codigos-diferem-do-cid10`).

## Armadilhas

- `idade` não está em anos: são 3 caracteres, o primeiro com a unidade e os dois
  seguintes com a quantidade (Estrutura do SIM 2025, p. 2).
- O documento lista as unidades 1 = minuto, 2 = hora, 3 = mês, 4 = ano e
  5 = idade maior que 100 anos, e 9 = ignorado (Estrutura do SIM 2025, p. 2).
- A unidade 3 é mês: o documento dá para ela a faixa "de 1 a menos de 12 meses
  completos", com quantidade de 01 a 11 (Estrutura do SIM 2025, p. 2). Em SIM Roraima
  2022, os 123 registros com unidade 3 tinham quantidade de 01 a 11
  (`evidence/2026-09-13-guia-pesquisador-validacao.md`, §4.3).
- Em óbito fetal, `idade` não deve ser preenchida (Estrutura do SIM 2025, p. 2).
- `sexo` usa M ou 1 = masculino, F ou 2 = feminino, e I, 0 ou 9 = ignorado
  (Estrutura do SIM 2025, p. 2).
- O contrato declara `sexo` como código textual, preservando letras e dígitos.
  O exemplo experimental antigo registra a divergência histórica de tipo lógico;
  a definição atual está no contrato público `describe_dataset()`.
- `causabas_o` guarda a causa básica informada antes da resseleção
  (Estrutura do SIM 2025, p. 6). Em outro campo, `altcausa` indica se houve correção
  ou alteração da causa do óbito após investigação (Estrutura do SIM 2025, p. 8).
- `tp_altera` traz códigos como "CausaBas em branco", "CausaBas com ausência do 4
  caractere" e "CausaBas inválida para o Sexo Feminino" (Estrutura do SIM 2025, p. 9).
- `codmunres` (residência) e `codmunocor` (ocorrência) respondem a perguntas
  diferentes e têm tamanhos declarados diferentes, 7 e 8 caracteres
  (Estrutura do SIM 2025, p. 3).
- A escolaridade do falecido aparece em mais de um campo: `esc` em anos de estudo
  (Estrutura do SIM 2025, p. 5), `esc2010` pelo nível da última série concluída
  (p. 2) e `escfalagr1` para o formulário a partir de 2010 (p. 7).
- `gestacao` é a faixa de semanas de gestação do formulário antigo
  (Estrutura do SIM 2025, p. 9); `semagestac` traz as semanas com dois algarismos
  (p. 4).
- `peso` é o peso ao nascer em gramas (Estrutura do SIM 2025, p. 4).
- `sim_obitos_maternos` (DOMAT) não traz os óbitos maternos associados a causas externas.
  Nesses óbitos a causa básica continua a causa externa, e o código O93 entra depois dela
  como marcador (Protocolos de codificações especiais em mortalidade, 2013, pp. 15 e 19 do
  PDF); nenhum DOMAT de 1996 a 2024 tem causa básica externa. Eles estão em `sim_obitos` e
  em `sim_obitos_externos`, com `causamat` preenchido por um código O93: 77 nos DOBR de
  2014, 2019 e 2023 e 29 no DOEXT21 (`evidence/2026-12-10-sim-causamat/`). O campo existe
  a partir de 2011 no DOMAT e não existe no DOBR2010. Os Protocolos dizem que a razão de
  mortalidade materna oficial não inclui esses óbitos (p. 19 do PDF).
- `horaobito` vem como quatro dígitos, HHMM, sem os dois-pontos (`0600`): o documento declara
  5 caracteres no padrão `00:00` (Estrutura do SIM 2025, p. 1), e os arquivos de Roraima de
  2022 e 2023 gravam 4 (`tests/unit/test_sim_descricoes.py`).
- `nudiasobco` é a diferença em dias entre a data do óbito e a data de conclusão da
  investigação (Estrutura do SIM 2025, p. 7), não da codificação.
- `tppos` vem como `S`, `N` ou em branco, as chaves do `INVESTIG.CNV`; o documento dá ao
  campo os códigos `1 – sim; 2 – não` (Estrutura do SIM 2025, p. 8), que os arquivos de 2022
  e 2023 não gravam (`tests/unit/test_sim_descricoes.py`).
- `codestab` vem com 7 dígitos; a edição de 2025 declara 8 caracteres (Estrutura do SIM 2025,
  p. 3) e a estrutura do arquivo de 2006 declara 7 (`Estrutura_SIM_Anterior.pdf`, p. 2).
- `fontes` tem 6 caracteres e é, no documento, um "combinado de caracteres conforme o
  preenchimento dos campos de fontes (FONTENTREV, FONTEAMBUL, FONTEPRONT, FONTESVO, FONTEIML,
  FONTEPROF)": `S` se preenchido, `X` se o campo estiver vazio (Estrutura do SIM 2025, p. 8).
  O documento não diz qual posição corresponde a qual campo.
- O documento é a edição atualizada em 07/2025 (Estrutura do SIM 2025, p. 1).
- O documento não descreve `numerodo` nem `contador`, que o dicionário da biblioteca
  declara (Estrutura do SIM 2025, p. 1–9;
  `src/omnisus/data/dicionarios/sim_obitos.yaml`).
- Os códigos ficam no lake como publicados: o dicionário decodifica rótulos, datas e
  idade na exibição, não na importação (`src/omnisus/transforms/dictionaries.py`,
  docstring do módulo; `src/omnisus/sources/datasus_ftp/staging.py`, que não
  decodifica).

### Em aberto

- Se os arquivos `DORES` trazem óbitos fetais: o documento define os dois valores de
  `tipobito` (p. 1), mas na importação real de Roraima 2022–2023 nenhum dos 6 557
  registros era fetal (`evidence/2026-09-10-marimo-real/verification.json`,
  `filter_2022_non_fetal` e `empty_fetal_selection`). Não conte óbitos fetais com esta
  base sem conferir `tipobito` nos seus dados.
- A edição de 07/2025 diverge das unidades dos documentos anterior e DOM. O DOM
  confirma 0 = minutos, 1 = horas, 2 = dias e 3 = meses. O documento anterior
  distingue `000` ignorado e `400` menor de um ano sem subunidade. Há 91 valores
  `100`/`200` no snapshot fora dos mínimos documentais; a projeção aceita zero
  anos completos nesses escopos e registra essa decisão, conforme a auditoria abaixo.
- Se a edição de 07/2025 vale para arquivos de anos anteriores: o exemplo auditado do
  campo `sexo` deixa aberta a confirmação de uma referência aplicável a 2023
  (`docs/dicionario/exemplos/sim_obitos.sexo.json`, questão `edition-applicability`).
- Se um arquivo `DOUFAAAA` reúne óbitos de residentes na UF ou óbitos ocorridos na UF:
  o documento não explica o diretório `DORES`. Compare o prefixo de `codmunres` e de
  `codmunocor` com a UF do arquivo; a consulta `residencia_e_ocorrencia` do notebook faz
  isso.
- O comprimento do código de município nos dados: o documento declara 7 e 8
  caracteres (p. 3); os arquivos gravam 6, e o dicionário liga esses campos a
  `aux_municipios.codigo_6` ([vocabulários](vocabularios.md)). Confira nos seus dados
  antes de juntar com a população do IBGE.

## Como usar

```python
import omnisus as sus

alvo = "ducklake:./data/raw/omnisus.ducklake"  # o padrão de Lake.local() e load()
escopos = sus.available("sim_obitos", years=[2022], ufs=["RR"], refresh=True)
relatorio = sus.import_dataset(
    "sim_obitos", scopes=escopos, target=alvo, policy="skip_same", run_id="sim-rr-2022"
)
with sus.LakeReader(alvo) as leitor:
    print(leitor.connect().sql("SELECT ano, count(*) AS obitos FROM lake.sim_obitos GROUP BY ano").pl())
```

Passo a passo com análise e procedência:
[notebooks/sim_obitos.py](https://github.com/raphaelfh/omnisus/blob/main/notebooks/sim_obitos.py)
[![Open in molab](https://molab.marimo.io/molab-shield.svg)](https://molab.marimo.io/github/raphaelfh/omnisus/blob/main/notebooks/sim_obitos.py).

## Fontes

- Estrutura do SIM (`Estrutura_do_SIM_2025.pdf`), CGIAE/DASNT/SVS/MS, arquivo
  atualizado em 07/2025:
  <ftp://ftp.datasus.gov.br/dissemin/publicos/SIM/CID10/DOCS/Estrutura_do_SIM_2025.pdf>
  — consultado em 2026-09-10; SHA-256
  `b4195ac8e0f825a794cb487df93db41601a2f430a708172f494f1251b55eeeb1`, conferido de novo
  em 2026-09-13. Registro: `src/omnisus/data/dicionarios/sources/registry.json`.
- [Bases e argumentos](../datasets.md#sim), página gerada do registro da biblioteca.
- Exemplo auditado do campo `sexo`, com as questões abertas citadas acima:
  [sim_obitos.sexo.json](../dicionario/exemplos/sim_obitos.sexo.json).

## Detalhes técnicos

### Linha de comando

```bash
omnisus inventory sim_obitos --refresh
omnisus import sim_obitos --plan inventory --years 2020-2024 --ufs RR
```

As importações acrescentam linhas a `lake.sim_obitos`. Ao terminar, a importação
devolve um `ImportReport`; o estado de uma transação interrompida aparece em
`ImportAbortedError`. Veja
[resultados e transações](../guides/inventory.md#transactions-and-interrupted-imports).

### Dicionário

As definições de campo, os metadados de chave estrangeira e as regras de decodificação
ficam em `src/omnisus/data/dicionarios/sim_obitos.yaml`. A ingestão preserva os valores e tipos do DBF, normaliza nomes de colunas e
acrescenta as partições e a modalidade de origem. O YAML descreve campos e
apresentação; ele não comanda coerções na ingestão. Colunas não listadas no YAML
também são preservadas. A validação do dicionário, sozinha, não
certifica todos os registros recebidos.

### Dados preliminares

O DATASUS também publica `sim_obitos` em `/dissemin/publicos/SIM/PRELIM/DORES`, ao
lado do diretório final. Um ano pode estar disponível apenas em um dos dois;
`available_releases()` (em [Cobertura e modalidade](#cobertura-e-modalidade)) mostra
qual.

Cada linha carrega `_source_release` (`final` ou `prelim`), então um ano preliminar
convive na mesma tabela com anos finais sem se confundir com eles. Quando o DATASUS
republica um ano preliminar como final:

```python
with sus.LakeReader() as leitor:
    movidos = sus.outdated("sim_obitos", lake=leitor)
sus.import_dataset("sim_obitos", scopes=movidos,
                   policy="replace", run_id="sim-final-2026")
```

### Auditoria do contrato analítico (2026-09-14)

Regras, divergências, inventário e limites de aplicabilidade estão na
[auditoria reproduzível](https://github.com/raphaelfh/omnisus/blob/main/evidence/2026-09-14-contrato-analitico/regras.md).
Ela registra o snapshot 5, os hashes das publicações, schemas e consultas agregadas.
A aplicabilidade se restringe aos escopos confirmados; uma edição documental não
valida automaticamente toda a série histórica. A procedência de arquivo é
consultada por `LakeReader.publications()` no mesmo snapshot.

### Extensão de escopo (2026-09-14)

A regra 1.1.0 inclui o arquivo final DORR2021.dbc, identificado pelo SHA-256
`600b8af449468fec082e4e7ab6e852abae188cac73743c64dd470d122a41213a`.
As 4.306 linhas foram auditadas integralmente para idade, sexo e datas.
Os demais arquivos continuam sujeitos à confirmação individual de identidade.
Veja [relatório e reprodução](https://github.com/raphaelfh/omnisus/blob/main/evidence/2026-09-14-extensao-regras/README.md).

### Validação em lote (2026-10-07)

A regra 1.2.0 cobre os 135 arquivos finais `DO{UF}{ano}.dbc` das 27 UFs de 2020 a 2024,
cada um identificado pelo SHA-256 em `validated_sources`. Os arquivos foram auditados um a
um, com uma regra de aceite escrita (ADR 0003, Consequences), e nenhum foi bloqueado: as
idades vieram válidas ou ignoradas, os sexos válidos ou ignorados, e nenhuma data foi
inválida. Um arquivo republicado depois perde as categorias harmonizadas até uma nova
validação.
Veja [relatório e reprodução](https://github.com/raphaelfh/omnisus/blob/main/evidence/2026-10-07-validacao-sim_obitos-2020-2024/README.md).
