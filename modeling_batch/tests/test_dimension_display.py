from dataclasses import replace
from decimal import Decimal as D
from unittest import TestCase
from cad_batch.dimension_display import DisplayEvidence, matches_display

class TestFormatting(TestCase):
    e = DisplayEvidence(measurement=D('12.5'),printed_value=D(13),decimals=0,
                        automatic_placeholder=True,rounding_increment_mm=D(0),linear_factor=D(1))
    def test_auto_rounding(self):
        for a,b in [('12.5','13'),('80.5','81'),('159.30','159'),('148.50','149'),('15.90','16')]:
            self.assertTrue(matches_display(replace(self.e,measurement=D(a),printed_value=D(b))))
    def test_literal_never_passes(self):
        self.assertFalse(matches_display(replace(self.e,automatic_placeholder=False)))
    def test_no_scale_precision_or_step_inference(self):
        for change in [dict(linear_factor=D(2)),dict(rounding_increment_mm=D('.5')),dict(decimals=2),dict(decimals=True),dict(measurement=D('NaN'))]:
            self.assertFalse(matches_display(replace(self.e,**change)))
