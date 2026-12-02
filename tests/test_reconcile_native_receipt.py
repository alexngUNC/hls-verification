"""Exercise file generation and receipt checks without launching an EDA tool."""
import copy
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'flow/common/scripts'))
from reconcile_loads import check_receipt,completion,verify_final,write_rows,read_rows,plan_native


class NativeReceiptTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.run=Path(self.tmp.name);self.out=self.run/'out';self.base=self.out/'load-policy';self.work=self.base/'reconcile'
        for p in (self.work/'before',self.work/'final',self.base/'import',self.run/'flow/scripts',self.out/'reports',self.out/'corners'):p.mkdir(parents=True,exist_ok=True)
        for name in ('reconcile_loads.py','minimum_load.py','rebuild_loads.py','connectivity_graph.py'):shutil.copyfile(ROOT/'flow/common/scripts'/name,self.run/'flow/scripts'/name)
        self.libs=[]
        def cell(name,cap):
            return ('cell('+name+') { area: 1; pin(A) { direction: input; rise_capacitance_range('+str(cap)+','+str(cap)+'); fall_capacitance_range('+str(cap)+','+str(cap)+'); } '
                    'pin(Y) { direction: output; min_capacitance: 0.005; max_capacitance: 0.1; } }')
        text='time_unit: "1ns"; capacitive_load_unit(1,pf);'+''.join(cell(n,c) for n,c in [('BUF',.006),('SINK',.001),('INV_X1',.006),('INV_X2',.003)])
        for i in range(3):
            path=self.run/('corner'+str(i)+'.lib');path.write_text(text);self.libs.append(path)
        row=lambda inst,cell,pin,net:dict(instance=inst,cell=cell,pin=pin,net=net)
        self.core=[]
        for n in ('n','m'):
            self.core.extend([row('d'+n,'BUF','A','p'),row('d'+n,'BUF','Y',n),row('s'+n,'SINK','A',n),row('s'+n,'SINK','Y','z'+n)])
        self.old=[row('FLX_MINLOAD_import_0','INV_X1','A','obsolete-n'),row('FLX_MINLOAD_import_1','INV_X2','A','obsolete-m')]
        self.before=copy.deepcopy(self.core)
        for r,net in zip(self.old,('n','m')):self.before.extend([dict(r,net=net),dict(r,pin='Y',net='')])
        self.ports=[dict(port='P',is_input='1',is_output='0',net='p')]+[dict(port='R'+n,is_input='0',is_output='1',net='z'+n) for n in ('n','m')]
        self.pinfields=['instance','cell','pin','net'];self.portfields=['port','is_input','is_output','net']
        write_rows(self.base/'import/load-plan.tsv',self.old,self.pinfields)
        write_rows(self.work/'before/physical-pins.tsv',self.before,self.pinfields)
        write_rows(self.work/'before/primary-ports.tsv',self.ports,self.portfields)
        command=[sys.executable,str(self.run/'flow/scripts/reconcile_loads.py'),'--plan','--root',str(self.out),'--driver','BUF','--output-load-pf','.02']
        for lib in self.libs:command+=['--library',str(lib)]
        self.command=command
        subprocess.run(command,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.plan=json.loads((self.work/'plan.json').read_text())
        self.final=copy.deepcopy(self.core)
        for r in self.plan['final_loads']:
            self.final.extend([{k:r[k] for k in self.pinfields},dict(instance=r['instance'],cell=r['cell'],pin='Y',net='')])
        self.save_final()
        (self.work/'completed.txt').write_text(completion(self.plan)+'\n')
        (self.run/'configuration.json').write_text(json.dumps(dict(top='TOP',load_policy='reconcile-final')))
        (self.out/'TOP_gen3_pnr.v').write_text('synthetic export binding only')
        for p in [self.out/'reports/drc_gen3.rpt',self.out/'reports/conn_gen3.rpt',*[self.out/'corners'/(c+'.sdf') for c in ('typical','slow','fast')]]:p.write_text('synthetic native evidence binding only')

    def save_final(self,ports=None):
        write_rows(self.work/'final/physical-pins.tsv',self.final,self.pinfields)
        write_rows(self.work/'final/primary-ports.tsv',self.ports if ports is None else ports,self.portfields)

    def test_complete_file_chain_retains_one_replaces_one_and_binds_cached_proof(self):
        self.assertEqual([len(self.plan[k]) for k in ('keep','remove','add','final_loads')],[1,1,1,2])
        proof=verify_final(self.out,'TOP');self.assertTrue(proof['nonload_graph_unchanged'])
        self.assertEqual(check_receipt(self.run),proof)
        (self.out/'corners/fast.sdf').write_text('changed export')
        with self.assertRaisesRegex(ValueError,'input changed'):check_receipt(self.run)

    def test_missing_completion_and_incomplete_final_binding_rejected(self):
        (self.work/'completed.txt').write_text('wrong marker')
        with self.assertRaisesRegex(ValueError,'did not complete'):verify_final(self.out,'TOP')
        (self.work/'completed.txt').write_text(completion(self.plan))
        verify_final(self.out,'TOP');p=self.work/'final/evidence.json';d=json.loads(p.read_text());d['hashes'].pop(next(iter(d['hashes'])));p.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,'Incomplete final'):check_receipt(self.run)

    def test_changed_nonload_wiring_or_primary_ports_rejected(self):
        self.final[0]['net']='other';self.save_final()
        with self.assertRaisesRegex(ValueError,'Non-load connectivity'):verify_final(self.out,'TOP')
        self.final[0]['net']='p';ports=copy.deepcopy(self.ports);ports[0]['port']='different';self.save_final(ports)
        with self.assertRaisesRegex(ValueError,'Primary port graph'):verify_final(self.out,'TOP')

    def test_wrong_load_type_or_consumed_output_rejected(self):
        load=self.plan['final_loads'][0]
        pin=next(r for r in self.final if r['instance']==load['instance'] and r['pin']=='A');pin['cell']='INV_X2';self.save_final()
        with self.assertRaisesRegex(ValueError,'type changed'):verify_final(self.out,'TOP')
        pin['cell']=load['cell'];out=next(r for r in self.final if r['instance']==load['instance'] and r['pin']=='Y');out['net']='p';self.save_final()
        with self.assertRaisesRegex(ValueError,'consumer/port'):verify_final(self.out,'TOP')

    def test_cached_counts_and_restored_inventory_must_match(self):
        verify_final(self.out,'TOP');path=self.work/'final/evidence.json';data=json.loads(path.read_text());data['counts']['keep']+=1;path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'counts'):check_receipt(self.run)
        verify_final(self.out,'TOP');(self.run/'power').mkdir()
        write_rows(self.run/'power/physical-inventory.tsv',[],['instance','cell','area_um2'])
        with self.assertRaisesRegex(ValueError,'Restored physical loads'):check_receipt(self.run)
        loads=[dict(instance=r['instance'],cell=r['cell'],area_um2='1') for r in self.plan['final_loads']]
        write_rows(self.run/'power/physical-inventory.tsv',loads,['instance','cell','area_um2']);check_receipt(self.run)
        write_rows(self.run/'power/physical-inventory.tsv',loads+[loads[0]],['instance','cell','area_um2'])
        with self.assertRaisesRegex(ValueError,'Duplicate restored'):check_receipt(self.run)

    def test_unexpected_load_and_incomplete_plan_binding_rejected(self):
        self.final.extend([dict(instance='FLX_MINLOAD_reconcile_unexpected',cell='INV_X1',pin=pin,net=net) for pin,net in [('A','n'),('Y','')]])
        self.save_final()
        with self.assertRaisesRegex(ValueError,'Owned load set'):verify_final(self.out,'TOP')
        self.final=self.final[:-2];self.save_final()
        path=self.work/'plan.json';data=json.loads(path.read_text());data['hashes'].pop(next(iter(data['hashes'])));path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,'Incomplete reconciliation input'):verify_final(self.out,'TOP')

    def test_cosmetic_net_renaming_is_accepted_by_endpoint_identity(self):
        changed=lambda n:('flattened_'+n) if n else n
        for r in self.final:r['net']=changed(r['net'])
        ports=[dict(r,net=changed(r['net'])) for r in self.ports];self.save_final(ports)
        proof=verify_final(self.out,'TOP');self.assertTrue(proof['desired_load_attachments_match'])
        self.assertEqual(proof['graph_comparison_version'],2);check_receipt(self.run)

    def test_load_attached_to_wrong_net_is_rejected_even_with_unchanged_core(self):
        load=next(r for r in self.plan['final_loads'] if r['net']=='n')
        pin=next(r for r in self.final if r['instance']==load['instance'] and r['pin']=='A')
        pin['net']='m';self.save_final()
        with self.assertRaisesRegex(ValueError,'different functional net'):verify_final(self.out,'TOP')

    def test_planning_requires_distinct_corner_files(self):
        with self.assertRaisesRegex(ValueError,'three distinct'):
            plan_native(self.out,[self.libs[0]]*3,'BUF',.02)

    def test_zero_addition_plan_and_proof(self):
        self.old[1]['cell']='INV_X1'
        for r in self.before:
            if r['instance']==self.old[1]['instance']:r['cell']='INV_X1'
        write_rows(self.base/'import/load-plan.tsv',self.old,self.pinfields)
        write_rows(self.work/'before/physical-pins.tsv',self.before,self.pinfields)
        subprocess.run(self.command,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        self.plan=json.loads((self.work/'plan.json').read_text());self.assertEqual(len(self.plan['add']),0)
        self.assertEqual(len(self.plan['remove']),0);self.assertEqual(len(self.plan['keep']),2)
        self.final=copy.deepcopy(self.before);self.save_final()
        (self.work/'completed.txt').write_text(completion(self.plan))
        verify_final(self.out,'TOP');check_receipt(self.run)
