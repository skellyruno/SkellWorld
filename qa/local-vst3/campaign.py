#!/usr/bin/env python3
"""Exact-artifact, repeatable offline effect-host matrix. No network or repo writes."""
import argparse
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from local_vst3_qa import binary_module, run_logged

HEX = re.compile(r'^[0-9a-f]{64}$')
COMMIT = re.compile(r'^[0-9a-f]{40}$')
NAME = re.compile(r'^[a-z0-9][a-z0-9_-]{0,63}$')

def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def check_manifest(m, root):
    require(isinstance(m, dict) and m.get('schema') == 1, 'Unsupported campaign schema')
    require(set(m) == {'schema', 'project', 'commit', 'binary_sha256', 'plugin_name', 'cases'}, 'Unknown/missing manifest field')
    require(isinstance(m['project'], str) and m['project'], 'Missing project')
    require(isinstance(m['commit'], str) and COMMIT.fullmatch(m['commit']), 'Exact commit required')
    require(isinstance(m['binary_sha256'], str) and HEX.fullmatch(m['binary_sha256']), 'Exact module hash required')
    require(isinstance(m['plugin_name'], str) and m['plugin_name'], 'Exact plugin class required')
    require(isinstance(m['cases'], list) and 1 <= len(m['cases']) <= 32, 'Expected 1–32 cases')
    names = set()
    keys = {'id', 'rate', 'block', 'seconds', 'instances', 'channels', 'timeout', 'fixture', 'fixture_sha256', 'state_parameters', 'min_delta_peak', 'max_peak', 'max_latency_samples'}
    for c in m['cases']:
        require(isinstance(c, dict) and set(c) == keys, 'Invalid case keys')
        require(isinstance(c['id'], str) and NAME.fullmatch(c['id']) and c['id'] not in names, 'Invalid or duplicate case ID')
        names.add(c['id'])
        for k,lo,hi in [('rate',8000,384000),('block',1,8192),('seconds',1,600),('instances',1,4),('channels',1,2),('timeout',1,1800),('state_parameters',1,100000),('max_latency_samples',0,1000000)]:
            require(type(c[k]) is int and lo <= c[k] <= hi, 'Invalid '+k)
        require(c['instances'] in (1,2,4), 'Unsupported instance count')
        for k in ('min_delta_peak','max_peak'):
            require(type(c[k]) in (int,float) and math.isfinite(c[k]) and 0 <= c[k] <= 16, 'Invalid '+k)
        require(c['max_peak'] > 0 and c['min_delta_peak'] > 0, 'Active-effect fixture requires positive signal and delta limits')
        require(isinstance(c['fixture'],str), 'Invalid fixture path')
        p = (root / c['fixture']).resolve()
        require(p.is_relative_to(root.resolve()) and p.is_file(), 'Fixture must be a local file beside manifest')
        require(isinstance(c['fixture_sha256'],str) and HEX.fullmatch(c['fixture_sha256']) and digest(p) == c['fixture_sha256'], 'Fixture hash mismatch')
    return m

def validate_report(report, case, manifest):
    errors = []
    def check(ok, why):
        if not ok: errors.append(why)
    if not isinstance(report,dict): return ['Invalid host report']
    check(report.get('status') == 'passed' and report.get('exit_code') == 0, 'Host execution not passed')
    check(report.get('artifact_sha256') == manifest['binary_sha256'], 'Module hash mismatch')
    check(report.get('commit') == manifest['commit'], 'Source label mismatch')
    q = report.get('measurements')
    if not isinstance(q,dict): return errors+['Missing measurements']
    check(q.get('plugin') == manifest['plugin_name'], 'Plugin class mismatch')
    for field in ('rate','block','instances','channels'):
        check(type(q.get(field)) is int and q[field] == case[field], 'Workload mismatch: '+field)
    check(q.get('input_seconds') == case['seconds'], 'Input duration mismatch')
    check(q.get('output_frames_all_instances') == case['rate']*case['seconds']*case['instances'], 'Output frame count mismatch')
    check(q.get('parameter_fixture') is True and q.get('parameter_adapter')=='raw-normalized-0.9.23', 'Fixture/adapter not exercised')
    check(q.get('state_parameter_count') == case['state_parameters'] and q.get('state_parameter_mismatches') == [], 'State recall mismatch')
    for field,lo,hi in [('peak',1e-9,case['max_peak']),('input_delta_peak',case['min_delta_peak'],32)]:
        value = q.get(field)
        check(type(value) in (int,float) and math.isfinite(value) and lo <= value <= hi, 'Signal check failed: '+field)
    lat=q.get('reported_latency_samples')
    check(isinstance(lat,list) and len(lat)==case['instances'] and all(type(x) is int and 0 <= x <= case['max_latency_samples'] for x in lat), 'Latency budget exceeded or missing')
    return errors

def run(args):
    path=Path(args.manifest).resolve()
    m=check_manifest(json.loads(path.read_text()),path.parent)
    bundle,binary=binary_module(args.plugin)
    require(digest(binary)==m['binary_sha256'], 'Module hash does not match manifest; regenerate verified fixture for this binary')
    out=Path(args.output).resolve()
    require(not out.is_relative_to(bundle) and not bundle.is_relative_to(out), 'Evidence must be separate from plugin')
    out.mkdir(parents=True,exist_ok=False)
    report={'schema':1,'project':m['project'],'commit':m['commit'],'binary_sha256':m['binary_sha256'],'manifest_sha256':digest(path),'scope':'Sequential multiple-instance offline Pedalboard effect renders; not real-time deadline, DAW, editor or release verification','cases':[],'status':'failed'}
    def save():
        (out/'campaign.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    for c in m['cases']:
        sub=out/c['id']; fixture=(path.parent/c['fixture']).resolve()
        if digest(binary)!=m['binary_sha256'] or digest(fixture)!=c['fixture_sha256']:
            report['cases'].append({'id':c['id'],'status':'failed','findings':['Binary or fixture changed before case']});save();break
        cmd=[sys.executable,str(Path(__file__).with_name('local_vst3_qa.py')),'host',str(bundle),'--output',str(sub),'--commit',m['commit'],'--plugin-name',m['plugin_name'],'--raw-normalized','--parameters',str(fixture)]
        for field in ('rate','block','seconds','instances','channels','timeout'):
            cmd.extend(['--'+field,str(c[field])])
        if args.xvfb: cmd.append('--xvfb')
        print('CASE',c['id'],flush=True)
        execution=run_logged(cmd,out/(c['id']+'.log'),c['timeout']+15)
        findings=[]; host={}
        try:
            host=json.loads((sub/'host.json').read_text()); findings=validate_report(host,c,m)
        except (OSError,ValueError) as e: findings.append('Missing or invalid host report: '+str(e))
        if execution['status']!='passed':findings.append('Outer execution '+execution['status'])
        if digest(binary)!=m['binary_sha256'] or digest(fixture)!=c['fixture_sha256']:findings.append('Binary or fixture changed during case')
        result={'id':c['id'],'status':'passed' if not findings else 'failed','findings':findings,'execution':execution,'measurements':host.get('measurements',{})}
        report['cases'].append(result);save();print(result['status'],c['id'],findings,flush=True)
    if len(report['cases'])==len(m['cases']) and all(c['status']=='passed' for c in report['cases']):report['status']='passed'
    save();return 0 if report['status']=='passed' else 1

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',required=True);p.add_argument('--plugin',required=True);p.add_argument('--output',required=True);p.add_argument('--xvfb',action='store_true');a=p.parse_args()
    try: return run(a)
    except (OSError,ValueError) as e: print('FAILED:',e,file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
