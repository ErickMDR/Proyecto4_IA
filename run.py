import os
import sys
from dotenv import load_dotenv

load_dotenv()

def main():
    print(" Iniciando Sistema de Procesamiento de Facturas IA...")
    
    # Verificar variables cargadas
    print(" Verificando variables de entorno...")
    sg_key = os.getenv('SENDGRID_API_KEY')
    from_email = os.getenv('FROM_EMAIL')
    
    print(f"   SENDGRID_API_KEY: {' Cargada' if sg_key and sg_key.startswith('SG.') else ' No cargada'}")
    print(f"   FROM_EMAIL: {from_email or ' No cargada'}")
    
    # Agregar directorio actual al path
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    try:
        import uvicorn
        from app.main import app
        
        # Crear directorios necesarios
        os.makedirs("uploads", exist_ok=True)
        os.makedirs("instance", exist_ok=True)
        os.makedirs("app/templates", exist_ok=True)
        
        host = "0.0.0.0"
        port = 8001
        
        print(f"\n Servidor disponible en:")
        print(f"   http://localhost:{port}")
        print(f"   http://127.0.0.1:{port}")
        print(f" Documentación API: http://localhost:{port}/docs")
        print("\n  Presiona Ctrl+C para detener el servidor\n")
        
        # Iniciar servidor
        uvicorn.run(
            "app.main:app",
            host=host,
            port=port,
            reload=True,
            log_level="info"
        )
        
    except ImportError as e:
        print(f" Error de importación: {e}")
        
    except Exception as e:
        print(f" Error inesperado: {e}")

if __name__ == "__main__":
    main()