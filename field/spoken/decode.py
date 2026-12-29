"""Decode only the supplied synthetic phrases. Keep every waveform in memory."""
import argparse
import contextlib
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODEL = ROOT/'field/audio/pocketsphinx/model/en-us'
WHEEL = ROOT/'field/audio/pocketsphinx-5.0.4-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl'
DIGEST = 'efd1ab4a14560764b4d635f4995994e6d94d6fa70a00f5e38d08418a90ea8547'
VOICES = ('awb','kal','rms','slt')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_models():
    if digest(WHEEL.read_bytes()) != DIGEST:
        raise ValueError('different local wheel')
    for line in (HERE/'model.sha256').read_text().splitlines():
        sha,name=line.split('  ',1)
        if digest((ROOT/name).read_bytes()) != sha:
            raise ValueError('different speech asset')


@contextlib.contextmanager
def offline_library():
    # Use the existing wheel privately for this process. No pip, global install or audio device.
    check_models()
    os.environ["POCKETSPHINX_PATH"]=str(MODEL.parent)
    with tempfile.TemporaryDirectory(dir=HERE) as tmp, zipfile.ZipFile(WHEEL) as w:
        for leaf in ('__init__.py','segmenter.py','_pocketsphinx.cpython-312-x86_64-linux-gnu.so'):
            w.extract('pocketsphinx/'+leaf, tmp)
        sys.path.insert(0,tmp)
        try:
            import pocketsphinx
            assert Path(pocketsphinx.__file__).is_relative_to(tmp)
            yield pocketsphinx
        finally:
            sys.path.remove(tmp)


def scripts():
    return [tuple(line.split('\t')) for line in (HERE/'scripts.tsv').read_text().splitlines()]


def render(words, voice):
    if not re.fullmatch(r'[a-z ]{1,100}',words) or voice not in VOICES:
        raise ValueError('invalid fixture')
    return subprocess.check_output(['ffmpeg','-nostdin','-loglevel','error','-threads','1','-f','lavfi',
                                   '-i',f"flite=text='{words}':voice={voice}",'-ar','16000','-ac','1',
                                   '-f','s16le','pipe:1'],timeout=30)


def decoding(ps,pcm,grammar):
    start = time.perf_counter_ns()
    process = time.process_time_ns()
    d=ps.Decoder(hmm=str(MODEL/'en-us'),dict=str(MODEL/'cmudict-en-us.dict'),
                 lm=None if grammar else str(MODEL/'en-us.lm.bin'),loglevel='ERROR',
                 samprate=16000)
    if grammar:
        d.add_jsgf_string('preview',(HERE/'grammar.tsv').read_text())
        d.activate_search('preview')
    initialized=time.perf_counter_ns()
    d.start_utt()
    d.process_raw(pcm,False,True)
    d.end_utt()
    h=d.hyp()
    stop=time.perf_counter_ns()
    return dict(text=h.hypstr if h else '',ready_ns=initialized-start,decode_ns=stop-initialized,
                cpu_ns=time.process_time_ns()-process)


def sample(ps,uid,voice,words,reverse):
    pcm=render(words,voice)
    out=dict(id=uid,voice=voice,pcm=digest(pcm),samples=len(pcm)//2,grammar_first=reverse)
    for mode in (('grammar','broad') if reverse else ('broad','grammar')):
        out[mode]=decoding(ps,pcm,mode=='grammar')
    return out


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('target',choices=(*VOICES,'pilot'))
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    with offline_library() as ps:
        if args.target=='pilot':
            trial=sample(ps,'test','rms','leave it',False)
            print(trial,ps.Endpointer().frame_bytes)
            return
        if args.output is None:
            raise ValueError('fresh output required')
        with args.output.open('x') as f:
            for i,(uid,_,words) in enumerate(scripts()):
                try:
                    row=sample(ps,uid,args.target,words,bool((i+VOICES.index(args.target))%2))
                except Exception as e:
                    row=dict(id=uid,voice=args.target,failed=type(e).__name__)
                print(json.dumps(row,separators=(',',':')),file=f,flush=True)


if __name__=='__main__':
    main()
