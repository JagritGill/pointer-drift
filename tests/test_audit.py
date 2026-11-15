import copy
import itertools
import unittest

from pointer_drift.audit import audit_snapshots


def plan(pointer='/items/0/value',anchor='/items',key='id'):
    return {'version':1,'watches':[{'name':'consumer','pointer':pointer,'array':anchor,'id_key':key}]}


def row(before,after,watch=None):
    return audit_snapshots(before,after,watch or plan())['watches'][0]


class AuditTests(unittest.TestCase):
    def test_same_value_swap_proves_retargeting(self):
        before={'items':[{'id':'a','value':'same'},{'id':'b','value':'same'}]}
        after={'items':list(reversed(before['items']))}
        r=row(before,after)
        self.assertTrue(r['literal']['value_equal']);self.assertEqual(r['binding'],'retargeted')
        self.assertEqual(r['suggested_pointer'],'/items/1/value');self.assertEqual(r['original_after'],'present')
        self.assertEqual(audit_snapshots(before,after,plan())['exit_code'],1)

    def test_retained_identity_changed_value_is_not_binding_failure(self):
        r=audit_snapshots({'items':[{'id':'a','value':True}]},{'items':[{'id':'a','value':1}]},plan())
        self.assertEqual(r['exit_code'],0);self.assertFalse(r['watches'][0]['literal']['value_equal'])
        self.assertIsNone(r['watches'][0]['suggested_pointer'])

    def test_unresolved_literal_with_safe_relocation(self):
        before={'items':[{'id':'x','value':1},{'id':'a','value':1}]}
        r=row(before,{'items':[{'id':'a','value':1}]},plan('/items/1/value'))
        self.assertEqual(r['binding'],'unresolved');self.assertFalse(r['literal']['after_resolved'])
        self.assertEqual(r['suggested_pointer'],'/items/0/value')

    def test_removed_record_field_and_anchor_are_distinct(self):
        before={'items':[{'id':'a','value':1},{'id':'b','value':1}]}
        cases=[({'items':[{'id':'b','value':1}]},'record_removed'),
               ({'items':[{'id':'b','value':1},{'id':'a'}]},'field_removed'),
               ({},'anchor_unresolved')]
        for after,status in cases:
            with self.subTest(status=status):
                r=row(before,after);self.assertEqual(r['original_after'],status)
                self.assertIsNone(r['suggested_pointer']);self.assertIsNone(r['error'])

    def test_missing_duplicate_and_invalid_ids_never_fall_back(self):
        good={'items':[{'id':'a','value':1}]}
        bad=[([{'value':1}],'missing_id'),([{'id':'a','value':1},{'value':2}],'missing_id'),
             ([{'id':'a'},{'id':'a'}],'duplicate_id'),
             ([{'id':1}],'invalid_id'),([{'id':True}],'invalid_id'),([{'id':''}],'invalid_id'),
             ([{'id':'a'*257}],'invalid_id'),([None],'record_not_object')]
        for items,code in bad:
            for side in ('before','after'):
                r=row({'items':items} if side=='before' else good,{'items':items} if side=='after' else good)
                self.assertEqual(r['error'],{'phase':side+'_anchor','code':code})
                self.assertEqual(r['binding'],'unknown');self.assertIsNone(r['suggested_pointer'])

    def test_unresolved_baseline_and_bad_array(self):
        good={'items':[{'id':'a','value':1}]}
        for before,watch,phase in (({},plan(),'before_anchor'),({'items':{}},plan(),'before_anchor'),
                                    (good,plan('/items/1/value'),'before_record'),
                                    (good,plan('/items/00/value'),'before_record'),
                                    (good,plan('/items/0/missing'),'before_field')):
            r=row(before,good,watch);self.assertEqual(r['error']['phase'],phase)
            self.assertIsNone(r['suggested_pointer'])
        self.assertEqual(row(good,{'items':{} })['error']['code'],'anchor_not_array')

    def test_untracked_arrays_on_every_proof_route(self):
        nested={'groups':[{'items':[{'id':'a','value':1}]}]}
        r=row(nested,nested,plan('/groups/0/items/0/value','/groups/0/items'))
        self.assertEqual(r['error'],{'phase':'before_anchor','code':'untracked_array'})
        objects={'groups':{'0':{'items':[{'id':'a','value':1}]}}}
        self.assertEqual(row(objects,nested,plan('/groups/0/items/0/value','/groups/0/items'))['error'],
                         {'phase':'after_anchor','code':'untracked_array'})
        before={'items':[{'id':'a','value':{'0':1}},{'id':'b','value':{'0':1}}]}
        w=plan('/items/0/value/0')
        self.assertEqual(row({'items':[{'id':'a','value':[1]}]},before,w)['error']['phase'],'before_field')
        after={'items':[{'id':'b','value':[1]},{'id':'a','value':{'0':1}}]}
        self.assertEqual(row(before,after,w)['error']['phase'],'literal_field')
        after={'items':[{'id':'b','value':{'0':1}},{'id':'a','value':[1]}]}
        r=row(before,after,w);self.assertEqual(r['error']['phase'],'original_field');self.assertIsNone(r['suggested_pointer'])

    def test_root_array_escaped_keys_and_terminal_containers(self):
        before=[{'i/d':'a','x/y':{'~':None}},{'i/d':'b','x/y':{'~':None}}]
        after=list(reversed(before));r=row(before,after,plan('/0/x~1y/~0','','i/d'))
        self.assertEqual(r['suggested_pointer'],'/1/x~1y/~0');self.assertTrue(r['literal']['value_equal'])
        before={'items':[{'id':'a','value':[1,2]}]}
        self.assertEqual(row(before,before)['binding'],'retained')
        self.assertEqual(row(before,before,plan('/items/0'))['binding'],'retained')

    def test_plan_validation_and_no_mutation(self):
        good={'items':[{'id':'a','value':1}]}; p=plan(); saved=copy.deepcopy((good,p))
        result=audit_snapshots(good,good,p);result['watches'][0]['name']='changed'
        self.assertEqual((good,p),saved)
        for bad in ({}, {'version':True,'watches':p['watches']},{'version':1,'watches':[]},
                    {'version':1,'watches':p['watches']*2},plan('/other/0/value'),plan('/items'),
                    plan('/items/0/value',key=None)):
            with self.subTest(plan=bad),self.assertRaises(ValueError):audit_snapshots(good,good,bad)

    def test_invalid_watch_precedence_over_changed_watch(self):
        before={'items':[{'id':'a','value':1},{'id':'b','value':1}]}; after={'items':list(reversed(before['items']))}
        p=plan();p['watches'].append({'name':'invalid','pointer':'/items/9/value','array':'/items','id_key':'id'})
        result=audit_snapshots(before,after,p)
        self.assertEqual(result['exit_code'],2);self.assertEqual(result['summary'],{'watches':2,'retained':0,'retargeted':1,'unresolved':0,'invalid':1})

    def test_anchor_array_and_watch_bounds(self):
        before={'items':[{'id':'0','value':0}]}
        after={'items':[{'id':str(i),'value':0} for i in range(10_000)]}
        self.assertEqual(row(before,after)['binding'],'retained')
        after['items'].append({'id':'extra','value':0})
        self.assertEqual(row(before,after)['error'],{'phase':'after_anchor','code':'array_limit'})
        p={'version':1,'watches':[{**plan()['watches'][0],'name':'w'+str(i)} for i in range(64)]}
        self.assertEqual(audit_snapshots(before,before,p)['summary']['retained'],64)
        p['watches'].append({**plan()['watches'][0],'name':'extra'})
        with self.assertRaises(ValueError):audit_snapshots(before,before,p)

    def test_exhaustive_relocation_and_field_presence_oracle(self):
        cases=checks=0
        for old_order in itertools.permutations('ABC'):
            before={'items':[{'id':x,'value':'same'} for x in old_order]}
            watches={'version':1,'watches':[{'name':'w'+str(i),'pointer':f'/items/{i}/value','array':'/items','id_key':'id'} for i in range(3)]}
            for length in range(5):
                for order in itertools.permutations('ABCX',length):
                    for mask in range(1<<length):
                        present=[bool(mask & (1<<j)) for j in range(length)]
                        after={'items':[{'id':x,**({'value':'same'} if present[j] else {})} for j,x in enumerate(order)]}
                        report=audit_snapshots(before,after,watches)
                        expected_counts=dict.fromkeys(('retained','retargeted','unresolved'),0)
                        for i,identity in enumerate(old_order):
                            r=report['watches'][i]; resolves=i<length and present[i]
                            binding=('retained' if order[i]==identity else 'retargeted') if resolves else 'unresolved'
                            expected_counts[binding]+=1;self.assertEqual(r['binding'],binding)
                            self.assertEqual(r['literal']['after_resolved'],resolves)
                            self.assertEqual(r['literal']['value_equal'],True if resolves else None)
                            suggestion=None
                            if identity not in order: original='record_removed'
                            else:
                                j=order.index(identity); original='present' if present[j] else 'field_removed'
                                if present[j] and j!=i:suggestion=f'/items/{j}/value'
                            self.assertEqual(r['original_after'],original);self.assertEqual(r['suggested_pointer'],suggestion)
                            self.assertIsNone(r['error']);checks+=1
                        self.assertEqual(report['exit_code'],int(expected_counts['retained']!=3));cases+=1
        self.assertEqual((cases,checks),(3798,11394))
