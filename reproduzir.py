"""Ponto de entrada único do artefato. Não acessa a rede.

    python reproduzir.py teste-minimo   # física do swapping, um cenário em malha fechada e conferência dos números
    python reproduzir.py testes         # suíte completa de testes
    python reproduzir.py amostra        # re-simula uma célula do artigo (60 cenários) e compara com o publicado
    python reproduzir.py figuras        # refaz as figuras a partir das tabelas versionadas
    python reproduzir.py verificar      # compara as tabelas versionadas com os números do artigo
    python reproduzir.py tudo           # testes, amostra, figuras e verificar

Opção: --jobs N (processos simultâneos; padrão 4). Os resultados da amostra ficam em results/amostra/.
"""
import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FINAL = ROOT / 'results' / 'sbrc' / 'final'
AMOSTRA = ROOT / 'results' / 'amostra'
LIMIARES = FINAL / 'thresholds.json'
ALTA = dict(exposure='diag', variant='abort', target='T', budget='0.2', report_policy='honest')
# Guardam a estatística GLR em ponto flutuante; não entram na comparação exata.
COM_GLR = ('epochs.parquet', 'actions.parquet')
RESPOSTA = dict(mode='respond', diagnose='True', channel='nominal', view='full')


def executar(nome, *args):
    """Executa um comando Python na raiz do repositório e informa o resultado."""
    env = dict(os.environ, PYTHONUTF8='1', PYTHONWARNINGS='ignore')
    for k in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
        env[k] = '1'
    print(f'... {nome}', flush=True)
    t = time.time()
    rc = subprocess.run([sys.executable, *map(str, args)], cwd=ROOT, env=env).returncode
    return relatar(rc == 0, f'{nome} ({time.time() - t:.0f} s)')


def relatar(ok, texto):
    print(f'[{"OK" if ok else "FALHA"}] {texto}', flush=True)
    return ok


def linha(caminho, **filtro):
    """A única linha do CSV em que todas as colunas do filtro têm o valor pedido."""
    with open(caminho, encoding='utf-8', newline='') as f:
        achadas = [r for r in csv.DictReader(f) if all(r[k] == v for k, v in filtro.items())]
    if len(achadas) != 1:
        raise KeyError(f'{caminho}: {len(achadas)} linhas para {filtro}')
    return achadas[0]


def comparar(reiv, texto, obtido, artigo, tol=0.5):
    """`artigo` é o valor impresso; a tolerância cobre só o arredondamento."""
    return relatar(abs(float(obtido) - artigo) <= tol + 1e-9, f'{reiv} {texto}: {float(obtido):.1f} (artigo: {artigo:g})')


def testes(jobs):
    # test_runner_smoke compara tempos de parede e por isso roda sozinho, sem concorrência.
    sozinho = 'tests/framework/test_runner_smoke.py'
    ok = executar('suíte de testes', '-m', 'pytest', '-q', '-n', jobs, '--disable-warnings', f'--ignore={sozinho}')
    return executar('testes do gerador de cenários', '-m', 'pytest', '-q', '--disable-warnings', sozinho) and ok


def conferir_hashes(raiz):
    """Compara os arquivos de cada cenário com o inventário SHA-256 da campanha final."""
    with open(FINAL / 'diag' / 'inventory.csv', encoding='utf-8', newline='') as f:
        inventario = {(r['scenario_id'], r['file']): r['sha256'] for r in csv.DictReader(f)}
    metas = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(raiz.glob('scenario=*/scenario.json'))]
    exatos, glr = [0, 0], [0, 0]  # [iguais, total]
    for m in metas:
        for nome, h in m['files'].items():
            c = glr if nome in COM_GLR else exatos
            c[0] += inventario.get((m['scenario_id'], nome)) == h
            c[1] += 1
    ok = relatar(bool(metas) and exatos[0] == exatos[1], f'{len(metas)} cenário(s): {exatos[0]} de {exatos[1]} arquivos '
                 'da simulação idênticos ao inventário (requisições, mensagens, telemetria, episódio e regras)')
    print(f'     arquivos com a estatística GLR idênticos: {glr[0]} de {glr[1]} (informativo: o arredondamento pode '
          'variar entre processadores)')
    return ok


def um_cenario():
    """Simula um cenário com ataque e resposta (semente 2005, o da Figura do episódio representativo)."""
    sys.path.insert(0, str(ROOT / 'src'))
    from qra.control import campaign as cp
    limiares = json.loads(LIMIARES.read_text(encoding='utf-8'))
    sc = next(s for s in cp.expand(cp.load_campaign(ROOT / 'configs/sbrc/amostra.yaml'), limiares)
              if s['seed'] == 2005 and s['control']['mode'] == 'respond')
    destino = AMOSTRA / 'teste_minimo'
    r = cp.run_scenario(sc, destino, reuse=False)
    ep = json.loads((destino / f'scenario={r["scenario_id"]}' / 'rules.json').read_text(encoding='utf-8'))
    print(f'     cenário {r["scenario_id"]}: {r["outcomes"]}; registros de regra: {len(ep)}')
    return conferir_hashes(destino)


