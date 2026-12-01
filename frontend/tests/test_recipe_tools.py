import unittest
from frontend.recipe_tools import browse_recipes, chef_stats, achievements


class RecipeToolsTests(unittest.TestCase):
    def setUp(self):
        self.recipes = [
            dict(title='Tomato Soup', description='Warm lunch', difficulty='Beginner', time_limit_seconds=90, base_xp=50, best_stars=3),
            dict(title='Pasta', description='Tomato sauce', difficulty='Advanced', time_limit_seconds=60, base_xp=100, best_stars=2),
            dict(title='Salad', difficulty='Intermediate', time_limit_seconds=30, base_xp=20),
        ]

    def test_search_and_filter(self):
        self.assertEqual(browse_recipes(self.recipes, ' TOMATO  ', 'Advanced'), [self.recipes[1]])
        self.assertEqual(browse_recipes(self.recipes, 'missing'), [])

    def test_sort_does_not_mutate(self):
        self.assertEqual(browse_recipes(self.recipes, order='Shortest time'), self.recipes[::-1])
        self.assertEqual(browse_recipes(self.recipes, order='Highest XP')[0], self.recipes[1])
        self.assertEqual(browse_recipes(self.recipes, order='Name')[0], self.recipes[1])
        self.assertEqual(browse_recipes(self.recipes, order='Difficulty')[1], self.recipes[2])
        self.assertEqual(self.recipes[0]['title'], 'Tomato Soup')

    def test_stats_and_achievements(self):
        stats = chef_stats(self.recipes)
        self.assertEqual(stats, dict(total=3, starred=2, mastered=1, stars=5))
        self.assertEqual([earned for _, earned in achievements(stats)], [True, True, True, False])

    def test_empty_catalog(self):
        self.assertFalse(any(earned for _, earned in achievements(chef_stats([]))))
