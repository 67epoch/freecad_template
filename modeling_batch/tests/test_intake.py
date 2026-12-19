from unittest import TestCase
from cad_batch.intake import Intake, decide_delivery


class IntakeCases(TestCase):
    def test_exact_and_complete(self):
        names=["A.1.FCStd","A.1.FCMacro","A.1_轴测.png","A.10.FCStd"]
        self.assertEqual(decide_delivery("A.1", names).state,Intake.COMPLETE)
        self.assertEqual(decide_delivery("A.2", names).state,Intake.NEW)
        self.assertEqual(decide_delivery("A.10", names).state,Intake.PARTIAL)

    def test_quarantine_or_collision(self):
        self.assertEqual(decide_delivery("A",["【待核勿用】A.FCStd"]).state,Intake.HOLD)
        self.assertEqual(decide_delivery("A",["A.FCStd","A.FCStd"]).state,Intake.HOLD)
