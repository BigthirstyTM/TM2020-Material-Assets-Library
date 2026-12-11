import unittest
from native_bitmap_array import select_image


class NamedArrayTests(unittest.TestCase):
    def test_named_layer_wins_over_first_layer(self):
        array = dict(arraySuffix='_D', namedRefs=[
            dict(name='ImageArrayFids[0]', file=r'Texture\Image\Lake_D.dds'),
            dict(name='ImageArrayFids[2]', file=r'Texture\Image\Grass_D.dds')])
        self.assertEqual(select_image('Grass', array), r'Texture\Image\Grass_D.dds')

    def test_missing_and_ambiguous_layers_fail_closed(self):
        array = dict(arraySuffix='_N', namedRefs=[])
        for selector in ['', 'first-layer-preview', 'Missing']:
            with self.assertRaises(ValueError):
                select_image(selector, array)
        array['namedRefs'] = [dict(name='ImageArrayFids[0]', file='Grass_N.dds'),
                              dict(name='ImageArrayFids[1]', file='Grass_N.dds')]
        with self.assertRaises(ValueError):
            select_image('Grass', array)

    def test_channel_suffix_is_respected(self):
        array = dict(arraySuffix='_HX2', namedRefs=[
            dict(name='ImageArrayFids[0]', file='Dirt_X2.dds'),
            dict(name='ImageArrayFids[1]', file='Dirt_HX2.dds')])
        self.assertEqual(select_image('Dirt', array), 'Dirt_HX2.dds')


if __name__ == '__main__':
    unittest.main()
