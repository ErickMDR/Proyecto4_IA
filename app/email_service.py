from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
import os
from jinja2 import Template
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

class EmailService:
    def __init__(self):
        self.sg_api_key = os.getenv('SENDGRID_API_KEY')
        self.from_email = os.getenv('FROM_EMAIL')
        self.base_url = os.getenv('BASE_URL', 'http://localhost:8001')
        
        print(f" Configuración EmailService:")
        print(f"   API Key presente: {'' if self.sg_api_key and 'SG.' in self.sg_api_key else '❌'}")
        print(f"   FROM_EMAIL: {self.from_email}")
        print(f"   BASE_URL: {self.base_url}")
        
        if not self.sg_api_key or "SG." not in self.sg_api_key:
            print(" MODO SIMULACIÓN: API Key no válida")
        else:
            print(" MODO REAL: SendGrid configurado")
    
    def load_email_template(self):
        """Carga la plantilla HTML desde archivo"""
        try:
            with open('app/templates/email_template.html', 'r', encoding='utf-8') as file:
                return file.read()
        except FileNotFoundError:
            print(" Plantilla email no encontrada, usando fallback")
            return self.get_fallback_template()
    
    def get_fallback_template(self):
        """Plantilla de respaldo"""
        return """
        <!DOCTYPE html>
        <html>
        <body>
            <h2>Factura Pendiente de Aprobación</h2>
            <p><strong>Proveedor:</strong> {{ factura.nombre_proveedor }}</p>
            <p><strong>N° Factura:</strong> {{ factura.numero_factura }}</p>
            <p><strong>Monto Total:</strong> Bs {{ "%.2f"|format(factura.monto_total) if factura.monto_total else 'No identificado' }}</p>
            <p><strong>Impuestos:</strong> Bs {{ "%.2f"|format(factura.impuestos) if factura.impuestos else 'No identificado' }}</p>
            <div>
                <a href="{{ approve_url }}">✅ Aprobar Factura</a>
                <a href="{{ reject_url }}">❌ Rechazar Factura</a>
            </div>
        </body>
        </html>
        """
    
    def create_email_template(self, factura, precision=None):
        """Crea plantilla HTML para el email"""
        template_str = self.load_email_template()
        template = Template(template_str)
        
        approve_url = f"{self.base_url}/api/facturas/{factura.id}/aprobar"
        reject_url = f"{self.base_url}/api/facturas/{factura.id}/rechazar"
        fecha_actual = datetime.now().strftime("%d/%m/%Y %H:%M")
        
        return template.render(
            factura=factura,
            approve_url=approve_url,
            reject_url=reject_url,
            precision=precision,
            fecha_actual=fecha_actual
        )
    
    def send_approval_email(self, factura, to_email, precision=None):
        """Envía email de aprobación con logs detallados"""
        print(f" INICIANDO ENVÍO DE EMAIL:")
        print(f"   Para: {to_email}")
        print(f"   Factura ID: {factura.id}")
        print(f"   Proveedor: {factura.nombre_proveedor}")
        
        try:
            html_content = self.create_email_template(factura, precision)
            print(" Plantilla de email creada correctamente")
            
            # Verificar configuración
            if not self.sg_api_key or "SG." not in self.sg_api_key:
                print(" MODO SIMULACIÓN - Email NO enviado (API Key inválida)")
                print(f"   Asunto: Factura {factura.numero_factura} - {factura.nombre_proveedor}")
                print(f"   Enlace Aprobar: {self.base_url}/api/facturas/{factura.id}/aprobar")
                print(f"   Enlace Rechazar: {self.base_url}/api/facturas/{factura.id}/rechazar")
                print(" Para emails reales: Configura SENDGRID_API_KEY en .env")
                return True
            
            # MODO REAL - Envío con SendGrid
            subject = f'Factura {factura.numero_factura} - {factura.nombre_proveedor}'
            
            print(f" Preparando envío REAL con SendGrid...")
            print(f"   Asunto: {subject}")
            print(f"   Desde: {self.from_email}")
            print(f"   Hacia: {to_email}")
            
            message = Mail(
                from_email=self.from_email,
                to_emails=to_email,
                subject=subject,
                html_content=html_content
            )
            
            print(" Inicializando cliente SendGrid...")
            sg = SendGridAPIClient(self.sg_api_key)
            
            print(" Enviando email...")
            response = sg.send(message)
            
            print(f" Respuesta de SendGrid: {response.status_code}")
            
            if response.status_code == 202:
                print(f" Email enviado exitosamente a: {to_email}")
                print(f"   ID Factura: {factura.id}")
                print(f"   Proveedor: {factura.nombre_proveedor}")
                print(f"   Monto: Bs {factura.monto_total}")
                return True
            else:
                print(f" Error de SendGrid. Código: {response.status_code}")
                print(f"   Body: {response.body}")
                print(f"   Headers: {response.headers}")
                return False
                
        except Exception as e:
            print(f" Error enviando email: {e}")
            import traceback
            print(f" Traceback completo:")
            traceback.print_exc()
            return False