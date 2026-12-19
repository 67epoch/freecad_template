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

    def test_child_triplet_does_not_suppress_parent_intake(self):
        parent = "S.1000"
        for suffix in (".01", "-REV01"):
            code = parent + suffix
            archived = [f"{code}.FCStd", f"{code}.FCMacro", f"{code}_轴测.png"]
            with self.subTest(code=code):
                self.assertEqual(decide_delivery(parent, archived).state, Intake.NEW)
                self.assertEqual(decide_delivery(code, archived).state, Intake.COMPLETE)
