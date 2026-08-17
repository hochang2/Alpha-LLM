import sys
sys.path.insert(0, 'f:/fin/brain')
from db import _get_client
sb = _get_client()

aid = 'gJ83lGLg'  # #309

# Remove from submitted
r = sb.table('submitted').delete().eq('brain_alpha_id', aid).execute()
print(f'[ok] deleted submitted: {aid}  rows={len(r.data)}')

# Get alpha_uuid to remove alpha_roots
wq = sb.table('worldquant_results').select('experiment_id').eq('brain_alpha_id', aid).limit(1).execute()
exp_id = wq.data[0]['experiment_id'] if wq.data else None
if exp_id:
    exp = sb.table('experiments').select('alpha_id').eq('id', exp_id).limit(1).execute()
    alpha_uuid = exp.data[0]['alpha_id'] if exp.data else None
    if alpha_uuid:
        r2 = sb.table('alpha_roots').delete().eq('alpha_id', alpha_uuid).execute()
        print(f'[ok] deleted alpha_roots for {alpha_uuid}  rows={len(r2.data)}')
