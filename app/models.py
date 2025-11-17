from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, JSON
from sqlalchemy.sql import func
from app.database import Base

class Factura(Base):
    __tablename__ = "facturas"

    id = Column(Integer, primary_key=True, index=True)
    nombre_proveedor = Column(String, nullable=True)
    numero_factura = Column(String, nullable=True)
    fecha_emision = Column(Date, nullable=True)
    monto_total = Column(Float, nullable=True)
    impuestos = Column(Float, nullable=True)
    estado = Column(String, default="en_proceso")  
    fecha_creacion = Column(DateTime, default=func.now())
    fecha_actualizacion = Column(DateTime, default=func.now(), onupdate=func.now())
    metadatos = Column(JSON)  
    comentarios = Column(Text, nullable=True)
    archivo_original = Column(String)
    
    def to_dict(self):
        return {
            "id": self.id,
            "nombre_proveedor": self.nombre_proveedor,
            "numero_factura": self.numero_factura,
            "fecha_emision": self.fecha_emision.isoformat() if self.fecha_emision else None,
            "monto_total": self.monto_total,
            "impuestos": self.impuestos,
            "estado": self.estado,
            "fecha_creacion": self.fecha_creacion.isoformat(),
            "comentarios": self.comentarios
        }