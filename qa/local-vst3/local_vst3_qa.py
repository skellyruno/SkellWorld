#!/usr/bin/env python3
"""Skell shared offline build / external VST3 smoke test (Linux).
No package install, Git push, user presets, or private audio upload.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import sys
import time


def run_logged(cmd, log, timeout, env=None):
    """Kill the whole process group on timeout (including GUI/display children)."""
    start = time.monotonic()
    with Path(log).open('wb') as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT,
                             start_new_session=True, env=env)
        try:
            code = p.wait(timeout=timeout)
            status = 'passed' if code == 0 else 'failed'
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            status, code = 'timeout', p.returncode
    return {'status': status, 'exit_code': code,
            'wall_seconds': round(time.monotonic()-start, 3), 'log': str(log)}


def build(args):
    # Only resume a configured tree. Its dependency pins must be checked first.
    cache = Path(args.build_dir).resolve() / 'CMakeCache.txt'
    if not cache.is_file():
        raise SystemExit('No existing CMake cache: configure with verified offline pins first')
    text = cache.read_text()
    if 'FETCHCONTENT_FULLY_DISCONNECTED:BOOL=ON' not in text:
        raise SystemExit('Cache is not fully disconnected; reconfigure using verified offline dependencies')
    out = Path(args.output).resolve(); out.mkdir(parents=True, exist_ok=True)
    result = run_logged(['cmake', '--build', str(cache.parent), '--config', 'Release',
                         '--target', args.target, '--parallel', str(args.jobs)],
                        out/'build.log', args.timeout)
    (out/'build.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    return 0 if result['status']=='passed' else 1


def worker(args):
    import faulthandler
    faulthandler.enable()
    faulthandler.dump_traceback_later(10, repeat=True)
    import numpy as np
    import pedalboard
    from pedalboard import load_plugin
    path = str(Path(args.plugin).resolve())
    print('SCAN', path, flush=True)
    names = pedalboard.VST3Plugin.get_plugin_names_for_file(path)
    print('DISCOVERED', names, flush=True)
    name = args.plugin_name or (names[0] if len(names) == 1 else None)
    if name is None or name not in names:
        raise RuntimeError('Specify an exact discovered plugin class; no silent substitution')
    from raw_pedalboard import raw_construction, snapshot, apply_fixture, restore, compare
    from contextlib import nullcontext
    def create():
        with (raw_construction(pedalboard) if args.raw_normalized else nullcontext()):
            return load_plugin(path, plugin_name=name, initialization_timeout=20)
    plugins = []
    for i in range(args.instances):
        print('CREATE', i, name, flush=True)
        plugins.append(create())
        print('CREATED', i, flush=True)
    print('LOADED', [p.name for p in plugins], flush=True)
    if not all(p.is_effect for p in plugins):
        raise RuntimeError('Effect-only smoke runner; instrument requires MIDI adapter')
    if args.parameters:
        values = json.loads(Path(args.parameters).read_text())
        for p in plugins:
            if args.raw_normalized: apply_fixture(p,values)
            else:
                for k,v in values.items():
                    if k not in p.parameters: raise ValueError('Unknown parameter: '+k)
                    setattr(p,k,v)
    rate, block, channels = args.rate, args.block, args.channels
    t = np.arange(rate, dtype=np.float64)/rate
    x = (.12*np.sin(2*np.pi*220*t)+.035*np.sin(2*np.pi*1091*t)).astype(np.float32)
    audio = np.stack([x]+[-.8*x]*(channels-1))
    if args.audio:
        from pedalboard.io import AudioFile
        with AudioFile(args.audio) as af:
            if af.samplerate != rate:
                raise ValueError('Audio fixture sample rate differs; explicitly resample fixture first')
            audio=af.read(min(af.frames,rate*args.seconds))
        if audio.shape[0] != channels or audio.shape[1] == 0:
            raise ValueError('Fixture channel count or duration invalid')
    states=[bytes(p.raw_state) for p in plugins]
    print('STATE_SAVED', [len(s) for s in states], flush=True)
    if not all(states): raise RuntimeError('Empty host state')
    # Read-back state from a fresh instance, not the in-process source processor.
    p=create()
    if args.raw_normalized:
        before=snapshot(plugins[0]);restore(p,states[0],pedalboard);after=snapshot(p);mismatches=compare(before,after)
    else:
        p.raw_state=states[0]
        before={k:v.raw_value for k,v in plugins[0].parameters.items()}
        after={k:v.raw_value for k,v in p.parameters.items()}
        mismatches=[k for k in before if k not in after or abs(before[k]-after[k])>1e-5]
    if mismatches: raise RuntimeError('State parameter mismatch: '+str(mismatches[:20]))
    del p
    print('STATE_RECALL_PASS', len(before), flush=True)
    elapsed=[]; peak=0.; samples=0; input_delta_peak=0.
    for n in range(args.seconds if not args.audio else 1):
        start=time.perf_counter()
        for p in plugins:
            y=p.process(audio.copy(), rate, buffer_size=block, reset=(n==0))
            if y.ndim!=2 or y.shape[0]!=channels or not 0 < y.shape[1]<=audio.shape[1] or not np.isfinite(y).all():
                raise RuntimeError('Invalid/nonfinite host audio output')
            peak=max(peak,float(np.max(np.abs(y)))); samples+=y.shape[1]
            input_delta_peak=max(input_delta_peak,float(np.max(np.abs(y-audio[:,:y.shape[1]]))))
        elapsed.append(time.perf_counter()-start)
    result={'plugin':plugins[0].name,'host':'Pedalboard '+pedalboard.__version__,
            'rate':rate,'block':block,'channels':channels,'instances':args.instances,
            'input_seconds':len(elapsed)*audio.shape[1]/rate,'output_frames_all_instances':samples,
            'state_parameter_count':len(before),'state_parameter_mismatches':mismatches,
            'peak':peak,'input_delta_peak':input_delta_peak,'parameter_adapter':'raw-normalized-0.9.23' if args.raw_normalized else 'public wrapper','parameter_fixture':bool(args.parameters),'reported_latency_samples':[p.reported_latency_samples for p in plugins],
            'offline_wall_seconds':sum(elapsed),'max_batch_wall_seconds':max(elapsed),
            'scope':'offline effect hosting only; not callback deadline, GUI lifecycle, or DAW validation'}
    faulthandler.cancel_dump_traceback_later()
    print('RESULT',json.dumps(result),flush=True)
    return 0


def binary_module(bundle):
    bundle=Path(bundle).resolve()
    if not bundle.is_dir() or bundle.suffix.lower()!='.vst3':
        raise SystemExit('Expected an actual Linux .vst3 bundle')
    binaries=list(bundle.glob('Contents/x86_64-linux/*.so'))
    if len(binaries)!=1: raise SystemExit('Expected one Linux x64 VST3 module')
    return bundle,binaries[0]


def probe(args):
    bundle,binary=binary_module(args.plugin)
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    juce=Path(args.juce).resolve()
    candidates=[juce/'modules'/m/'format_types/VST3_SDK' for m in
                ('juce_audio_processors_headless','juce_audio_processors')]
    sdk=next((p for p in candidates if (p/'pluginterfaces/vst/ivstcomponent.h').is_file()),None)
    if sdk is None: raise SystemExit('Matching local JUCE VST3 SDK not found')
    src=Path(__file__).with_name('vst3_binary_probe.cpp');exe=out/'vst3_binary_probe'
    build_result=run_logged([args.compiler,'-std=c++17','-O2','-Wall','-Wextra','-I',str(sdk),str(src),'-ldl','-o',str(exe)],out/'compile.log',args.timeout)
    report={'commit':args.commit,'binary_sha256':hashlib.sha256(binary.read_bytes()).hexdigest(),
            'sdk':str(sdk),'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),
            'platform':platform.platform(),'compile':build_result,'cases':[],
            'scope':'default-state single-instance audio component; unpaced calls; not GUI, full chain, state recall, physical DAW, or release acceptance'}
    if build_result['status']=='passed':
        env=os.environ.copy();home=out/'isolated-home';home.mkdir(exist_ok=True)
        env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),XDG_CACHE_HOME=str(home/'cache'))
        for pair in args.case:
            rate,block=map(int,pair.split(':'))
            cmd=[str(exe),str(binary),str(rate),str(block),str(args.seconds)]
            if args.xvfb: cmd=['xvfb-run','-a']+cmd
            log=out/f'probe-{rate}-{block}.log';r=run_logged(cmd,log,args.timeout,env)
            r.update(rate=rate,block=block)
            lines=log.read_text(errors='replace').splitlines()
            evidence=next((x for x in lines if x.startswith('PASS ')),None)
            if evidence: r['evidence']=evidence
            elif r['status']=='passed': r['status']='failed_missing_evidence'
            report['cases'].append(r)
    passed=bool(report['cases']) and all(x['status']=='passed' for x in report['cases'])
    report['status']='passed' if passed else 'failed'
    (out/'probe.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    return 0 if passed else 1


def controller(args):
    bundle,binary=binary_module(args.plugin)
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=False)
    juce=Path(args.juce).resolve()
    sdk=next((p for p in [juce/'modules'/m/'format_types/VST3_SDK' for m in ('juce_audio_processors_headless','juce_audio_processors')] if (p/'pluginterfaces/vst/ivsteditcontroller.h').is_file()),None)
    if sdk is None: raise SystemExit('Matching verified local VST3 SDK required')
    src=Path(__file__).with_name('controller_probe.cpp');exe=out/'controller_probe'
    before=hashlib.sha256(binary.read_bytes()).hexdigest()
    compiled=run_logged([args.compiler,'-std=c++17','-O2','-Wall','-Wextra','-Werror','-I',str(sdk),str(src),'-ldl','-o',str(exe)],out/'compile.log',args.timeout)
    report={'commit':args.commit,'binary_sha256':before,'compile':compiled,'scope':'SDK controller and parameter metadata only; not full host, state, audio or GUI validation','status':'failed'}
    if compiled['status']=='passed':
        env=os.environ.copy(); home=out/'isolated-home';home.mkdir();env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),XDG_CACHE_HOME=str(home/'cache'))
        cmd=[str(exe),str(binary)];cmd=['xvfb-run','-a']+cmd if args.xvfb else cmd
        r=run_logged(cmd,out/'controller.log',args.timeout,env);report['execution']=r
        lines=(out/'controller.log').read_text(errors='replace').splitlines();evidence=next((l for l in lines if l.startswith('PASS ')),None)
        report['last_stage']=lines[-1] if lines else None
        if evidence: report['evidence']=evidence
        if r['status']=='passed' and evidence and hashlib.sha256(binary.read_bytes()).hexdigest()==before: report['status']='passed'
    (out/'controller.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
    return 0 if report['status']=='passed' else 1


def host(args):
    bundle,binary=binary_module(args.plugin)
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy()
    # Test in an isolated HOME to prevent edits to personal presets and projects.
    home=out/'isolated-home';home.mkdir(exist_ok=True)
    env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),XDG_CACHE_HOME=str(home/'cache'))
    cmd=[sys.executable,'-u',str(Path(__file__).resolve()),'_worker',str(bundle),
         '--rate',str(args.rate),'--block',str(args.block),'--channels',str(args.channels),
         '--instances',str(args.instances),'--seconds',str(args.seconds)]
    for name in ('plugin_name','parameters','audio'):
        value=getattr(args,name)
        if value: cmd.extend(['--'+name.replace('_','-'),str(Path(value).resolve()) if name!='plugin_name' else value])
    if args.raw_normalized: cmd.append('--raw-normalized')
    if args.xvfb: cmd=['xvfb-run','-a']+cmd
    result=run_logged(cmd,out/'host.log',args.timeout,env)
    result.update(commit=args.commit,artifact_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                  platform=platform.platform(),host='Pedalboard external binary host')
    for line in (out/'host.log').read_text(errors='replace').splitlines():
        if line.startswith(('SCAN ', 'DISCOVERED ', 'CREATE ', 'CREATED ', 'LOADED ', 'STATE_SAVED ', 'STATE_RECALL_PASS ')): result['last_stage']=line
        if line.startswith('RESULT '): result['measurements']=json.loads(line[7:])
    if result['status']=='passed' and 'measurements' not in result: result['status']='failed_missing_evidence'
    (out/'host.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='passed' else 1


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build');b.add_argument('build_dir');b.add_argument('--target',required=True);b.add_argument('--output',required=True);b.add_argument('--jobs',type=int,choices=range(1,5),default=1);b.add_argument('--timeout',type=int,default=1200)
    p=sub.add_parser('probe');p.add_argument('plugin');p.add_argument('--juce',required=True);p.add_argument('--output',required=True);p.add_argument('--commit',required=True);p.add_argument('--compiler',default='g++');p.add_argument('--case',action='append');p.add_argument('--seconds',type=int,default=3);p.add_argument('--timeout',type=int,default=30);p.add_argument('--xvfb',action='store_true')
    c=sub.add_parser('controller');c.add_argument('plugin');c.add_argument('--juce',required=True);c.add_argument('--output',required=True);c.add_argument('--commit',required=True);c.add_argument('--compiler',default='g++');c.add_argument('--timeout',type=int,default=30);c.add_argument('--xvfb',action='store_true')
    for name in ('host','_worker'):
        h=sub.add_parser(name);h.add_argument('plugin');h.add_argument('--rate',type=int,default=48000);h.add_argument('--block',type=int,default=257);h.add_argument('--channels',type=int,choices=(1,2),default=2);h.add_argument('--instances',type=int,choices=(1,2,4),default=1);h.add_argument('--seconds',type=int,default=5);h.add_argument('--plugin-name');h.add_argument('--parameters');h.add_argument('--audio');h.add_argument('--raw-normalized',action='store_true',help='Use verified 0.9.23 normalized-value adapter with index/name/value fixture')
        if name=='host':
            h.add_argument('--output',required=True);h.add_argument('--commit',required=True);h.add_argument('--timeout',type=int,default=60);h.add_argument('--xvfb',action='store_true')
    args=parser.parse_args()
    if args.command in ('host','_worker') and (args.rate<8000 or args.block<1 or args.seconds<1): parser.error('Invalid rate/block/duration')
    if args.command=='probe':
        args.case=args.case or ['44100:128','48000:257','96000:64','192000:257']
        if any(not c.replace(':','').isdigit() or c.count(':')!=1 for c in args.case): parser.error('Case syntax RATE:BLOCK')
    return {'build':build,'probe':probe,'controller':controller,'host':host,'_worker':worker}[args.command](args)

if __name__=='__main__': sys.exit(main())
