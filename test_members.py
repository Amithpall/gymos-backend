import requests
import time
import json

time.sleep(2)  # Give server time to start

# First, create a user/gym and get a token
signup_data = {
    'email': 'testuser2@example.com',
    'password': 'testpass123',
    'first_name': 'Test',
    'last_name': 'User'
}

try:
    # Signup
    r = requests.post('http://localhost:8000/api/auth/register', json=signup_data)
    print(f'Signup Status: {r.status_code}')
    if r.ok:
        data = r.json()
        token = data['access_token']
        print('Token acquired')
        
        # Try to fetch members
        r2 = requests.get('http://localhost:8000/api/members', headers={'Authorization': f'Bearer {token}'})
        print(f'Members fetch status: {r2.status_code}')
        response_data = r2.json()
        if isinstance(response_data, list):
            print(f'Success! Got {len(response_data)} members')
        else:
            print(f'Response: {json.dumps(response_data, indent=2)[:1000]}')
    else:
        print('Signup response:', r.text[:500])
except Exception as e:
    print(f'Error: {e}')
    import traceback
    traceback.print_exc()
