# Detecção, Localização e Mitigação de Ataques Black Hole em Redes de Repetidores Quânticos

Artefato do artigo de mesmo título (SBRC 2027). Contém o plano de controle em malha fechada implementado sobre o simulador SeQUeNCe, as configurações e o protocolo da campanha, as tabelas de resultados, os inventários SHA-256 das execuções e os scripts que refazem os experimentos.

**Resumo do artigo.** Um repetidor quântico comprometido pode sabotar o *entanglement swapping* (ataque Black Hole) sem derrubar a rede. Propomos um plano de controle em malha fechada, no simulador SeQUeNCe, que detecta a sabotagem por desfechos fim a fim, relatos dos repetidores e paridades de pares de verificação, localiza o repetidor por verossimilhança sobre as rotas e instala regras de rota confirmadas que o evitam. Em 3.526 cenários com quatro níveis de falha honesta de swap, o abort com alvo em alta exposição foi mitigado antes do fim em todos os episódios, em 2 a 27 s (medianas), dominados pela detecção, não pelo controle. O desvio elimina a sabotagem, mas reduz a qualidade dos pares. Em baixa exposição com falha honesta, no máximo 33% dos episódios foram mitigados, e o ataque de base errada não se distinguiu do ruído.

# Estrutura do readme.md

