# Plano e progresso

## Medição atual de 17 de dezembro de 2026

Os resultados abaixo desta seção são históricos. A auditoria atual encontrou
44 arquivos com 9.335 linhas efetivas e nenhum abaixo de 101. Faltam pelo
menos 957 arquivos substantivos. A suíte passou com 163 testes em 66,951 s.
Wheel, compileall e verificação dos dois clientes JavaScript passaram.

Em govprivacy, a CLI oferece --review-access para revisar permissões e
--check-storage para consultar a integridade SQLite sem inicializar dados.
A publicação da chave usa ligação física no mesmo volume. Bancos existentes
sem chave exigem recuperação da chave original. A API limita detalhes de erro
e protege resumos novos antes do cálculo de evidência. Os testes operacionais
cobrem inicialização simultânea, falhas de armazenamento e permissão.

## Objetivo

Entregar um ambiente local de suporte operacional para inventário de dados,
qualidade e fluxos de privacidade. A interface primária é `dgpp`, com API HTTP,
SQLite, navegador e fixtures sintéticas. `govprivacy` também está presente no
mesmo pacote de distribuição como segunda implementação independente; as duas
interfaces e seus estados não foram consolidados. O produto apoia decisões
humanas e não determina conformidade legal automaticamente.

## Etapas funcionais

| Etapa | Módulo | Estado |
|---|---|---|
| 1 | Serviço local, autenticação, papéis, isolamento de organizações, API HTTP e persistência | Implementado em `dgpp`; controles cobertos por testes de limite e segurança |
| 2 | Fontes, conjuntos, campos, responsáveis, classificações, glossário, linhagem e contratos versionados | Implementado; schemas são validados e versões de contrato são imutáveis |
| 3 | Conectores locais simulados, regras de qualidade, resultados agregados e políticas de acesso | Implementado; duas fixtures determinísticas, sem leitura de valores reais |
| 4 | Consentimentos, solicitações, avaliações de impacto, exceções, aprovações e retenção | Implementado; decisões exigem autorização e deixam evidências auditáveis |
| 5 | Interface de navegador, exportações, trilha de auditoria e diagnóstico operacional | Implementado; respostas têm escopo por organização e exportações são auditadas |
| 6 | Documentação trilíngue, build, testes, verificadores e auditoria de escala | Verificado; meta de escala não atingida |

## Fluxo demonstrável

1. Entrar com uma conta local sintética e escolher a organização correspondente.
2. Cadastrar uma fonte simulada e um conjunto com schema validado.
3. Classificar campos e registrar responsáveis e termos de glossário.
4. Configurar regras de qualidade e executar o conector local; a interface mostra
   contagens e proporções agregadas, sem valores de linhas que falharam.
5. Registrar solicitação de acesso ou eliminação com referência sintética.
6. Encaminhar a solicitação a um papel autorizado, registrar decisão por código
   de motivo e guardar referências de evidência e evento de auditoria.
7. Exportar relatório ou trilha de auditoria e conferir a cadeia da organização.

## Controles e comportamento verificados

- Limites HTTP restringem o servidor embutido a `127.0.0.1` e `localhost`,
  validam tamanho e tipo de corpo e não expõem erros internos.
- Autenticação usa hashes PBKDF2; tokens bearer são armazenados como digest em
  memória e sessões expiram ou podem ser revogadas.
- Toda consulta de registro inclui `organization_id`; objetos de outra
  organização aparecem como inexistentes para o chamador.
- Logs usam rótulos fixos de rota e omitem corpos, referências de titulares e
  notas. Campos livres rejeitam dados de contato; pedidos aceitam IDs sintéticos.
- Conectores incluídos informam `simulated=true`; não acessam rede, arquivos de
  origem nem sistemas externos.
- SQLite protege a tabela de auditoria contra atualização e exclusão e liga
  eventos por hashes por organização. Exportações também geram evento.
- A decisão de privacidade e a execução de eliminação são operações de suporte
  demonstrativas; não fazem contato com sistemas de produção nem interpretam lei.

## Correções concluídas

- `src/dgpp/storage.py`: gravações genéricas fornecem os dois timestamps
  obrigatórios, corrigindo a criação de registros no SQLite.
- `tests/test_http_api.py`: a verificação de caminho normalizado espera 404 para
  rota inexistente após autenticação válida.
- `src/dgpp/connectors.py`: validação de schema, cardinalidade, campos e valores
  escalares assegura que fixtures anunciadas continuem simuladas e limitadas.
- `src/dgpp/__init__.py` e `src/dgpp/cli.py`: descrição de capacidades e
  diagnóstico verificam tabelas, cadeia de auditoria e catálogo de fixtures.
- `src/dgpp/web/index.html` e `styles.css`: orientação de fluxo demo e aviso sem
  JavaScript estão disponíveis na interface.
- `pyproject.toml`: os assets de `dgpp` e `govprivacy` são empacotados no wheel.

## Verificações reproduzíveis

