"""Child process, run only on B for pre-reviewed internal adapters. Never imports drivers."""
import os
import json
from pathlib import Path
import struct
import sys


def main():
    # Isolate before importing any code in a submitted package. The host supplied
    # interpreter and Linux policy code belong to the trusted deployment.
    project=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(project))
    from activelab_check.m2_isolate import restrict
    package=Path(sys.argv[1]).resolve(strict=True)
    gpu=sys.argv[2]
    deny=Path(sys.argv[3])
    output=os.fdopen(os.dup(1),'wb',buffering=0)
    os.dup2(2,1)
    code=project/'activelab_check'
    controls=restrict(Path(sys.prefix),package,code,Path.cwd(),gpu)
    try:
        os.listdir(deny)
    except PermissionError:
        controls['host_access']='DENIED'
    else:
        raise RuntimeError('host data visible to policy')
    if sys.flags.no_site:
        prefix = package/'runtime/python'
        if Path(sys.prefix).resolve()!=prefix or Path(sys.executable).resolve().parent!=prefix/'bin':
            raise RuntimeError('interpreter prefix outside the reviewed package')
        sys.path.insert(0,str(prefix/'lib'/('python%d.%d'%sys.version_info[:2])/'site-packages'))
        controls['interpreter']='packaged'
    else:
        controls['interpreter']='host'
    controls['python']=sys.version.split()[0]
    from activelab_check import wire
    from activelab_check.common import read

    def send(meta, payload=b''):
        header=json.dumps(meta,allow_nan=False).encode()
        buf=memoryview(struct.pack('!II',len(header),len(payload))+header+payload)
        while buf:
            n=output.write(buf)
            if not n:
                raise BrokenPipeError
            buf=buf[n:]

    spec=read(package/'manifest.json')
    if spec['kind']=='regression':
        from activelab_check import m3_reference
        m3_reference.PROTOCOL=package/'protocol.json'
        policy=m3_reference.Reference(read(package/'weights/model.json'))
    elif spec['kind'] in ('internal-adapter','example'):
        import importlib.util
        for rel in ('runtime/site-packages','runtime/src','runtime',''):
            sys.path.insert(0,str(package/rel))
        module=importlib.util.spec_from_file_location('approved_policy',package/'policy.py')
        mod=importlib.util.module_from_spec(module)
        module.loader.exec_module(mod)
        policy=mod.make_policy(package/'weights',package/'runtime')
    else:
        raise ValueError('unknown package')
    send(dict(kind='ready',controls=controls))
    src=sys.stdin.buffer
    episode=None
    index=0
    while top:=src.read(8):
        h,n=struct.unpack('!II',top)
        if not 0<h<=4096 or n>wire.OBSERVATION_BYTES+wire.MAX_HEADER+8:
            raise ValueError('invalid request size')
        req=json.loads(src.read(h))
        if req['kind']=='reset' and n==0:
            episode=req['episode_id']
            ack=policy.reset(episode,seed=req['seed'])
            if ack!=dict(episode_id=episode,decision_id=0):
                raise ValueError('invalid reset acknowledgement')
            index=0
            send(dict(kind='reset',**ack))
        elif req['kind']=='predict' and n>0:
            obs=wire.decode_observation(src.read(n))
            if not episode or obs['episode_id']!=episode or obs['decision_id']!=index:
                raise ValueError('wrong request sequence')
            actions=policy.predict(obs)
            send(dict(kind='actions'),wire.encode_reply(actions,obs))
            index+=1
        else:
            raise ValueError('unknown command')


if __name__=='__main__':
    main()
