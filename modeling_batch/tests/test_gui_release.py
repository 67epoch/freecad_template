import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from cad_batch.gui_release import VisiblePart, _paths, _selected, audit_display

class DisplayReleaseTest(unittest.TestCase):
    def test_target_is_new_and_native(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root/"original.FCStd"
            src.write_bytes(b"source fixture")
            self.assertEqual(_paths(src, root/"release.FCStd")[0], src)
            with self.assertRaises(ValueError):
                _paths(src, src)
            with self.assertRaises(ValueError):
                _paths(src, root/"release.step")
            out = root/"release.FCStd"
            out.touch()
            with self.assertRaises(ValueError):
                _paths(src, out)

    def test_formed_object_must_be_named_and_disjoint(self):
        with self.assertRaises(ValueError):
            _selected(None, VisiblePart(object_name="Body", hidden_objects=("Body",)))
        with self.assertRaises(ValueError):
            _selected(None, VisiblePart(object_name=""))

    def test_hidden_container_blocks_a_visible_child(self):
        parent = SimpleNamespace(Name="Group", ViewObject=SimpleNamespace(Visibility=False),
                                 getParentGeoFeatureGroup=lambda: None,
                                 isDerivedFrom=lambda _: False)
        obj = SimpleNamespace(Name="Child", ViewObject=SimpleNamespace(Visibility=True),
                              getParentGeoFeatureGroup=lambda: parent)
        with patch("cad_batch.gui_release._selected", return_value=(obj, ())):
            with self.assertRaisesRegex(ValueError, "hidden.*container"):
                audit_display(None, VisiblePart(object_name="Child"))

    def test_visible_historical_feature_is_not_the_body_tip(self):
        parent = SimpleNamespace(Name="Body", Tip=object(),
                                 ViewObject=SimpleNamespace(Visibility=True),
                                 getParentGeoFeatureGroup=lambda: None,
                                 isDerivedFrom=lambda t: t == "PartDesign::Body")
        obj = SimpleNamespace(Name="OldTip", ViewObject=SimpleNamespace(Visibility=True),
                              getParentGeoFeatureGroup=lambda: parent)
        with patch("cad_batch.gui_release._selected", return_value=(obj, ())):
            with self.assertRaisesRegex(ValueError, "historical"):
                audit_display(None, VisiblePart(object_name="OldTip"))

if __name__ == "__main__":
    unittest.main()
