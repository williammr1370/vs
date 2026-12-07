# add_country_column.py
import sys
from app.database import engine
from sqlalchemy import text

def add_country_column():
    try:
        with engine.connect() as conn:
            # Verificar si la columna ya existe
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'monitored_channels' AND column_name = 'channel_country'
            """))
            
            if result.fetchone():
                print("⚠️ La columna 'channel_country' ya existe")
                return
            
            # Agregar la columna
            conn.execute(text(
                "ALTER TABLE monitored_channels ADD COLUMN channel_country VARCHAR(2)"
            ))
            conn.commit()
            print("✅ Columna 'channel_country' agregada exitosamente")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    add_country_column()