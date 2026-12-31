import numpy as np


class HistoryExample:
    def __init__(self, frames):
        self.frames=frames

    def reset(self, episode_id, seed):
        self.episode=episode_id
        self.index=0
        self.previous=None
        return dict(episode_id=episode_id,decision_id=0)

    def predict(self, obs):
        assert obs['episode_id']==self.episode and obs['decision_id']==self.index
        assert set(obs['images'])=={'head.active_view','left.wrist','right.wrist'}
        assert all(v.shape==(self.frames,480,640,3) for v in obs['images'].values())
        self.previous=obs['state'].copy()
        self.index+=1
        return np.repeat(self.previous[None],obs['horizon'],axis=0).astype('<f4')
