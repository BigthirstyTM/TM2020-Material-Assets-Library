import unittest
from materiallib_uv_indices import normalize, audit


class MaterialUVTests(unittest.TestCase):
    def test_lightmap_only_becomes_slot_zero(self):
        result, edits = normalize('DMaterial(Projected)\n DUvLayer(Lightmap, 1)\n')
        self.assertIn('Lightmap, 0', result)
        self.assertEqual(len(edits), 1)

    def test_valid_mixed_material_is_unchanged(self):
        text = 'DMaterial(Mixed)\n DUvLayer(BaseMaterial, 0)\n DUvLayer(Lightmap, 1)\n'
        self.assertEqual(normalize(text), (text, []))

    def test_slots_are_local_to_each_material(self):
        text = 'DMaterial(A)\n DUvLayer(BaseMaterial, 2)\n DUvLayer(Lightmap, 7)\nDMaterial(B)\n DUvLayer(Lightmap, 3)\n'
        result, _ = normalize(text)
        self.assertTrue(all(r['valid'] for r in audit(result)))
        self.assertEqual(normalize(result), (result, []))

    def test_duplicate_semantics_are_rejected(self):
        with self.assertRaises(ValueError):
            normalize('DMaterial(A) DUvLayer(Lightmap, 0) DUvLayer(Lightmap, 1)')


if __name__ == '__main__':
    unittest.main()
