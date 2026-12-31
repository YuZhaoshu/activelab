"""Replay reader. Only exposes the two RGB captures and current measurement."""
from pathlib import Path

import numpy as np
from PIL import Image

from .common import CAMERAS, CASES, LAB, PROTOCOL, SCHEDULES, child, digest, need, read, tasks


class Suite:
    def __init__(self, path):
        self.path = Path(path).resolve(strict=True)
        manifest = child(self.path, 'suite.json')
        self.sha256 = digest(manifest)
        self.index = spec = read(manifest)
        self.profile = read(LAB)
        need(spec['suite']=='smoke-3-v1' and not spec['robot_authorized']
             and spec['protocol_sha256']==digest(PROTOCOL) and spec['profile_sha256']==digest(LAB)
             and spec['camera_order']==list(CAMERAS), 'profile, suite or protocol changed')
        need(self.profile['status']=='historical_offline_only' and not self.profile['robot_authorized']
             and not self.profile['official'] and self.profile['joint_bounds_mdeg'] is not None,
             'requires historical non-actuating configuration')
        catalog = tasks()
        keys = [(t,ep) for t in CASES for ep in CASES[t]]
        need([(e['task'],e['episode']) for e in spec['episodes']]==keys, 'missing/duplicate case or wrong order')
        self.records = {}
        expected = set()
        for row in spec['episodes']:
            code, ep = row['task'], row['episode']
            sub = row['folder']
            need(sub==f'{code}-{ep:03d}' and all(row[key]==catalog[code][key] for key in
                 ['instruction','workbench_id','dataset_key']), f'task mismatch {sub}')
            name = sub+'/observations.npz'
            expected.add(name)
            need(digest(child(self.path,name))==spec['files'][name], f'corrupt numeric file: {name}')
            with np.load(self.path/name,allow_pickle=False) as data:
                arrays = dict(data)
            for frame in row['selected_frames']:
                views = [f'{sub}/{frame:05d}-{camera}.png' for camera in CAMERAS]
                need(len({spec['files'][p] for p in views}) == len(CAMERAS),
                     f'{sub}: duplicated camera views at {frame}')
                expected.update(views)
            self._validate(row,arrays)
            self.records[code,ep] = (row,arrays)
        need(set(spec['files'])==expected, 'missing or extra replay files')
        for name in sorted(expected):
            if name.endswith('.png'):
                need(digest(child(self.path,name))==spec['files'][name], f'corrupt image: {name}')

    def _validate(self, row, a):
        sub = row['folder']
        frames = row['selected_frames']
        n = len(frames)
        shapes = {'frames':(), 'timestamp':(), 'state':(20,), 'ids':(3,), 'times':(3,),
                  'head':(), 'sources':(3,), 'joints':(3,6)}
        need(set(a)==set(shapes), f'{sub}: unexpected data columns')
        for key,shape in shapes.items():
            dtype = '<i8' if key in ('frames','ids','sources') else '<f4' if key in ('state','joints') else '<f8'
            need(a[key].shape==(n,*shape) and a[key].dtype==dtype and np.isfinite(a[key]).all(),
                 f'{sub}: invalid {key}')
        need(frames and frames==sorted(set(frames))==a['frames'].tolist()
             and max(abs(a['timestamp']*30-a['frames']))<.01 and min(frames)>=0
             and max(frames)<row['frames_total'], f'{sub}: invalid frame selection')
        need(((a['state'][:, [6,13]] >= 0) & (a['state'][:, [6,13]] <= 1)).all(),
             f'{sub}: invalid measured gripper')
        need((a['sources']>=0).all() and (a['sources']<=a['frames'][:,None]).all()
             and (a['ids'] >= 0).all()
             and np.array_equal(np.diff(a['ids'],axis=0)==0, np.diff(a['times'],axis=0)==0)
             and np.max(np.ptp(a['times'],axis=1))*1000<=self.profile['camera_skew_ms']
             and (np.diff(a['ids'],axis=0)>=0).all() and (np.diff(a['times'],axis=0)>=0).all(),
             f'{sub}: invalid timing')
        need(set(row['schedules'])==set(map(str,SCHEDULES)), f'{sub}: missing schedules')
        for k in SCHEDULES:
            groups = row['schedules'][str(k)]
            sizes = {'functional':3}
            if (row['task'],row['episode'])==('L-T1',0):
                sizes['timing'] = 33
            need(set(groups)==set(sizes), f'{sub}: incomplete phases')
            for phase, seq in groups.items():
                need(len(seq)==sizes[phase] and (np.diff(seq)==k).all()
                     and seq[-1]+k<=row['frames_total'], f'{sub}: noncontinuous span')
                last = None
                for i in seq:
                    prev, now = frames.index(row['history'][str(i)]), frames.index(i)
                    need(prev < now, f'{sub}: noncausal history')
                    need((a['ids'][now]>a['ids'][prev]).all() and
                         (last is None or (a['ids'][now]>last).all()), f'{sub}: repeated capture at {i}')
                    need(max(abs(a['times'][now]-a['times'][prev]-.5))*1000
                         <=self.profile['history_tolerance_ms'], f'{sub}: invalid history {i}')
                    last = a['ids'][now]

    def observation(self, key, frame, horizon, request_id, decision_id, episode_id):
        row,a = self.records[key]
        prev,now = (row['selected_frames'].index(i) for i in [row['history'][str(frame)],frame])
        def rgb(i, role):
            name = f"{row['folder']}/{i:05d}-{role}.png"
            with Image.open(child(self.path,name)) as pic:
                need(pic.mode=='RGB' and pic.size==(640,480),name)
                return np.asarray(pic)
        views = {c:np.stack([rgb(int(a['frames'][i]),c) for i in (prev,now)]) for c in CAMERAS}
        limits = np.deg2rad(np.asarray(self.profile['joint_bounds_mdeg']).reshape(3,6,2)/1000)
        return dict(images=views, state=a['state'][now].copy(), prompt=row['instruction'],
                    horizon=horizon, request_id=request_id, decision_id=decision_id,
                    episode_id=episode_id, frame_ids=a['ids'][[prev,now]].tolist(),
                    camera_times=a['times'][[prev,now]].tolist(), camera_joints=a['joints'][now].tolist(),
                    camera_joints_valid=(a['sources'][now]>=0).tolist(),
                    bounds=dict(zip(('left','right','head'),limits.tolist())))
