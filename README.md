# Sistema de Procesamiento Automático de Facturas con IA

Realizado por: Erick Díaz 
Sistema completo para procesar, extraer y gestionar facturas digitales mediante técnicas de inteligencia artificial y flujos de trabajo automatizados.

##  Características Principales

###  Procesamiento Inteligente
- **OCR Avanzado**: Extracción de texto de imágenes y PDFs usando Tesseract
- **NLP Especializado**: Identificación de campos clave con spaCy y reglas personalizadas
- **Validación Automática**: Verificación de datos extraídos y cálculo de precisión

###  Gestión de Estados
- Base de datos SQLite con SQLAlchemy
- Estados: En Proceso, Aprobado, Rechazado
- Historial completo de transiciones y timestamps

###  Notificaciones Interactivas
- Emails profesionales con diseño responsive
- Botones de acción directa (Aprobar/Rechazar)
- Procesamiento automático de respuestas

###  API REST Completa
- Documentación automática con FastAPI
- Endpoints para upload, consulta y gestión
- Webhooks para integraciones

##  Instalación Rápida

### Prerrequisitos
``bash
# Instalar Tesseract OCR
# Windows: https://github.com/UB-Mannheim/tesseract/wiki

# Instalar Poppler (para PDFs)
# Windows: https://github.com/oschwartz10612/poppler-windows/

###   Configuración
# 1. Clonar y entrar al directorio
cd Proyecto4

# 2. Crear entorno virtual
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Descargar modelo de spaCy
python -m spacy download es_core_news_sm

# 5. Configurar variables de entorno
# Editar archivo .env con tus credenciales

###   Archivo .env
SENDGRID_API_KEY=SG.tu_api_key_real_aqui
FROM_EMAIL=tu_email@dominio.com
BASE_URL=http://localhost:8001
DATABASE_URL=sqlite:///./instance/facturas.db

###   Uso de la aplicación
# Iniciar Servidor
python run.py

# Acceder a la API
Interfaz Web: http://localhost:8001
Documentación API: http://localhost:8001/docs
Subir Facturas: Usar endpoint /api/upload

### Estructura del proyecto
Proyecto4/
├── app/                    # Código de la aplicación
│   ├── main.py            # Servidor FastAPI y endpoints
│   ├── models.py          # Modelos de base de datos
│   ├── database.py        # Configuración SQLAlchemy
│   ├── ocr_processor.py   # Procesamiento OCR con Tesseract
│   ├── nlp_extractor.py   # Extracción de campos con IA
│   ├── email_service.py   # Servicio de emails con SendGrid
│   └── templates/         # Plantillas HTML para emails
├── uploads/               # Facturas subidas (automático)
├── instance/              # Base de datos SQLite
├── facturas_prueba/       # Facturas para testing
└── scripts/               # Utilidades y diagnósticos