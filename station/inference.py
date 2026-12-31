"""Only bounded binary messages cross between controller and isolated model."""
import os
import select
import signal
import struct
import subprocess
import sys
import time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from common import ROOT, dump, loads, require

class ModelError(Exception):
    pass


class PolicyProcess:
    def __init__(self, package, session, deny, gpu='cpu', startup=180, check=lambda:None, *, offline_sdk=False):
        from activelab_check import wire
        self.wire=wire
        session=Path(session).resolve()
        scratch=session/'policy-scratch'
        scratch.mkdir(mode=0o700,parents=True,exist_ok=False)
        env=dict(HOME=str(scratch),TMPDIR=str(scratch),XDG_CACHE_HOME=str(scratch/'cache'),
                 PATH='/usr/bin:/bin',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',
                 HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',
                 CUDA_VISIBLE_DEVICES='' if gpu=='cpu' else gpu,XLA_PYTHON_CLIENT_PREALLOCATE='false')
        command=[sys.executable,'-I','-B']
        # The SDK may opt in only for a reviewed offline adapter. The station
        # and M4 intake never select an interpreter from a package by default.
        if offline_sdk:
            from participant.runtime import configure
            command=configure(package,env)
        with (session/'model.log').open('ab') as log:
            self.proc=subprocess.Popen([*command,str(ROOT/'station/policy_worker.py'),
                                        str(package),'cpu' if gpu=='cpu' else '0',str(deny)],
                                       cwd=scratch,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=log,
                                       bufsize=0,env=env,start_new_session=True,close_fds=True)
        self.work=ThreadPoolExecutor(max_workers=1)
        self.future=None
        self.episode=None
        try:
            ready,_=self.read(time.monotonic()+startup,check)
            self.controls=ready['controls']
            require(ready['kind']=='ready' and self.controls['host_access']=='DENIED' and
                    self.controls['no_new_privileges'] and self.controls['landlock_abi']>=3 and
                    self.controls['internet_socket_tests']=={'AF_INET':'EPERM','AF_INET6':'EPERM'},
                    '模型未通过主机隔离检查。')
        except BaseException:
            self.close()
            raise

    def read(self, deadline, check):
        fd=self.proc.stdout.fileno()
        def exact(n):
            buf=bytearray()
            while len(buf)<n:
                check()
                left=deadline-time.monotonic()
                if left<=0:
                    raise TimeoutError('模型响应超时')
                if select.select([fd],[],[],min(.05,left))[0]:
                    v=os.read(fd,n-len(buf))
                    if not v:
                        raise ModelError('策略进程退出，请核对模型日志。')
                    buf.extend(v)
            return bytes(buf)
        size,n=struct.unpack('!II',exact(8))
        if not (0<size<=16384 and n<=32768):
            raise ModelError('回包长度异常')
        return loads(exact(size)),exact(n)

    def exchange(self, obj, payload, deadline, check=lambda:None):
        header=dump(obj).encode()
        data=memoryview(struct.pack('!II',len(header),len(payload))+header+payload)
        fd=self.proc.stdin.fileno()
        os.set_blocking(fd,False)
        while data:
            check()
            if time.monotonic()>=deadline:
                raise TimeoutError('写入模型超时')
            if select.select([],[fd],[],.02)[1]:
                try:
                    data=data[os.write(fd,data):]
                except BlockingIOError:
                    continue
        return self.read(deadline,check)

    def reset(self,episode,seed,timeout=15,check=lambda:None):
        require(not self.future, '模型上轮请求尚未结束。')
        obj,payload=self.exchange(dict(kind='reset',episode_id=episode,seed=seed),b'',time.monotonic()+timeout,check)
        require(obj==dict(kind='reset',episode_id=episode,decision_id=0) and not payload,'模型历史未重置。')
        self.episode=episode
        self.index=0
        return obj

    def request(self,obs,timeout):
        require(self.future is None and obs['episode_id']==self.episode and obs['decision_id']==self.index,
                '观测时序冲突。')
        packet=self.wire.encode_observation(obs)
        self.deadline=time.monotonic()+timeout
        self.obs=obs
        self.future=self.work.submit(self.exchange,{'kind':'predict'},packet,self.deadline)

    def receive(self,check=lambda:None,tick=None):
        while not self.future.done():
            check()
            if time.monotonic()>=self.deadline:
                raise TimeoutError('模型单次响应超时')
            if tick:
                tick()
            time.sleep(.002)
        check()
        obj,data=self.future.result()
        require(obj=={'kind':'actions'},'模型回包类型不符。')
        self.future=None
        self.index+=1
        return self.wire.decode_reply(data,self.obs)

    def close(self):
        if self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid,signal.SIGTERM)
                self.proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(self.proc.pid,signal.SIGKILL)
                self.proc.wait(timeout=2)
            except ProcessLookupError:
                pass
        self.work.shutdown(wait=True)
        self.proc.stdin.close()
        self.proc.stdout.close()

    def __enter__(self):
        return self

    def __exit__(self,*exc):
        self.close()
