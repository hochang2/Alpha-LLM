import sys
sys.path.insert(0, 'f:/fin/brain')
from db import _get_client
sb = _get_client()

ROOT = {
    'ANALYST_REVISION': '4c3794aa-8ea9-4db6-a30b-4bc822d9f0f3',
    'VOLATILITY':       'ffdca690-c1c4-4dd6-b914-150f7b00628c',
    'QUALITY':          '90b0e867-ee54-4c2d-9ffc-8da79ce1227d',
    'VALUE':            'e9dcbece-975d-4b8c-8bfa-6890fb6172b4',
    'REVERSAL':         '79776c89-87c0-4af4-9c99-7dc2021ef0fb',
}

aid = 'rK2OKLQJ'  # #373 brain_alpha_id

wq = sb.table('worldquant_results').select('experiment_id').eq('brain_alpha_id', aid).limit(1).execute()
exp_id = wq.data[0]['experiment_id'] if wq.data else None

alpha_uuid = None
if exp_id:
    exp = sb.table('experiments').select('alpha_id').eq('id', exp_id).limit(1).execute()
    alpha_uuid = exp.data[0]['alpha_id'] if exp.data else None

sb.table('submitted').insert({
    'brain_alpha_id':  aid,
    'experiment_id':   exp_id,
    'self_corr_value': None,
    'submitted_by':    'hochang2',
}).execute()
print(f'[ok] submitted: {aid}  (#373)')

if alpha_uuid:
    for root in ['ANALYST_REVISION', 'VOLATILITY', 'QUALITY', 'VALUE', 'REVERSAL']:
        sb.table('alpha_roots').upsert(
            {'alpha_id': alpha_uuid, 'root_id': ROOT[root]},
            on_conflict='alpha_id,root_id'
        ).execute()
        print(f'       root: {root}')
else:
    print('[warn] alpha_uuid not found for', aid)

print('Done.')
