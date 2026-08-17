import sys
sys.path.insert(0, 'f:/fin/brain')
from db import _get_client
sb = _get_client()

ROOT = {
    'REVERSAL':  '79776c89-87c0-4af4-9c99-7dc2021ef0fb',
    'VALUE':     'e9dcbece-975d-4b8c-8bfa-6890fb6172b4',
    'QUALITY':   '90b0e867-ee54-4c2d-9ffc-8da79ce1227d',
    'VOLATILITY':'ffdca690-c1c4-4dd6-b914-150f7b00628c',
}

ALPHAS = [
    {
        'brain_alpha_id': 'E5eznaMJ',
        'label': '#222 add(rev5, ROE, EBITDA/EV, filter=True)',
        'roots': ['REVERSAL', 'QUALITY', 'VALUE'],
        'skip_submitted': True,   # already inserted in first run
    },
    {
        'brain_alpha_id': 'd5RzJ79E',
        'label': '#223 add(rev5, EBITDA/EV, call_break20, filter=True)',
        'roots': ['REVERSAL', 'VALUE', 'VOLATILITY'],
        'skip_submitted': False,
    },
]

for a in ALPHAS:
    aid = a['brain_alpha_id']

    # get experiment_id and alpha_id via worldquant_results -> experiments
    wq = sb.table('worldquant_results').select('experiment_id') \
            .eq('brain_alpha_id', aid).limit(1).execute()
    exp_id = wq.data[0]['experiment_id'] if wq.data else None

    alpha_uuid = None
    if exp_id:
        exp = sb.table('experiments').select('alpha_id').eq('id', exp_id).limit(1).execute()
        alpha_uuid = exp.data[0]['alpha_id'] if exp.data else None

    # insert into submitted (skip if already done)
    if not a.get('skip_submitted'):
        sb.table('submitted').insert({
            'brain_alpha_id':  aid,
            'experiment_id':   exp_id,
            'self_corr_value': None,
            'submitted_by':    'hochang2',
        }).execute()
        print(f'[ok] submitted: {aid} ({a["label"]})')
    else:
        print(f'[skip] submitted already exists: {aid}')

    # register alpha_roots
    if alpha_uuid:
        for root_name in a['roots']:
            sb.table('alpha_roots').upsert(
                {'alpha_id': alpha_uuid, 'root_id': ROOT[root_name]},
                on_conflict='alpha_id,root_id'
            ).execute()
            print(f'       root: {root_name}')
    else:
        print(f'  [warn] alpha_uuid not found for {aid}')

print('\nDone. Update self_corr_value in submitted table once Brain shows SELF_CORR.')
