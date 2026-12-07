# update_videos_schema.py
import os
import psycopg2
from dotenv import load_dotenv

def run_migration():
    print("--- Actualizando la tabla 'videos' en Neon ---")
    
    load_dotenv()
    database_url = os.getenv("DATABASE_URL")
    
    if not database_url:
        print("❌ Error: No se encontró DATABASE_URL en el archivo .env")
        return

    conn = None
    cur = None
    try:
        print("📡 Conectando a Neon...")
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        print("✅ Conexión exitosa.")

        # Comandos para agregar todas las columnas faltantes
        alter_commands = [
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS description TEXT;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS duration_seconds INTEGER DEFAULT 0;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS dislikes BIGINT DEFAULT 0;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS favorites BIGINT DEFAULT 0;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS category_id VARCHAR(10);",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS tags JSON DEFAULT '[]';",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS privacy_status VARCHAR(20) DEFAULT 'public';",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS embeddable BOOLEAN DEFAULT TRUE;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS made_for_kids BOOLEAN DEFAULT FALSE;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS has_captions BOOLEAN DEFAULT FALSE;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS licensed_content BOOLEAN DEFAULT FALSE;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS live_start_time TIMESTAMP;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS live_end_time TIMESTAMP;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS concurrent_viewers BIGINT DEFAULT 0;",
            "ALTER TABLE videos ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;",
        ]
        
        print("🛠️  Ejecutando comandos SQL...")
        for command in alter_commands:
            print(f"Ejecutando: {command[:60]}...")
            cur.execute(command)
        
        conn.commit()
        print("✅ Cambios guardados exitosamente.")
        
        # Verificar las columnas creadas
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'videos' 
            ORDER BY ordinal_position;
        """)
        columns = cur.fetchall()
        print("🔍 Columnas actuales en la tabla 'videos':")
        for col in columns:
            print(f"   - {col[0]}")

    except Exception as e:
        print(f"❌ Ocurrió un error: {e}")
        if conn:
            conn.rollback()
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
            print("🔌 Conexión cerrada.")
        print("--- Proceso finalizado ---")

if __name__ == "__main__":
    run_migration()