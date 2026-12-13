import unittest
from asset_search_metadata import metadata
from site_badge_search import decorate
from audit_material_info import audit


class MetadataCases(unittest.TestCase):
    def test_uv_declarations_accept_aligned_materiallib_spacing(self):
        report = audit({'materials': [{'name': 'Projected', 'effective': {'link': 'Projected'}, 'preview_only': False}]},
                       'DMaterial(Projected)\n DUvLayer    (Lightmap, 0)\n', [], {'materials': []})
        fields = report['materials']['Projected']
        self.assertFalse(fields['has_basematerial'])
        self.assertTrue(fields['has_lightmap'])

    def test_afterdecals_is_render_order_and_custom_export_replaces_shader(self):
        for effective in ({}, {'type': 'Custom', 'model': 'TIAdd'}):
            result = metadata('Flame', {'tm_exact_shader_resource': 'Dyna_TAdd_AfterDecals'},
                              {'effective': effective, 'native_link': 'Vehicles/Boost_Turbo'})
            self.assertNotIn('Decal:', result['description'])
            self.assertNotIn('Decal', result['tags'])

    def test_custom_export_physics_wins_over_original_vehicle(self):
        result = metadata('TM_Experimental_Vehicles_ParticleExhaustCenter_asset',
                          {'tm_collision_source_physics': 'Concrete'},
                          {'effective': {'type': 'Custom', 'model': 'TIAdd'},
                           'collision': {'physics': 'NotCollidable', 'gameplay': 'None'}})
        self.assertIn('Physics: NotCollidable', result['description'])
        self.assertNotIn('Concrete', result['description'])
        self.assertIn('Static glow on mesh', result['description'])

    def test_required_uv_fields_match_exported_material_declarations(self):
        for name, base, lightmap in [('TM_CustomBricks_asset', 'No', 'Yes'),
                                     ('TM_Boost_TriggerFX_asset', 'Yes', 'No'),
                                     ('TM_DecoHill_asset', 'Yes', 'Yes')]:
            result = metadata(name, {}, {})['description']
            self.assertIn('HasBasematerial: ' + base, result)
            self.assertIn('HasLightMap: ' + lightmap, result)

    def test_absent_optional_properties_are_omitted_but_assigned_gameplay_stays(self):
        self.assertNotIn('Gameplay:', metadata('No gameplay', {}, {})['description'])
        self.assertNotIn('Decal:', metadata('Ordinary', {}, {})['description'])
        self.assertIn('Decal: Yes', metadata('Decal', {}, {'native_link': 'Stadium/DecalPaint'})['description'])
        self.assertIn('Gameplay: Turbo', metadata('Turbo', {}, {'collision': {'gameplay': 'Turbo'}})['description'])

    def test_trigger_glow_is_documented_and_backface_default_does_not_invent_native_sidedness(self):
        result = metadata('TM_Boost_TriggerFX_asset', {'use_backface_culling': False}, {})
        self.assertIn('Illuminated', result['tags'])
        self.assertIn('Illuminated: Yes', result['description'])
        self.assertNotIn('Two-sided', result['tags'])

    def test_rgb_badge_does_not_claim_alpha_layer_reveal(self):
        result = metadata('RGB', {'tm_asset_effect_badges': '["vertex_paint"]',
                                 'tm_vertex_paint_channels': 'RGB'}, {})
        self.assertIn('Vertex paint RGB', result['tags'])
        self.assertNotIn('Vertex paint Alpha', result['tags'])
        self.assertNotIn('reveal', result['description'])

    def test_missing_physics_is_not_invented(self):
        self.assertIn('Physics: Not specified', metadata('Unknown', {}, {})['description'])

    def test_unknown_icon_cannot_be_published_without_filter(self):
        with self.assertRaises(ValueError):
            metadata('Future', {'tm_asset_effect_badges': '["future_badge"]'}, {})

    def test_page_update_is_idempotent_and_covers_world_and_vertex(self):
        page = '<html><head></head><body><section aria-labelledby="badges-heading"><figure><figcaption><h3><img class="badge-symbol" src="badge-examples/vertex_paint.png">Vertex paint</h3></figcaption></figure></section></body></html>'
        result = decorate(page)
        self.assertIn('Filter:', result)
        self.assertIn('Vertex paint RGB', result)
        self.assertIn('HDRI World Mood', result)
        self.assertIn('Preview only; not included', result)
        self.assertIn('HasBasematerial: Yes', result)
        self.assertNotIn('Gameplay: None', result)
        self.assertNotIn('Decal: No', result)
        self.assertIn('Illuminated', result)
        self.assertEqual(decorate(result), result)


if __name__ == '__main__':
    unittest.main()
