import unittest
from run_layout_policy import run

def fixture():
    m=dict(id='A',feature_id='hole1',role='diameter',text='⌀8',initial_view='front',font_mm=3.5)
    d=dict(id='A',feature_id='hole1',role='diameter',view='front',source='source_drawing',source_ref='TEST ONLY / page 1',text='⌀8',model_mm=8.)
    def offer(n,stage,x):
        return dict(stage=stage,feature_id='hole1',role='diameter',text='⌀8',view='front',font_mm=3.5,
                    placement=dict(name=n,box=((x,4),(x+2,4),(x+2,5),(x,5)),leaders=[],arrows=[]),anchor_proof='fixture projection')
    s=dict(id='A4',stage='PREFERRED',frame=[0,0,30,30],sheet_format='A4',
           keepouts=[dict(id='protected',kind='notes',polygon=((2,2),(8,2),(8,8),(2,8)))],
           candidates={'A':[offer('hits notes','PREFERRED',3),offer('clear lane','SAME_SIDE_NEW_LANE',12)]})
    return dict(schema='techdraw-planning/v1',dimensions=[d],meaning=[m],sheets=[s],approved_formats=['A4'])

class Adapter(unittest.TestCase):
    def test_reports_which_level_selected_and_does_not_claim_rendered_pass(self):
        r=run(fixture())
        self.assertTrue(r['passed'])
        self.assertEqual((r['phase'],r['stage']),('layout_plan_only','SAME_SIDE_NEW_LANE'))
    def test_does_not_pass_guessed_dimensions(self):
        q=fixture();q['dimensions'][0]['source']='model_guess'
        self.assertEqual(run(q)['phase'],'dimension_integrity')
    def test_payload_cannot_change_approved_text(self):
        q=fixture();q['meaning'][0]['text']='⌀9'
        with self.assertRaises(ValueError):run(q)
    def test_no_safe_position_reports_failure(self):
        q=fixture();q['sheets'][0]['candidates']['A'].pop()
        r=run(q)
        self.assertFalse(r['passed'])
        self.assertEqual(r['phase'],'layout')
