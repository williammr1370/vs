# update_neon_schema.py
import os
import psycopg2
from dotenv import load_dotenv
from urllib.parse import urlparse

def run_migration():
    print("--- Iniciando la actualización de la base de datos en Neon ---")
    
    # 1. Cargar la URL de conexión desde tu archivo .env
    load_dotenv()
    database_url = os.getenv("DATABASE_URL")
    
    if not database_url:
        print("❌ Error: No se encontró DATABASE_URL en el archivo .env")
        return

    conn = None
    cur = None
    try:
        # 2. Conectar a Neon usando la URL
        print("📡 Conectando a Neon...")
        conn = psycopg2.connect(database_url)
        cur = conn.cursor()
        print("✅ Conexión exitosa.")

        # 3. Definir los comandos SQL para agregar las columnas
        # Usamos 'IF NOT EXISTS' para que no dé error si la columna ya existe.
        alter_commands = [
            "ALTER TABLE monitored_channels ADD COLUMN IF NOT EXISTS subscriber_count BIGINT DEFAULT 0;",
            "ALTER TABLE monitored_channels ADD COLUMN IF NOT EXISTS total_views BIGINT DEFAULT 0;",
            "ALTER TABLE monitored_channels ADD COLUMN IF NOT EXISTS video_count INTEGER DEFAULT 0;",
        ]
        
        print("🛠️  Ejecutando comandos SQL...")
        for command in alter_commands:
            print(f"Ejecutando: {command}")
            cur.execute(command)
        
        # 4. Guardar los cambios y verificar
        conn.commit()
        print("✅ Cambios guardados exitosamente.")
        
        # 5. (Opcional) Verificar que las columnas se hayan creado
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'monitored_channels' AND column_name IN ('subscriber_count', 'total_views', 'video_count');
        """)
        created_columns = cur.fetchall()
        print("🔍 Columnas verificadas en la tabla:")
        for col in created_columns:
            print(f"   - {col[0]}")

    except Exception as e:
        print(f"❌ Ocurrió un error inesperado: {e}")
        if conn:
            conn.rollback()
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
            print("🔌 Conexión a Neon cerrada.")
        print("--- Proceso finalizado ---")

if __name__ == "__main__":
    run_migration()