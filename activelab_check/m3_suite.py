"""Strict, observation-only 16-task replay loader. Reuse M1's image interface."""
from pathlib import Path
import numpy as np
from .common import CAMERAS, LAB, PROTOCOL, child, digest, need, read
from .suite import Suite

PROFILE_HASH = '2a29f4e368b64e47f8c2b61188478610f9b0145ef757d36d69daf362cc3a468b'
PROTOCOL_HASH = '0e9d5bb52187b456421a9866b80f1364bfb703e54191a5ada430e8a25ed54409'


class ChallengeSuite(Suite):
    def __init__(self, path, scope, pin):
        self.path = Path(path).resolve(strict=True)
        manifest = child(self.path, 'suite.json')
        self.sha256 = digest(manifest)
        need(self.sha256==pin, 'suite digest does not match the release')
        self.index = spec = read(manifest)
        self.profile = read(LAB)
        need(scope in ('public','host') and spec['scope']==scope and spec['suite']=='challenge-16-v1'
             and spec['robot_authorized'] is False and spec['camera_order']==list(CAMERAS)
             and spec['protocol_sha256']==digest(PROTOCOL)==PROTOCOL_HASH
             and spec['profile_sha256']==digest(LAB)==PROFILE_HASH, 'wrong protocol, configuration or scope')
        tasks = read(PROTOCOL)['tasks']
        need(len(spec['episodes'])==len(tasks)==16, 'incomplete suite')
        self.records, expected = {}, set()
        for entry,row in zip(tasks, spec['episodes'], strict=True):
            code, ep = row['task'], row['episode']
            sub = row['folder']
            need(code==entry['id'] and sub==f'{code}-{ep:03d}' and
                 all(row[k]==entry[k] for k in ('workbench_id','dataset_key','instruction')),
                 f'incorrect challenge mapping for {code}')
            name = sub+'/observations.npz'
            expected.add(name)
            need(digest(child(self.path,name))==spec['files'][name], 'observation digest: '+name)
            with np.load(self.path/name,allow_pickle=False) as z:
                a = dict(z)
            self._check_clip(row,a)
            for i in row['selected_frames']:
                views = [f'{sub}/{i:05d}-{c}.png' for c in CAMERAS]
                need(len({spec['files'][p] for p in views})==3, 'duplicate view: '+sub)
                expected.update(views)
            self.records[code,ep] = row,a
        need(len(expected)==304 and set(spec['files'])==expected and
             {p.relative_to(self.path).as_posix() for p in self.path.rglob('*') if p.is_file()}
             ==expected|{'suite.json'}, 'unregistered or missing file')
        for name in sorted(expected):
            if name.endswith('.png'):
                need(digest(child(self.path,name))==spec['files'][name], 'image digest: '+name)

    def _check_clip(self,row,a):
        code = row['task']
        shapes = dict(frames=(),timestamp=(),state=(20,),ids=(3,),times=(3,),head=(),sources=(3,),joints=(3,6))
        need(set(a)==set(shapes), code+' observation fields')
        for k,shape in shapes.items():
            dt = '<i8' if k in ('frames','ids','sources') else '<f4' if k in ('state','joints') else '<f8'
            need(a[k].dtype==dt and a[k].shape==(6,*shape) and np.isfinite(a[k]).all(),code+' '+k)
        frames = row['selected_frames']
        seq = row['schedules']['50']['functional']
        history = row['history']
        need(row['schedules']=={'50':{'functional':seq}} and len(seq)==3 and
             set(history)==set(map(str,seq)) and (np.diff(seq)==50).all() and
             seq[-1]+50<=row['frames_total'] and frames[0]>=0 and
             frames==a['frames'].tolist()==sorted(set(seq)|set(history.values())) and
             max(abs(30*a['timestamp']-a['frames']))<.01,code+' invalid schedule')
        times, ids = a['times'],a['ids']
        need(np.max(np.ptp(times,axis=1))*1000<=self.profile['camera_skew_ms']
             and (ids>=0).all() and (np.diff(ids,axis=0)>0).all() and (np.diff(times,axis=0)>0).all()
             and (a['sources']>=0).all() and (a['sources']<=a['frames'][:,None]).all()
             and ((a['state'][:,[6,13]]>=0)&(a['state'][:,[6,13]]<=1)).all(),code+' invalid inputs')
        for i in seq:
            p, n = frames.index(history[str(i)]), frames.index(i)
            need(p<n and max(abs(times[n]-times[p]-.5))*1000<=self.profile['history_tolerance_ms'],
                 code+' noncausal or misaligned history')
