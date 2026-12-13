import unittest
from asset_search_metadata import metadata
from site_badge_search import decorate


class MetadataCases(unittest.TestCase):
    def test_afterdecals_is_render_order_and_custom_export_replaces_shader(self):
        for effective in ({}, {'type': 'Custom', 'model': 'TIAdd'}):
            result = metadata('Flame', {'tm_exact_shader_resource': 'Dyna_TAdd_AfterDecals'},
                              {'effective': effective, 'native_link': 'Vehicles/Boost_Turbo'})
            self.assertIn('Decal: No', result['description'])
            self.assertNotIn('Decal', result['tags'])

    def test_custom_export_physics_wins_over_original_vehicle(self):
        result = metadata('TM_Experimental_Vehicles_ParticleExhaustCenter_asset',
                          {'tm_collision_source_physics': 'Concrete'},
                          {'effective': {'type': 'Custom', 'model': 'TIAdd'},
                           'collision': {'physics': 'NotCollidable', 'gameplay': 'None'}})
        self.assertIn('Physics: NotCollidable', result['description'])
        self.assertNotIn('Concrete', result['description'])
        self.assertIn('no particle emitter', result['description'])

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
        self.assertEqual(decorate(result), result)


if __name__ == '__main__':
    unittest.main()