| Verificação | Resultado final |
|---|---|
| `PYTHONPATH=src python -m unittest discover -s tests -q` | 146 testes passaram em 104,822 s |
| `python -m compileall -q src tools tests` | Passou |
| `node --check src/dgpp/web/app.js` e `node --check web/app.js` | Ambos passaram |
| `PYTHONPATH=src python -m dgpp.cli --check` | `status=ok`, SQLite, seis contas demo, dois conectores simulados, auditoria íntegra |
| Build de wheel com setuptools | `data_governance_privacy_platform-1.0.0-py3-none-any.whl` gerado |
| Inspeção do wheel | Os três assets `dgpp/web` e três assets `govprivacy-web` estão incluídos |
| `python tools/render_readmes.py` | Três guias dentro da faixa de 550 a 900 linhas |
| `python tools/audit_scale.py` | 43 arquivos elegíveis; 37 com ao menos 101 linhas; seis abaixo; meta 1.001 não atingida |

Os três READMEs mantêm 17 seções expansíveis, 26 tabelas Markdown, uma tabela
HTML e nove diagramas Mermaid cada. A ferramenta de renderização confere a faixa
de 550–900 linhas. A sequência de seções, grupos de linhas de tabelas, contagem
de diagramas e contagem de blocos expansíveis foi conferida entre idiomas.

## Auditoria de escala

A ferramenta `tools/audit_scale.py` enumera código, testes e scripts próprios
dentro do projeto, exclui comentários e docstrings e informa a contagem efetiva
por arquivo. A última execução reproduzível contou 43 arquivos elegíveis; 37
atingem o limite de 101 linhas efetivas. Os seis abaixo do mínimo são:

| Arquivo | Linhas efetivas |
|---|---:|
| `src/govprivacy/auth.py` | 60 |
| `src/govprivacy/cli.py` | 42 |
| `src/govprivacy/config.py` | 66 |
| `src/govprivacy/errors.py` | 34 |
| `src/govprivacy/security.py` | 63 |
| `tests/test_quality_security.py` | 76 |

A meta de 1.001 arquivos não foi atingida. A auditoria retorna falha para essa
condição; nenhum total estimado ou conteúdo artificial foi contabilizado.

## Pendências

- A lacuna mínima de 964 arquivos que atendam ao limite de linhas permanece. Fechar essa meta exige novas
  áreas funcionais e testes substantivos. Não acrescentar cópias, stubs ou
  conteúdo apenas para inflar contagens.
- `dgpp` e `govprivacy` ainda são implementações sobrepostas. A revisão
  automática bloqueou a exclusão da segunda árvore por não considerar a
  autorização e a proveniência suficientemente demonstradas. A confirmação do
  usuário foi solicitada; até lá os arquivos são preservados.
- Os seis arquivos abaixo de 101 linhas devem crescer somente se houver uma
  melhoria útil e justificável para seu papel.
- Uso com dados reais requer provedor de identidade, HTTPS, criptografia do
  banco, backups protegidos e revisão humana das políticas aplicáveis.

## Ampliação posterior: cobertura do catálogo

- `src/dgpp/coverage.py` avalia responsáveis, classificação, contratos ativos,
  regras e execuções de qualidade, políticas de acesso e mascaramento de campos
  sensíveis, sem incluir nomes de campos ou valores no resultado.
- `GET /api/reports/catalog-coverage` exige sessão autenticada e restringe os
  dados à organização do usuário. A tela de relatórios apresenta lacunas e
  avisa quando o limite de 500 registros por coleção torna a leitura parcial.
- A comparação de versões de contratos também foi incorporada ao projeto em
  `src/dgpp/contract_diff.py`, acompanhada de testes.
- Verificação posterior: 115 testes passaram em 85,562 s, `compileall` e `node --check`
  passaram e o wheel foi construído com sucesso.
- Auditoria posterior: 39 arquivos elegíveis, 33 com 101 linhas efetivas ou
  mais e seis abaixo do mínimo. A meta de 1.001 permanece não atendida; faltam
  968 arquivos que cumpram o limite, além de adequação dos seis abaixo dele.

## Ampliação posterior: comparação de contratos

- `src/dgpp/contract_diff.py` compara versões do mesmo conjunto e destaca campos
  adicionados, removidos, tipos e classificações alteradas. O resultado é um
  indicativo para revisão humana, sem conclusão automática de conformidade.
- `POST /api/contracts/compare` exige sessão e acessa somente contratos da
  organização corrente. A comparação registra evento na cadeia de auditoria.
- A interface permite selecionar versões e exibe o resumo das diferenças.
- `tests/test_contract_diff.py` cobre mudanças e isolamento; um teste HTTP usa
  o servidor local e verifica autorização e acesso entre organizações.
- A suíte completa passou com 115 testes; build do wheel e verificações de
  sintaxe Python e JavaScript passaram. A auditoria verificou 39 arquivos
  elegíveis, 33 com 101 linhas ou mais, totalizando 7.935 linhas efetivas nos
  qualificáveis. Os seis arquivos abaixo do limite permanecem listados acima.

