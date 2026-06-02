import sys
sys.stdout.reconfigure(errors='replace')
import psycopg

for pwd in ['postgres', '12345']:
    try:
        conn = psycopg.connect(dbname='smartgreenhouse', user='postgres',
                               password=pwd, host='127.0.0.1', port=5432)
        print(f"[OK] Password '{pwd}' - CONNECTED!")
        conn.close()
        break
    except Exception as e:
        print(f"[FAIL] Password '{pwd}' - {e}")
