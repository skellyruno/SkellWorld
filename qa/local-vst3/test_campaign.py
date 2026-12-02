import copy
import json
import unittest
from pathlib import Path
from campaign import check_manifest, validate_report

ROOT=Path(__file__).parent
class CampaignTests(unittest.TestCase):
    def setUp(self):
        self.m=json.loads((ROOT/'skelliere-9463c3e-campaign.json').read_text());self.c=self.m['cases'][0]
        self.report={'status':'passed','exit_code':0,'artifact_sha256':self.m['binary_sha256'],'commit':self.m['commit'],'measurements':{'plugin':self.m['plugin_name'],'rate':self.c['rate'],'block':self.c['block'],'instances':self.c['instances'],'channels':self.c['channels'],'input_seconds':self.c['seconds'],'output_frames_all_instances':self.c['rate']*self.c['seconds']*self.c['instances'],'parameter_fixture':True,'parameter_adapter':'raw-normalized-0.9.23','state_parameter_count':3933,'state_parameter_mismatches':[],'peak':.2,'input_delta_peak':.01,'reported_latency_samples':[0,0]}}
    def test_valid(self):
        self.assertEqual(check_manifest(self.m,ROOT),self.m)
        self.assertEqual(validate_report(self.report,self.c,self.m),[])
    def test_fixture_hash_rejection(self):
        self.c['fixture_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'Fixture hash mismatch'):check_manifest(self.m,ROOT)
    def test_duplicate_case(self):
        self.m['cases'].append(copy.deepcopy(self.c))
        with self.assertRaisesRegex(ValueError,'duplicate'):check_manifest(self.m,ROOT)
    def test_short_output(self):
        self.report['measurements']['output_frames_all_instances']-=1
        self.assertIn('Output frame count mismatch',validate_report(self.report,self.c,self.m))
    def test_missing_or_invalid_signal(self):
        for k,v in [('peak',0),('peak',float('nan')),('peak',2),('input_delta_peak',0)]:
            r=copy.deepcopy(self.report);r['measurements'][k]=v
            self.assertIn('Signal check failed: '+k,validate_report(r,self.c,self.m))
    def test_latency_and_recall(self):
        self.report['measurements']['reported_latency_samples']=[0,1]
        self.report['measurements']['state_parameter_mismatches']=[1]
        f=validate_report(self.report,self.c,self.m);self.assertIn('Latency budget exceeded or missing',f);self.assertIn('State recall mismatch',f)
    def test_wrong_artifact(self):
        self.report['artifact_sha256']='0'*64
        self.assertIn('Module hash mismatch',validate_report(self.report,self.c,self.m))
    def test_unverified_host(self):
        self.report['status']='timeout'
        self.assertIn('Host execution not passed',validate_report(self.report,self.c,self.m))
