import httpx
import asyncio

async def test():
    try:
        async with httpx.AsyncClient() as client:
            # Test valyuta API - oltin ham bor
            r = await client.get('https://cbu.uz/uz/arkhiv-kursov-valyut/json/', timeout=10)
            print(f"Status: {r.status_code}")
            data = r.json()
            
            # Oltin va kumush izlash
            for item in data:
                code = item.get('Ccy', '')
                name = item.get('CcyNm_UZ', '')
                rate = item.get('Rate', '')
                if 'XAU' in code or 'oltin' in name.lower() or 'gold' in name.lower():
                    print(f"Found gold: {code} - {name} - {rate}")
                if 'XAG' in code or 'kumush' in name.lower() or 'silver' in name.lower():
                    print(f"Found silver: {code} - {name} - {rate}")
                    
            print("\nAll codes:", [item.get('Ccy') for item in data])
                    
    except Exception as e:
        print(f"Error: {e}")

asyncio.run(test())