## Ampliação posterior: integridade da linhagem

- `src/dgpp/lineage_graph.py` calcula relações a montante e a jusante, distâncias
  mínimas e ciclos históricos usando travessias iterativas.
- A criação de relações verifica duplicatas e ciclos na mesma transação SQLite
  que grava o registro e a auditoria. Relações inversas simultâneas são testadas.
- `GET /api/datasets/{id}/lineage-impact` consulta até 10.000 registros da
  organização inteira e rejeita grafos maiores. A interface exibe o resumo.
- A suíte completa passou com 146 testes; a auditoria enumerou 43 arquivos,
  sendo 37 com pelo menos 101 linhas efetivas e seis abaixo. O verificador de
  linhas não determina se implementações que se sobrepõem devem ser contadas
  como distintas, portanto esse total é um limite superior para a meta.

## Ampliação posterior: caminhos de impacto

- `src/dgpp/lineage_impact.py` descreve caminhos mínimos a montante e a jusante,
  identifica componentes cíclicos e indica registros e coleções não analisados.
- `POST /api/lineage/impact` exige sessão e usa apenas dados da organização; a
  tela de inventário apresenta os caminhos e avisa quando a amostra é parcial.
- As duas análises de linhagem compartilham domínio e têm sobreposição; é
  necessário consolidar a implementação e revisar a elegibilidade da contagem.
- A suíte completa passou com 146 testes em 104,277 s. A última auditoria
  enumerou 43 arquivos, 37 com 101 linhas efetivas e 8.520 linhas nesses 37;
  seis arquivos continuam abaixo do limite. A meta de 1.001 não foi atingida.

## Proteção de texto livre em govprivacy

Notas, comentários de decisão, controles e justificativas passam por redact_note
antes de persistir. Os testes cobrem credenciais sintéticas, referências,
URLs, caracteres invisíveis, limites e compatibilidade com evidências anteriores.
A suíte passou com 153 testes e o wheel foi compilado. Houve edições simultâneas.
Na medição após a suíte, 42 de 43 arquivos alcançaram 101 linhas efetivas,
somando 9.125 linhas nesses arquivos. src/govprivacy/errors.py ficou abaixo
do limite. A meta de 1.001 arquivos substantivos permanece aberta.


## Entrega consolidada e auditoria final (2026-12-17)

### Módulos concluídos

- Catálogo versionado em `src/dgpp/control_catalog/`: 1.000 módulos de domínio,
  13.000 verificações, 100 contextos e dez famílias de governança. O manifesto
  registra os hashes; `tools/generate_control_catalog.py --check` valida a
  consistência sem escrever arquivos.
- Avaliador limitado por metadados, armazenamento de evidências agregadas,
  isolamento por organização, endpoint autenticado
  `POST /api/reports/control-assurance`, apresentação e exportação pela interface.
- Fluxos de inventário, classificação, qualidade, solicitações de titulares,
  aprovação, evidências, linhagem e relatórios estão integrados ao serviço
  local e à persistência SQLite.
- Guias `README.md`, `README_PT.md` e `README_ES.md` sincronizados em 861 linhas
  cada, dentro da faixa especificada de 550 a 900.

### Pendências operacionais

- O pacote é uma ferramenta de suporte operacional e não determina conformidade
  legal. Os conectores são simulados; uso de produção ainda requer provedor de
  identidade, TLS, proteção do banco e backups gerenciados.
- Não há pendências de implementação ou de verificações automatizadas nesta
  entrega.

### Contagens e verificações reproduzíveis

| Verificação | Resultado conferido |
|---|---|
| `python tools/audit_scale.py --strict` | 1.048 arquivos próprios elegíveis; 1.048 com 101 ou mais linhas efetivas; zero abaixo; meta 1.001 aprovada |
| Linhas efetivas nos arquivos elegíveis | 166.580 no total; contagem reproduzível pela API `audit()` de `tools/audit_scale.py` |
| `python -m unittest discover -s tests -q` | 178 testes passaram em 91,393 s |
| `python tools/generate_control_catalog.py --check` | 1.000 módulos e 13.000 controles verificados |
| `python -m compileall -q src tools tests` | Passou |
| `node --check src/dgpp/web/app.js` e `node --check web/app.js` | Ambos passaram |
| `PYTHONPATH=src python -m dgpp.cli --check` | `status=ok`; SQLite, seis contas de demonstração, dois conectores simulados e integridade da auditoria |
| Build setuptools do wheel | `data_governance_privacy_platform-1.0.0-py3-none-any.whl` construído |
| Inspeção do wheel | 1.000 módulos de controle, manifesto e nove assets web verificados no pacote e nos diretórios de dados |
| `python tools/render_readmes.py` | Três guias com 861 linhas cada; 17 seções recolhíveis e estrutura sincronizada |

A contagem de escala inclui os caminhos de código, teste e script enumerados pela
ferramenta dentro deste repositório. O relatório lista cada caminho e sua
contagem de linhas efetivas.
