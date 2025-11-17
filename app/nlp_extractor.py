import re
import spacy
from datetime import datetime
import locale

class FieldExtractor:
    def __init__(self):
        self.nlp = None
        try:
            self.nlp = spacy.load("es_core_news_sm")
            print(" Modelo spaCy cargado correctamente")
        except OSError:
            print("  Modelo spaCy no encontrado. Usando solo reglas basadas.")
        
        try:
            locale.setlocale(locale.LC_ALL, 'es_ES.UTF-8')
        except:
            pass
    
    def extract_fields(self, text):
        """Extrae campos específicos del texto de la factura"""
        
        fields = {
            'nombre_proveedor': self.extract_proveedor(text),
            'numero_factura': self.extract_numero_factura(text),
            'fecha_emision': self.extract_fecha(text),
            'monto_total': self.extract_monto_total(text),
            'impuestos': self.extract_impuestos(text) 
        }
        
        # Mostrar resultados de extracción
        print(" Campos extraídos:")
        for campo, valor in fields.items():
            print(f"   {campo}: {valor}")
        
        return fields
    
    def extract_proveedor(self, text):
        """Extrae el nombre del proveedor"""
        lines = text.split('\n')
        
        # Buscar después de "SEMIAT" y "RIF"
        for i, line in enumerate(lines):
            line_upper = line.upper()
            
            if 'SEMIAT' in line_upper and i + 2 < len(lines):
                potential_proveedor = lines[i + 2].strip()
                if len(potential_proveedor) > 10:
                    return potential_proveedor
            
            # Buscar patrones de farmacia
            if any(word in line_upper for word in ['FARMACIA', 'FARMA', 'FARMACY']):
                return line.strip()
        
        # Buscar líneas en mayúsculas que parezcan nombres de empresa
        for line in lines:
            line_stripped = line.strip()
            if (len(line_stripped) > 15 and 
                line_stripped.isupper() and 
                not any(word in line_stripped for word in ['FACTURA', 'TOTAL', 'FECHA', 'DOCUMENTO', 'CLIENTE'])):
                return line_stripped
        
        return "Proveedor no identificado"
    
    def extract_numero_factura(self, text):
        """Extrae el número de factura"""
        patterns = [
            r'Documento:\s*(\d+)',
            r'Docunento:\s*(\d+)', 
            r'Factura:\s*(\d+)', 
            r'FACTURA:\s*(\d+)',   
            r'N°?\s*Factura[:\s]*(\d+)',
            r'No\.?\s*(\d+)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                numero = match.group(1)
                if len(numero) >= 6:
                    print(f"    Número de factura encontrado: {numero}")
                    return numero
        
        # Búsqueda fallback
        fallback_patterns = [
            r'Documento[:\s]*([A-Z0-9]{6,})',
            r'Factura[:\s]*([A-Z0-9]{6,})'
        ]
        
        for pattern in fallback_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                numero = match.group(1)
                print(f"    Número de factura (fallback): {numero}")
                return numero
        
        return "Número no identificado"
    
    def extract_fecha(self, text):
        """Extrae la fecha de emisión"""
        patterns = [
            r'FECHA:\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'Fecha:\s*(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
            r'(\d{1,2}/\d{1,2}/\d{4})',
            r'(\d{1,2}-\d{1,2}-\d{4})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                fecha_str = match.group(1)
                print(f"    Fecha encontrada: {fecha_str}")
                try:
                    if '/' in fecha_str:
                        day, month, year = map(int, fecha_str.split('/'))
                    elif '-' in fecha_str:
                        day, month, year = map(int, fecha_str.split('-'))
                    
                    if year < 100:
                        year += 2000
                    
                    if 2020 <= year <= 2030 and 1 <= month <= 12 and 1 <= day <= 31:
                        return datetime(year, month, day).date()
                except Exception as e:
                    print(f"    Error parseando fecha {fecha_str}: {e}")
                    continue
        
        return None
    
    def extract_monto_total(self, text):
        """Extrae el monto total"""
        
        # Patrones principales para TOTAL
        patterns = [
            r'TOTAL\s+Bs\s+([\d\.,]+)',
            r'Total\s+Bs\.?\s+([\d\.,]+)',
            r'TOTAL\s+([\d\.,]+)\s+Bs',
            r'Total:\s+Bs\.?\s+([\d\.,]+)',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE | re.DOTALL)
            for match in matches:
                try:
                    if isinstance(match, tuple):
                        match = match[0]
                    
                    monto_str = match.replace('.', '').replace(',', '.')
                    monto = float(monto_str)
                    print(f"    Monto total encontrado: {match} -> {monto}")
                    
                    if 100 <= monto <= 1000000:
                        return monto
                except Exception as e:
                    print(f"    Error parseando monto '{match}': {e}")
                    continue
        
        # Búsqueda de montos con formato específico (ej: 2.804,74)
        print("    Búsqueda específica: montos formateados...")
        montos_formateados = re.findall(r'[\d]{1,3}\.[\d]{3},[\d]{2}', text)
        for monto_str in montos_formateados:
            try:
                monto_clean = monto_str.replace('.', '').replace(',', '.')
                monto = float(monto_clean)
                if 1000 <= monto <= 1000000:
                    print(f"    Monto total (formato específico): {monto}")
                    return monto
            except:
                continue
        
        # Búsqueda fallback: último monto grande
        print("    Búsqueda fallback: último monto grande...")
        montos_encontrados = re.findall(r'Bs\s+([\d\.,]+)', text)
        for monto_str in reversed(montos_encontrados):
            try:
                monto_clean = monto_str.replace('.', '').replace(',', '.')
                monto = float(monto_clean)
                if 1000 <= monto <= 1000000:
                    print(f"    Monto total (fallback): {monto}")
                    return monto
            except:
                continue
        
        return None
    
    def extract_impuestos(self, text):
        """Extrae  IVA """
        
        # Patrones ESPECÍFICOS para IVA
        patterns = [
            r'IVA\s+Bs\s+([\d\.,]+)',          # "IVA Bs 78,47"
            r'IVA\s+[:\s]*Bs\.?\s+([\d\.,]+)', # "IVA: Bs 78,47"
            r'IVA\s+([\d\.,]+)\s*Bs',          # "IVA 78,47 Bs"
            r'Bs\s+([\d\.,]+)\s*IVA',          # "Bs 78,47 IVA"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    if isinstance(match, tuple):
                        match = match[0]
                    
                    # Limpiar y convertir el monto
                    iva_str = match.replace('.', '').replace(',', '.')
                    iva = float(iva_str)
                    print(f"    IVA encontrado: {match} -> {iva}")
                    
                    # Validar que sea un monto razonable de IVA
                    if 1 <= iva <= 100000:
                        return iva
                except Exception as e:
                    print(f"    Error parseando IVA '{match}': {e}")
                    continue
        
        # Búsqueda contextual: buscar líneas que contengan IVA
        print("    Búsqueda contextual: líneas con IVA...")
        lineas = text.split('\n')
        for i, linea in enumerate(lineas):
            linea_upper = linea.upper()
            if 'IVA' in linea_upper and 'IGTF' not in linea_upper:
                print(f"    Línea con IVA: {linea}")
                # Buscar montos en esta línea
                montos = re.findall(r'[\d\.,]+', linea)
                for monto_str in montos:
                    try:
                        monto_clean = monto_str.replace('.', '').replace(',', '.')
                        monto = float(monto_clean)
                        # IVA suele ser un monto razonable
                        if 1 <= monto <= 1000:
                            print(f"    IVA encontrado en línea: {monto}")
                            return monto
                    except:
                        continue
        
        print("    No se encontró IVA")
        return None
    
    def calculate_accuracy(self, extracted_fields, text):
        """Calcula precisión basada en campos extraídos"""
        weights = {
            'nombre_proveedor': 0.2,
            'numero_factura': 0.2,
            'fecha_emision': 0.2,
            'monto_total': 0.3,
            'impuestos': 0.1
        }
        
        weighted_score = 0
        for field, value in extracted_fields.items():
            if value is not None and value != "Proveedor no identificado" and value != "Número no identificado":
                weighted_score += weights.get(field, 0.2)
        
        accuracy = round(weighted_score, 2)
        print(f" Precisión calculada: {accuracy * 100}%")
        return accuracy