1. [Selos Considerados](#selos-considerados)
2. [Informações básicas](#informações-básicas)
3. [Dependências](#dependências)
4. [Preocupações com segurança](#preocupações-com-segurança)
5. [Instalação](#instalação)
6. [Teste mínimo](#teste-mínimo)
7. [Experimentos](#experimentos), com uma subseção por reivindicação
8. [LICENSE](#license)

Organização do repositório:

| Pasta ou arquivo | Conteúdo |
|---|---|
| `reproduzir.py` | Ponto de entrada único: testes, amostra, figuras e conferência dos números |
| `src/qra/control/` | Plano de controle proposto: canal de mensagens, verificação de pares, detector, política e campanha |
| `src/qra/quantum/`, `physical/`, `routing/`, `experiments/` | Camada quântica sobre o SeQUeNCe, perfil de hardware NV, rotas e rede simulada |
| `src/qra/attacks/` | Ataque Black Hole |
| `src/qra/framework/`, `benchmark/`, `monitoring/`, `metrics/` | Topologias, tráfego, inferência, detectores de base e proveniência |
| `configs/sbrc/final/` | Configurações da campanha final |
| `configs/sbrc/amostra.yaml` | Subconjunto de 60 cenários para a reprodução rápida |
| `scripts/sbrc/` | Execução da campanha, calibração, análise, figuras e auditoria |
| `docs/sbrc/` | Arquitetura, protocolo congelado antes da campanha e auditoria do perfil NV |
| `results/sbrc/final/analysis/` | Tabelas de resultados usadas no artigo |
| `results/sbrc/final/numeros/` | Números e tabelas do artigo, gerados a partir dos resultados |
| `results/sbrc/final/*/inventory.csv` | SHA-256 de cada arquivo de cada cenário |
| `results/sbrc/final/auditoria/` | Conferências adicionais por célula |
| `figuras_artigo/` | As quatro figuras de resultados |
| `tests/` | Testes automatizados |

Os comentários do código e os documentos podem citar arquivos internos do projeto (`docs/ids/`, `docs/benchmark/`, `docs/audit/`) que não fazem parte do artefato.

# Selos Considerados

Os selos considerados são: Disponíveis, Funcionais, Sustentáveis e Experimentos Reprodutíveis.

# Informações básicas

| Item | Requisito |
|---|---|
| Sistema operacional | Testado no Windows 11. As dependências também têm pacotes binários para Linux e macOS, mas a execução não foi testada neles |
| Python | 3.12 |
| Processador | 4 núcleos ou mais. Não usa GPU |
| Memória | 8 GB |
| Disco | 2 GB para o ambiente e a amostra; mais 1,2 GB para a campanha completa |
| Rede | Só para clonar e instalar |

Não é preciso hardware quântico: todos os experimentos são simulações.

# Dependências

As versões exatas estão em [requirements-lock.txt](requirements-lock.txt). As principais são:

| Pacote | Versão | Uso |
|---|---|---|
| sequence | 1.3.1 | Simulador de redes quânticas |
| numpy, scipy, pandas | 2.5.4, 1.18.1, 3.1.0 | Cálculo e estatística |
| networkx | 3.7 | Topologias e rotas |
| pyarrow | 26.0.1 | Arquivos Parquet |
| matplotlib | 3.11.2 | Figuras |
| pytest, pytest-xdist | 9.2.0, 3.8.0 | Testes |

Use essas versões: com elas, a simulação gerou arquivos idênticos, byte a byte, aos da campanha do artigo nos 60 cenários da amostra. A exceção são `epochs.parquet` e `actions.parquet`, que guardam a estatística de detecção em ponto flutuante e podem variar no arredondamento entre processadores; as decisões do controlador são as mesmas. Outras versões do pandas ou do pyarrow também mudam o SHA-256 dos arquivos Parquet. Não há conjuntos de dados externos; os cenários são gerados por sementes fixas.

# Preocupações com segurança

A execução não oferece risco ao avaliador. O ataque existe apenas dentro do simulador e não gera tráfego em redes reais. Os comandos não pedem privilégios de administrador, não acessam a rede depois da instalação e só gravam dentro da pasta do repositório.

No Windows, os scripts de campanha impedem a suspensão automática do computador enquanto estão em execução.

# Instalação

```bash
git clone https://github.com/DiegoAbreuSWB/sbrc27_detec_black_hole.git
cd sbrc27_detec_black_hole
```

Linux e macOS:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt
pip install --no-deps -e .
```

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-lock.txt
pip install --no-deps -e .
```

# Teste mínimo

```bash
python reproduzir.py teste-minimo
```

O comando leva de 1 a 2 minutos e faz três coisas:

1. valida o *entanglement swapping* contra um cálculo independente (69 testes);
2. simula um cenário completo, com ataque, detecção e desvio, e compara os arquivos gerados com o inventário SHA-256 da campanha;
3. compara as tabelas versionadas com os números do artigo.

Saída esperada, em resumo:

```
[OK] física do swapping (...)
[OK] 1 cenário(s): 5 de 5 arquivos da simulação idênticos ao inventário (...)
...
Todos os números conferem com o artigo.
```

Para executar toda a suíte de testes, use `python reproduzir.py testes` (cerca de 2 minutos).

# Experimentos

Há três níveis de reprodução:

| Nível | Comando | O que faz | Tempo |
|---|---|---|---|
| Tabelas | `python reproduzir.py verificar` | Compara as tabelas versionadas com o artigo | segundos |
| Amostra (recomendado) | `python reproduzir.py amostra --jobs 6` | Simula de novo 60 cenários e refaz a análise de uma célula do artigo | de 6 a 10 minutos |
| Campanha completa | ver [abaixo](#campanha-completa) | Simula de novo os 3.526 cenários | cerca de 11 h com 7 processos, mais a análise |

As saídas brutas da campanha somam 1,2 GB e não estão no repositório. Em seu lugar, os inventários registram o SHA-256 de cada arquivo, o que permite conferir qualquer cenário simulado de novo. `git restore .` desfaz mudanças nas figuras e tabelas versionadas.

Termos usados abaixo: *p_f* é a probabilidade de falha honesta de swap. Em *alta exposição*, a vítima emite 1/3 do tráfego, para destinos que passam pelo atacante; em *baixa exposição*, emite 1/12, com destinos uniformes.

## Reivindicações #1: em alta exposição, todo abort com alvo é mitigado antes do fim do ataque

O tempo mediano até a mitigação é de 2, 15, 19 e 27 s para *p_f* = 0; 0,1; 0,2 e 0,3. O desvio devolve os pares à vítima, mas as rotas mais longas reduzem a fração de pares bons.

```bash
python reproduzir.py amostra --jobs 6
python reproduzir.py verificar
```

- **Configuração:** `configs/sbrc/amostra.yaml`, a célula com *p_f* = 0,1 e as 20 sementes do artigo, em três braços: sem resposta, com resposta e sem ataque.
- **Tempo e recursos:** de 6 a 10 minutos com 6 processos, cerca de 2 GB de RAM e menos de 100 MB de disco.
- **Resultado esperado:** 100% dos episódios detectados e mitigados, mediana de 15 s, e 51% de pares disponíveis e 28% de pares bons com resposta, contra 60% e 50% sem ataque. O comando confirma que os arquivos da simulação são idênticos aos da campanha e refaz `figuras_artigo/timeline.pdf`. As linhas `#1` de `verificar` cobrem os outros níveis de *p_f*.

## Reivindicações #2: em baixa exposição com falha honesta, o abort com alvo raramente é mitigado

A mitigação cai de 83% dos episódios, com *p_f* = 0, para no máximo 33% com falha honesta.

```bash
python reproduzir.py verificar
python reproduzir.py figuras
```

- **Tempo e recursos:** menos de 1 minuto; menos de 1 GB de RAM.
- **Resultado esperado:** linhas `#2` com `[OK]`; figuras `detection.pdf` e `mitigation.pdf` em `figuras_artigo/`.
- **Execução completa:** bloco `core` da campanha (cerca de 1 h 40 min com 7 processos), depois da calibração, que já está versionada em `results/sbrc/final/thresholds.json`:

```bash
python scripts/sbrc/run_campaign.py configs/sbrc/final/core.yaml --out results/sbrc/final/core --thresholds results/sbrc/final/thresholds.json --workers 7
```

## Reivindicações #3: o ataque de base errada não se distingue do ruído

Nesse ataque, o repetidor mede na base errada e anuncia sucesso. Mesmo em alta exposição, só 5% a 20% dos episódios são detectados, no nível do controle benigno.

```bash
python reproduzir.py verificar
```

- **Tempo e recursos:** segundos; menos de 1 GB de RAM.
- **Resultado esperado:** linhas `#3` com `[OK]`. Os controles benignos estão em `results/sbrc/final/analysis/detection.csv`, nas linhas `benign_integ`.
- **Execução completa:** bloco `diag` da campanha (cerca de 5 h 30 min com 7 processos):

```bash
python scripts/sbrc/run_campaign.py configs/sbrc/final/diag.yaml --out results/sbrc/final/diag --thresholds results/sbrc/final/thresholds.json --workers 7
```

## Campanha completa

A execução pode ser interrompida e retomada: cenários já concluídos são pulados.

```bash
python scripts/sbrc/run_final.py --workers 7
python scripts/sbrc/analyze.py --roots results/sbrc/final/core results/sbrc/final/diag results/sbrc/final/r1r2 results/sbrc/final/sens results/sbrc/final/r1r2_tie --thresholds results/sbrc/final/thresholds.json --calib results/sbrc/final/calib --out results/sbrc/final/analysis --workers 7
python scripts/sbrc/figures.py --analysis results/sbrc/final/analysis --out figuras_artigo
python reproduzir.py verificar
```

- **Recursos:** 7 processos, 16 GB de RAM e 1,2 GB de disco.
- **Protocolo:** hipóteses, desenho, calibração, métricas e desvios estão em [docs/sbrc/02_protocol.md](docs/sbrc/02_protocol.md). O protocolo cita a pasta `audit/sbrc_fc84c99/`: neste artefato, as tabelas dela estão em `results/sbrc/final/analysis/` e `results/sbrc/final/auditoria/`.

# LICENSE

O código e os dados deste artefato são distribuídos sob a licença MIT. O texto completo está em [LICENSE](LICENSE).
