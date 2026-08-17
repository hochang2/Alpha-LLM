import sys
sys.path.insert(0, 'f:/fin/brain')
from db import _get_client
sb = _get_client()

ROOT = {
    'VALUE':            'e9dcbece-975d-4b8c-8bfa-6890fb6172b4',
    'VOLATILITY':       'ffdca690-c1c4-4dd6-b914-150f7b00628c',
    'ANALYST_REVISION': '4c3794aa-8ea9-4db6-a30b-4bc822d9f0f3',
}

aid = '9qp9bPJ9'  # #300 brain_alpha_id

# worldquant_results → experiments → alpha_id
wq = sb.table('worldquant_results').select('experiment_id').eq('brain_alpha_id', aid).limit(1).execute()
exp_id = wq.data[0]['experiment_id'] if wq.data else None

alpha_uuid = None
if exp_id:
    exp = sb.table('experiments').select('alpha_id').eq('id', exp_id).limit(1).execute()
    alpha_uuid = exp.data[0]['alpha_id'] if exp.data else None

# submitted
sb.table('submitted').insert({
    'brain_alpha_id':  aid,
    'experiment_id':   exp_id,
    'self_corr_value': None,  # update once Brain UI shows the exact CORR value
    'submitted_by':    'hochang2',
}).execute()
print(f'[ok] submitted: {aid}')

# alpha_roots
if alpha_uuid:
    for root in ['ANALYST_REVISION', 'VOLATILITY', 'VALUE']:
        sb.table('alpha_roots').upsert(
            {'alpha_id': alpha_uuid, 'root_id': ROOT[root]},
            on_conflict='alpha_id,root_id'
        ).execute()
        print(f'       root: {root}')
else:
    print('[warn] alpha_uuid not found for', aid)

print('Done. Update self_corr_value in Supabase once Brain shows the CORR.')
