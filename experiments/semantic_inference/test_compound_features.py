import unittest
from compound_features import component_features


class ComponentTests(unittest.TestCase):
    def test_equivalent_components(self):
        self.assertEqual(component_features(('fordon','reparation'), ('reparation','fordon')), (1,1,1))

    def test_direction(self):
        self.assertEqual(component_features(('fordon','reparation'), ('fordon',)), (.5,1,.5))

    def test_empty_and_invalid(self):
        self.assertEqual(component_features((),()), (0,0,0))
        for bad in (None, 'bil', ['bil'], ('',), (1,)):
            with self.assertRaises(ValueError):
                component_features(bad, ())

    def test_role_collision(self):
        self.assertEqual(component_features(('hund','jaga','katt'), ('katt','jaga','hund')), (1,1,1))
