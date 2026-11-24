"""Prepare a compact deployment and exact Scheduleurm tasks; no numerical work."""
import json
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
REMOTE = '/home/zhengliang01/scheduleurm_work/s_hetmoo_revision_20261124'
RESULTS = '/home/zhengliang01/shetmoo_revision_20261124_results'
PYTHON = '/home/zhengliang01/shetmoo_venv/bin/python'
PREFIX = 'OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 '
NODES = [f'node{i:03d}' for i in range(1, 8)]
VERIFIED_INITIAL_NODES = ['node001', 'node004']
PROJECT = 'S-HetMOO-Stage3-20261124'


def task(name, cmd, cores=8):
    return dict(description=name, cmd=PREFIX + cmd, cwd=REMOTE,
                signature=PROJECT + '/' + name, project=PROJECT,
                cpu=cores, ram_mb=2048 * cores, vram=0, priority="high",
                skip_launch_staging=True, max_auto_retry=0,
                reroute_on_node_down=False, env_spec='none', allow_no_ckpt=True)


def main():
    environment = []
    for node in NODES:
        cmd = (f'{PYTHON} -u cluster/revision_20261124/preflight.py --root {REMOTE}'
               f' --out {RESULTS}/environment/{node}.json' + (' --test' if node == 'node001' else ''))
        if node == 'node001':
            cmd += f' && {PYTHON} -m unittest cluster.revision_20261124.test_stage3_manifest_merge -v'
        environment.append(dict(task('environment-' + node, cmd, 1), require_node=node))
    tasks, first, rest = [], [], []
    for manifest in sorted((HERE / 'manifests').glob('wave*.json')):
        data = json.loads(manifest.read_text(encoding='utf-8'))
        for start in range(0, len(data['items']), 8):
            end = min(start + 8, len(data['items']))
            tag = f'shard_{start:05d}_{end:05d}'
            workers = 1 if start == 0 else 8
            cmd = (f'{PYTHON} -u -m cluster.shard_worker --manifest cluster/revision_20261124/manifests/{manifest.name}'
                   f' --start {start} --end {end} --workers {workers} --out-dir {RESULTS}/{data["wave"]} --shard-tag {tag}')
            prerequisites = [str(HERE / 'receipts' / ('initial_compute.ready' if start == 0 else 'environment.ready'))]
            if start:
                prerequisites.append(str(HERE / 'receipts' / 'first_shards.ready'))
            item = dict(task(data['wave'] + '/' + tag, cmd, workers),
                        allowed_nodes=VERIFIED_INITIAL_NODES,
                        wait_for_files=prerequisites)
            tasks.append(item)
            (first if start == 0 else rest).append(item)
    assert len(tasks) == 240 and len(first) == 3
    for name, values in [('environment', environment), ('first', first), ('remaining', rest)]:
        (HERE / f'{name}_tasks.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in values), encoding='utf-8')
    collector = task('collect-and-analyze', 'bash cluster/revision_20261124/collect_analyze.sh', 1)
    collector.update(cwd='/home/erzhu419/shetmoo_revision_20261124/source', require_node='gpu2', ram_mb=4096,
                     wait_for_files=[str(HERE / 'receipts' / 'environment.ready'),
                                     str(HERE / 'receipts' / 'all_shards.ready')])
    (HERE / 'formal_tasks.jsonl').write_text(''.join(json.dumps(x) + '\n' for x in [*tasks, collector]), encoding='utf-8')
    # Explicit source categories exclude all historical results, caches and temporary directories.
    files = set()
    for dirname in ['s_hetmoo', 'baselines', 'benchmarks', 'engineering_cases', 'experiments', 'phase0_tan_errata']:
        files.update(p for p in (ROOT / dirname).rglob('*.py') if not any('tmp' in part or 'cache' in part for part in p.relative_to(ROOT).parts))
    files.update((ROOT / 'cluster').glob('*.py'))
    files.update((ROOT / 'paper').glob('*.py'))
    files.update(HERE.glob('*.py'))
    files.update(HERE.glob('*.sh'))
    files.update((HERE / 'manifests').glob('*.json'))
    files.update((ROOT / 'cluster/manifests/or_v3_20261123').glob('wave*.json'))
    files.update((ROOT / 'data/caiso_2024').glob('*'))
    files.add(ROOT / 'cluster/requirements_cluster.txt')
    files.update(ROOT.glob('*Revision_20261124.md'))
    files = sorted(p for p in files if p.is_file())
    with tarfile.open(HERE / 'source_bundle.tar.gz', 'w:gz') as archive:
        for path in files:
            archive.add(path, arcname=path.relative_to(ROOT).as_posix())
    (HERE / 'SOURCE_FILES.json').write_text(json.dumps([p.relative_to(ROOT).as_posix() for p in files], indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'source_files': len(files), 'bundle_bytes': (HERE / 'source_bundle.tar.gz').stat().st_size,
                      'environment_tasks': len(environment), 'formal_shards': len(tasks), 'first_shards': len(first)}))


if __name__ == '__main__':
    main()
