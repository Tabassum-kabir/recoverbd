import asyncio, httpx, json, time

BASE = 'http://127.0.0.1:8000/api/v1'
TIMEOUT = httpx.Timeout(120.0, connect=10.0, read=120.0, write=60.0)


async def reg(c, email, name):
    r = await c.post(f'{BASE}/auth/register', json={
        'email': email, 'password': 'Password123', 'full_name': name,
        'phone': '+88017' + str(int(time.time() * 1000))[-9:]
    })
    r.raise_for_status()
    return r.json()


async def main():
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8000', follow_redirects=True, timeout=TIMEOUT) as c:
        suf = str(int(time.time()))[-6:]
        alice = await reg(c, f'alice_{suf}@test.com', 'Alice')
        bob = await reg(c, f'bob_{suf}@test.com', 'Bob')
        print('alice id:', alice['user']['id'])
        print('bob   id:', bob['user']['id'])
        ta, tb = alice['access_token'], bob['access_token']

        r = await c.post(f'{BASE}/lost-items/', json={
            'title': 'Black leather wallet',
            'description': 'Lost my black leather wallet with student ID near Dhanmondi lake',
            'category': 'wallet_money',
            'brand': 'Chilux', 'color': 'black',
            'lost_district': 'Dhaka', 'lost_division': 'Dhaka',
            'lost_location': 'Dhanmondi Lake',
            'lost_date': '2026-07-08',
            'distinctive_features': 'Has a small tear on the corner'
        }, headers={'Authorization': f'Bearer {ta}'})
        print('lost-item status:', r.status_code, '|', r.text[:200])
        r.raise_for_status()
        lost = r.json()

        r = await c.post(f'{BASE}/found-items/', json={
            'title': 'Black wallet found at Dhanmondi',
            'description': 'Found a black Chilux wallet with student ID near the lake area',
            'category': 'wallet_money',
            'brand': 'Chilux', 'color': 'black',
            'found_district': 'Dhaka', 'found_division': 'Dhaka',
            'found_location': 'Dhanmondi Lake',
            'found_date': '2026-07-09',
            'condition_notes': 'Slightly worn, small tear on corner'
        }, headers={'Authorization': f'Bearer {tb}'})
        print('found-item status:', r.status_code, '|', r.text[:200])
        r.raise_for_status()
        found = r.json()

        print('--- triggering AI matching ---')
        r = await c.post(f'{BASE}/search/match-lost-item/{lost["id"]}',
                         headers={'Authorization': f'Bearer {ta}'})
        print('match status:', r.status_code)
        print('match body:', r.text[:1000])
        r.raise_for_status()

        print('--- listing my matches ---')
        r = await c.get(f'{BASE}/matches/my?skip=0&limit=10',
                        headers={'Authorization': f'Bearer {ta}'})
        print('list status:', r.status_code)
        data = r.json()
        print('matches count:', len(data.get('matches', [])))
        if data.get('matches'):
            m = data['matches'][0]
            print('first match keys:', list(m.keys()))
            print('lost_item:', json.dumps(m.get('lost_item'), indent=2))
            print('found_item:', json.dumps(m.get('found_item'), indent=2))


asyncio.run(main())