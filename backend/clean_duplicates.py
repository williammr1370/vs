# clean_duplicates.py
import os
from dotenv import load_dotenv
from app.database import SessionLocal
from app import models

load_dotenv()

def clean_duplicates():
    db = SessionLocal()
    
    # Encontrar duplicados por channel_id (si existe)
    from sqlalchemy import func
    
    # Método 1: Por channel_id
    duplicates_by_id = db.query(
        models.MonitoredChannel.channel_id,
        func.count(models.MonitoredChannel.id).label('count')
    ).filter(
        models.MonitoredChannel.channel_id.isnot(None)
    ).group_by(
        models.MonitoredChannel.channel_id
    ).having(
        func.count(models.MonitoredChannel.id) > 1
    ).all()
    
    for dup in duplicates_by_id:
        channel_id = dup[0]
        print(f"📹 Duplicados encontrados para channel_id: {channel_id}")
        
        # Obtener todos los registros de este canal
        channels = db.query(models.MonitoredChannel).filter(
            models.MonitoredChannel.channel_id == channel_id
        ).order_by(models.MonitoredChannel.created_at).all()
        
        # Mantener el primero (más antiguo), eliminar los demás
        keep = channels[0]
        to_delete = channels[1:]
        
        print(f"  Manteniendo: ID {keep.id} (creado {keep.created_at})")
        for ch in to_delete:
            print(f"  Eliminando duplicado: ID {ch.id} (creado {ch.created_at})")
            db.delete(ch)
    
    # Método 2: Por channel_url (si no tienen channel_id)
    duplicates_by_url = db.query(
        models.MonitoredChannel.channel_url,
        func.count(models.MonitoredChannel.id).label('count')
    ).group_by(
        models.MonitoredChannel.channel_url
    ).having(
        func.count(models.MonitoredChannel.id) > 1
    ).all()
    
    for dup in duplicates_by_url:
        channel_url = dup[0]
        print(f"🔗 Duplicados encontrados para URL: {channel_url}")
        
        channels = db.query(models.MonitoredChannel).filter(
            models.MonitoredChannel.channel_url == channel_url
        ).order_by(models.MonitoredChannel.created_at).all()
        
        keep = channels[0]
        to_delete = channels[1:]
        
        print(f"  Manteniendo: ID {keep.id}")
        for ch in to_delete:
            print(f"  Eliminando duplicado: ID {ch.id}")
            db.delete(ch)
    
    db.commit()
    
    # Verificar resultado final
    remaining = db.query(models.MonitoredChannel).all()
    print(f"\n✅ Limpieza completada. {len(remaining)} canales únicos en la base de datos:")
    for ch in remaining:
        print(f"   - ID: {ch.id}, Nombre: {ch.channel_name}, URL: {ch.channel_url}")
    
    db.close()

if __name__ == "__main__":
    clean_duplicates()