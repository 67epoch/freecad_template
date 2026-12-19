from dataclasses import replace
from unittest import TestCase
from cad_batch.section_agreement import SectionEvidence, verify_section_agreement as verify
class TestSection(TestCase):
    s=SectionEvidence(source='A',wall_mm=5,inside_radius_mm=5,outside_radius_mm=10)
    def test_independent_agreement(self):
        self.assertFalse(verify(thickness_mm=5,radius_mm=5,observations=(self.s,replace(self.s,source='B'))))
    def test_wrong_title_values(self):
        self.assertEqual(len(verify(thickness_mm=5,radius_mm=5,observations=(replace(self.s,wall_mm=6,inside_radius_mm=6,outside_radius_mm=12),))),2)
    def test_invalid_gap(self):
        self.assertTrue(verify(thickness_mm=5,radius_mm=5,observations=(replace(self.s,outside_radius_mm=11),)))
    def test_no_evidence_or_repeated(self):
        for a in [(),(self.s,self.s),(replace(self.s,source=''),)]:
            self.assertTrue(verify(thickness_mm=5,radius_mm=5,observations=a))
    def test_numeric_not_manufacturing(self):
        with self.assertRaises(ValueError):
            verify(thickness_mm=5,radius_mm=5,observations=(self.s,),numeric_tol_mm=1)
