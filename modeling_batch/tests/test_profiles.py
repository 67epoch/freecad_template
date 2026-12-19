import unittest
from cad_batch.modeling import Line, Figure, Circle, polygon, validate_figure, validate_loop
class ProfileCases(unittest.TestCase):
    def test_rectangle(self):
        validate_figure(Figure(polygon(((0,0),(5,0),(5,3),(0,3)))))
    def test_open(self):
        with self.assertRaisesRegex(ValueError, "gap"):
            validate_loop((Line((0,0),(2,0)),Line((2,0),(2,1))))
    def test_bad_hole(self):
        with self.assertRaisesRegex(ValueError, "hole"):
            validate_figure(Figure(polygon(((0,0),(5,0),(5,3),(0,3))),holes=(Circle((2,2),-1),)))
if __name__=="__main__": unittest.main()