def amostra(jobs):
    dados, analise = AMOSTRA / 'diag', AMOSTRA / 'analise'
    if not executar('simulação de 60 cenários', 'scripts/sbrc/run_campaign.py', 'configs/sbrc/amostra.yaml', '--out',
                    dados, '--workers', jobs, '--thresholds', LIMIARES):
        return False
    ok = conferir_hashes(dados)
    ok &= executar('análise da amostra', 'scripts/sbrc/analyze.py', '--roots', dados, '--thresholds', LIMIARES,
                   '--reuse', FINAL / 'analysis', '--out', analise, '--workers', jobs)
    ok &= executar('figura do episódio representativo', '-c',
                   'import sys; from pathlib import Path; sys.path.insert(0, "scripts/sbrc"); import figures; '
                   f'print(figures.fig_timeline(Path(r"{analise}"), Path("figuras_artigo")))')
    if not ok:
        return False
    return celula(analise, 'amostra', '0.1', 15, (51, 28, 60, 50))


def celula(analise, rotulo, pf, mediana, servico):
    """Alta exposição, abort com alvo: detecção, mitigação e serviço do fluxo protegido."""
    d = linha(analise / 'detection.csv', **ALTA, p_fail=pf, view='full')
    m = linha(analise / 'mitigation.csv', **ALTA, **RESPOSTA, p_fail=pf)
    s = linha(analise / 'service.csv', **ALTA, **RESPOSTA, p_fail=pf)
    ok = comparar(rotulo, f'alta, p_f={pf}: detectados (%)', 100 * float(d['det']), 100)
    ok &= comparar(rotulo, f'alta, p_f={pf}: mitigados (%)', 100 * float(m['mitigated']), 100)
    ok &= comparar(rotulo, f'alta, p_f={pf}: mediana até mitigar (s)', m['mitig_med_s'], mediana)
    nomes = (('resp_avail_rate', 'disponíveis, com resposta'), ('resp_good_rate', 'bons, com resposta'),
             ('clean_avail_rate', 'disponíveis, limpo'), ('clean_good_rate', 'bons, limpo'))
    for (col, txt), v in zip(nomes, servico):
        ok &= comparar(rotulo, f'alta, p_f={pf}: pares {txt} (%)', 100 * float(s[col]), v)
    return ok


def verificar():
    an, ok = FINAL / 'analysis', True
    for pf, med, srv in (('0.0', 2, (54, 28, 61, 50)), ('0.1', 15, (51, 28, 60, 50)),
                         ('0.2', 19, (44, 25, 57, 48)), ('0.3', 27, (38, 23, 51, 43))):
        ok &= celula(an, '#1', pf, med, srv)
    baixa = dict(ALTA, exposure='low')
    for pf, det, mit in (('0.0', 100, 83), ('0.1', 56, 33), ('0.2', 39, 33), ('0.3', 22, 22)):
        ok &= comparar('#2', f'baixa, p_f={pf}: detectados (%)',
                       100 * float(linha(an / 'detection.csv', **baixa, p_fail=pf, view='full')['det']), det)
        ok &= comparar('#2', f'baixa, p_f={pf}: mitigados (%)',
                       100 * float(linha(an / 'mitigation.csv', **baixa, **RESPOSTA, p_fail=pf)['mitigated']), mit)
    for pf, det, mit in (('0.0', 5, 0), ('0.1', 15, 10), ('0.2', 10, 11), ('0.3', 20, 10)):
        op = dict(ALTA, variant='op')
        ok &= comparar('#3', f'base errada, alta, p_f={pf}: detectados (%)',
                       100 * float(linha(an / 'detection.csv', **op, p_fail=pf, view='full')['det']), det)
        ok &= comparar('#3', f'base errada, alta, p_f={pf}: mitigados (%)',
                       100 * float(linha(an / 'mitigation.csv', **op, **RESPOSTA, p_fail=pf)['mitigated']), mit)
    print('Todos os números conferem com o artigo.' if ok else 'Há números que divergem do artigo.')
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('etapa', choices=['teste-minimo', 'testes', 'amostra', 'figuras', 'verificar', 'tudo'])
    ap.add_argument('--jobs', type=int, default=4)
    a = ap.parse_args()
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ok = True
    if a.etapa == 'teste-minimo':
        ok &= executar('física do swapping', '-m', 'pytest', '-q', '--disable-warnings', 'tests/test_swapping_physics.py')
        ok &= um_cenario()
    if a.etapa in ('testes', 'tudo'):
        ok &= testes(a.jobs)
    if a.etapa in ('amostra', 'tudo'):
        ok &= amostra(a.jobs)
    if a.etapa in ('figuras', 'tudo'):
        ok &= executar('figuras', 'scripts/sbrc/figures.py', '--analysis', FINAL / 'analysis', '--out', 'figuras_artigo')
    if a.etapa in ('teste-minimo', 'verificar', 'tudo'):
        ok &= verificar()
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
