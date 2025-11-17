from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks, Form, Depends
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from app import models, database
from app.ocr_processor import OCRProcessor
from app.nlp_extractor import FieldExtractor
from app.email_service import EmailService
import os
import json
from datetime import datetime
import shutil

app = FastAPI(title="Sistema de Procesamiento de Facturas IA", 
              description="Sistema automatizado para procesar facturas con IA")

# Crear directorios necesarios
os.makedirs("uploads", exist_ok=True)
os.makedirs("instance", exist_ok=True)

# Montar directorio de uploads para acceso estático
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Crear tablas
models.Base.metadata.create_all(bind=database.engine)

# Inicializar servicios
ocr_processor = OCRProcessor()
field_extractor = FieldExtractor()
email_service = EmailService()

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/api/upload")
async def upload_factura(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    email_aprobador: str = Form(...),
    db: Session = Depends(get_db)
):
    """Endpoint para subir y procesar facturas"""
    
    # Validar tipo de archivo
    allowed_extensions = ['.pdf', '.jpg', '.jpeg', '.png']
    file_ext = os.path.splitext(file.filename)[1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(status_code=400, detail="Formato de archivo no soportado")
    
    # Guardar archivo
    file_path = f"uploads/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        print(f" Procesando archivo: {file.filename}")
        
        # Procesar OCR
        text, ocr_confidence = ocr_processor.process_file(file_path)
        print(f" OCR completado. Confianza: {ocr_confidence}")
        print(f" Texto extraído (primeras 500 chars): {text[:500]}...")
        
        # Extraer campos con NLP
        extracted_fields = field_extractor.extract_fields(text)
        accuracy = field_extractor.calculate_accuracy(extracted_fields, text)
        
        #  SOLUCIÓN COMPLETA: Convertir TODOS los campos a formato serializable
        campos_extraidos_serializable = {}
        campos_extraidos_respuesta = {}
        
        for key, value in extracted_fields.items():
            # Para la base de datos (metadatos)
            if hasattr(value, 'isoformat'):  # Para objetos date
                campos_extraidos_serializable[key] = value.isoformat()
                campos_extraidos_respuesta[key] = value.isoformat()  # Para respuesta también
            else:
                campos_extraidos_serializable[key] = value
                campos_extraidos_respuesta[key] = value
        
        # Crear registro en base de datos
        factura = models.Factura(
            nombre_proveedor=extracted_fields.get('nombre_proveedor'),
            numero_factura=extracted_fields.get('numero_factura'),
            fecha_emision=extracted_fields.get('fecha_emision'),
            monto_total=extracted_fields.get('monto_total'),
            impuestos=extracted_fields.get('impuestos'),
            archivo_original=file_path,
            metadatos={
                "texto_extraido": text[:1000] + "..." if len(text) > 1000 else text,
                "confianza_ocr": ocr_confidence,
                "precision_extraccion": accuracy,
                "campos_extraidos": campos_extraidos_serializable,
                "archivo_original": file.filename
            }
        )
        
        db.add(factura)
        db.commit()
        db.refresh(factura)
        
        print(f" Factura guardada en BD. ID: {factura.id}")
        
        # Enviar email de aprobación en background CON PRECISIÓN
        background_tasks.add_task(
            email_service.send_approval_email,
            factura,
            email_aprobador,
            accuracy
        )
        
        # ✅ SOLUCIÓN: Respuesta JSON completamente serializable
        return JSONResponse(content={
            "id": factura.id,
            "estado": factura.estado,
            "precision_extraccion": accuracy,
            "campos_extraidos": campos_extraidos_respuesta,  # Usar versión serializable
            "metadatos": {
                "confianza_ocr": ocr_confidence,
                "archivo_procesado": file.filename
            },
            "mensaje": "Factura procesada exitosamente. Se ha enviado email de aprobación."
        })
        
    except Exception as e:
        # Limpiar archivo en caso de error
        if os.path.exists(file_path):
            os.remove(file_path)
        print(f" Error procesando factura: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error procesando factura: {str(e)}")

@app.get("/api/facturas/{factura_id}")
def get_factura(factura_id: int, db: Session = Depends(get_db)):
    """Obtener estado de una factura"""
    factura = db.query(models.Factura).filter(models.Factura.id == factura_id).first()
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    
    return factura.to_dict()

@app.get("/api/facturas/{factura_id}/aprobar")
def aprobar_factura(factura_id: int, db: Session = Depends(get_db)):
    """Aprobar una factura - AHORA ACEPTA GET"""
    factura = db.query(models.Factura).filter(models.Factura.id == factura_id).first()
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    
    factura.estado = "aprobado"
    factura.comentarios = "Factura aprobada mediante enlace de email"
    db.commit()
    
    from fastapi.responses import HTMLResponse
    html_content = f"""
    <html>
        <head>
            <title>Factura Aprobada</title>
            <style>
                body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; }}
                .success {{ color: green; font-size: 24px; }}
                .info {{ color: #666; margin: 20px 0; }}
            </style>
        </head>
        <body>
            <div class="success">✅ Factura Aprobada Exitosamente</div>
            <div class="info">ID Factura: {factura_id}</div>
            <div class="info">Proveedor: {factura.nombre_proveedor}</div>
            <div class="info">N° Factura: {factura.numero_factura}</div>
            <div class="info">Monto: Bs {factura.monto_total if factura.monto_total else 'N/A'}</div>
            <br>
            <a href="/">Volver al sistema</a>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.get("/api/facturas/{factura_id}/rechazar") 
def rechazar_factura(
    factura_id: int, 
    comentarios: str = "Rechazado desde enlace de email", 
    db: Session = Depends(get_db)
):
    """Rechazar una factura - AHORA ACEPTA GET"""
    factura = db.query(models.Factura).filter(models.Factura.id == factura_id).first()
    if not factura:
        raise HTTPException(status_code=404, detail="Factura no encontrada")
    
    factura.estado = "rechazado"
    factura.comentarios = comentarios
    db.commit()

    from fastapi.responses import HTMLResponse
    html_content = f"""
    <html>
        <head>
            <title>Factura Rechazada</title>
            <style>
                body {{ font-family: Arial, sans-serif; text-align: center; padding: 50px; }}
                .warning {{ color: orange; font-size: 24px; }}
                .info {{ color: #666; margin: 20px 0; }}
            </style>
        </head>
        <body>
            <div class="warning">❌ Factura Rechazada</div>
            <div class="info">ID Factura: {factura_id}</div>
            <div class="info">Proveedor: {factura.nombre_proveedor}</div>
            <div class="info">N° Factura: {factura.numero_factura}</div>
            <div class="info">Comentarios: {comentarios}</div>
            <br>
            <a href="/">Volver al sistema</a>
        </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/api/facturas")
def listar_facturas(db: Session = Depends(get_db)):
    """Listar todas las facturas"""
    facturas = db.query(models.Factura).order_by(models.Factura.fecha_creacion.desc()).all()
    return [factura.to_dict() for factura in facturas]

@app.get("/")
def read_root():
    return {"message": " Servidor funcionando!", "status": "active"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)