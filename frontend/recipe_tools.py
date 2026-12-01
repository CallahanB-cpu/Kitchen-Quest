DIFFICULTIES = ('Beginner', 'Intermediate', 'Advanced')


def browse_recipes(recipes, query='', difficulty='All difficulties', order='Default'):
    words = query.casefold().split()
    result = [r for r in recipes if
              (difficulty == 'All difficulties' or r.get('difficulty') == difficulty)
              and all(w in f"{r.get('title', '')} {r.get('description', '')}".casefold()
                      for w in words)]
    keys = {
        'Name': lambda r: r.get('title', '').casefold(),
        'Difficulty': lambda r: DIFFICULTIES.index(r['difficulty']) if r.get('difficulty') in DIFFICULTIES else len(DIFFICULTIES),
        'Shortest time': lambda r: r.get('time_limit_seconds', 0),
        'Highest XP': lambda r: -r.get('base_xp', 0),
    }
    return sorted(result, key=keys[order]) if order in keys else result


def chef_stats(recipes):
    stars = [max(0, min(3, r.get('best_stars', 0))) for r in recipes]
    return {'total': len(stars), 'starred': sum(s > 0 for s in stars),
            'mastered': stars.count(3), 'stars': sum(stars)}


def achievements(stats):
    return [('First Star', stats['starred'] >= 1),
            ('Perfect Plate', stats['mastered'] >= 1),
            ('Five Stars', stats['stars'] >= 5),
            ('Recipe Explorer', stats['total'] > 0 and stats['starred'] == stats['total'])]
