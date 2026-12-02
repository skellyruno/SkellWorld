#!/usr/bin/env python3
"""Isolated real REAPER state-test launcher; no silent DAW substitutes or license bypass.
Requires a separately obtained legitimate REAPER binary and prepared disposable resource
profile with VST3 scan path restricted to the test bundle and dummy audio device.
"""
import argparse, hashlib, json, os, shutil, sys
from pathlib import Path
from local_vst3_qa import binary_module, run_logged

def literal(s):
    # Lua long brackets do not interpret backslashes; choose delimiter absent from value.
    for n in range(1, 32):
        delim='='*n
        if ']'+delim+']' not in s:
            return '['+delim+'['+s+']'+delim+']'
    raise ValueError('Cannot encode config string')

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--reaper',type=Path,required=True);p.add_argument('--profile',type=Path,required=True,help='Prepared disposable REAPER resource profile directory; copied, never modified')
    p.add_argument('--plugin',required=True);p.add_argument('--commit',required=True);p.add_argument('--fx-name',required=True);p.add_argument('--param-name',required=True);p.add_argument('--param-index',type=int,required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--timeout',type=int,default=90);p.add_argument('--xvfb',action='store_true');a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    bundle,binary=binary_module(a.plugin);exe=a.reaper.resolve();profile=a.profile.resolve()
    report={'status':'blocked','commit':a.commit,'binary_sha256':sha(binary),'scope':'REAPER FX insertion, parameter and fresh-track state recall, project save; not audio or physical DAW validation'}
    if not exe.is_file() or not os.access(exe,os.X_OK):report['reason']='REAPER executable not available'
    elif not (profile/'reaper.ini').is_file():report['reason']='Prepared disposable REAPER profile missing'
    elif out.is_relative_to(profile) or profile.is_relative_to(out):report['reason']='Output and profile must be separate'
    elif a.param_index<0 or a.timeout<1:report['reason']='Invalid workload'
    else:
        resource=out/'resource';shutil.copytree(profile,resource)
        home=out/'home';home.mkdir();env=os.environ.copy();env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_DATA_HOME=str(home/'data'),XDG_CACHE_HOME=str(home/'cache'))
        # Store only the supplied plugin in the isolated user's VST3 directory.
        vst=home/'.vst3';vst.mkdir();copied=vst/bundle.name;shutil.copytree(bundle,copied)
        _,copy_binary=binary_module(copied)
        if sha(copy_binary)!=report['binary_sha256']:raise RuntimeError('Copied plugin hash mismatch')
        cfg=out/'config.lua';result=out/'reaper-result.log';project=out/'qa.rpp'
        cfg.write_text('return {fx_name='+literal(a.fx_name)+',param_name='+literal(a.param_name)+',param_index='+str(a.param_index)+',report='+literal(str(result))+',project='+literal(str(project))+'}\n')
        env['SKELL_REAPER_QA_CONFIG']=str(cfg)
        cmd=[str(exe),'-newinst','-nosplash','-cfgfile',str(resource/'reaper.ini'),str(Path(__file__).with_name('reaper_smoke.lua').resolve())]
        if a.xvfb:cmd=['xvfb-run','-a']+cmd
        run=run_logged(cmd,out/'reaper-console.log',a.timeout,env);report['execution']=run;report['reaper_sha256']=sha(exe)
        lines=result.read_text(errors='replace').splitlines() if result.is_file() else []
        report['evidence']=lines
        if run['status']=='passed' and any(l.startswith('PASS host=REAPER ') for l in lines) and not any(l.startswith('FAIL ') for l in lines) and project.is_file() and sha(binary)==report['binary_sha256'] and sha(copy_binary)==report['binary_sha256']:
            report['status']='passed';report['project_sha256']=sha(project)
        else:report['status']='failed';report['reason']='No valid real REAPER pass evidence; inspect logs'
    (out/'reaper.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2));return 0 if report['status']=='passed' else 1
if __name__=='__main__':sys.exit(main())
