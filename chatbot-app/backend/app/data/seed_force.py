import pandas as pd
from sqlalchemy import create_engine, text
from app.data.script import TABLES_AND_FILES, DATABASE_URL

engine = create_engine(DATABASE_URL)
with engine.connect() as conn:
    print("Truncating tables...")
    for table in reversed(list(TABLES_AND_FILES.keys())):
        conn.execute(text(f'TRUNCATE TABLE "{table}" CASCADE'))
    conn.commit()
    
    for table_name, file_path in TABLES_AND_FILES.items():
        print(f"Reading {file_path}...")
        df = pd.read_csv(file_path)
        df.columns = map(str.lower, df.columns)
        
        if table_name == 'user':
            if 'role' not in df.columns:
                df['role'] = 'employee'
            if 'employee_name' not in df.columns:
                df['employee_name'] = 'User ' + df['employee_id']
                
        print(f"Inserting into {table_name}...")
        for i in range(0, len(df), 1000):
            df.iloc[i:i+1000].to_sql(table_name, con=conn, if_exists='append', index=False)
        conn.commit()

print("Database fully seeded successfully!")
