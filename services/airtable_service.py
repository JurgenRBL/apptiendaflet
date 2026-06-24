
from pyairtable import Table
from typing import List, Optional
from models.producto import Producto
from models.usuario import Usuario
from config import (
    AIRTABLE_TOKEN,
    AIRTABLE_BASE_ID,
    AIRTABLE_TABLE_PRODUCTOS,
    AIRTABLE_TABLE_USUARIOS
)

class AirtableService:
    def __init__(self):
        self.productos_table = Table(AIRTABLE_TOKEN, AIRTABLE_BASE_ID, AIRTABLE_TABLE_PRODUCTOS)
        self.usuarios_table = Table(AIRTABLE_TOKEN, AIRTABLE_BASE_ID, AIRTABLE_TABLE_USUARIOS)
    
    # Métodos para Productos (se mantienen igual)
    def get_all_productos(self) -> List[Producto]:
        try:
            records = self.productos_table.all()
            return [Producto.from_dict(record) for record in records]
        except Exception as e:
            print(f"Error al obtener productos: {e}")
            return []
    
    def get_producto_by_id(self, record_id: str) -> Optional[Producto]:
        try:
            record = self.productos_table.get(record_id)
            return Producto.from_dict(record)
        except Exception as e:
            print(f"Error al obtener producto: {e}")
            return None
    
    def create_producto(self, producto: Producto) -> tuple[bool, str, Optional[Producto]]:
        try:
            data = producto.to_dict()
            record = self.productos_table.create(data)
            return True, "Producto creado exitosamente", Producto.from_dict(record)
        except Exception as e:
            print(f"[DEBUG] create_producto error: {e}", flush=True)
            return False, f"Error al crear producto: {str(e)}", None
    
    def update_producto(self, record_id: str, producto: Producto) -> tuple[bool, str]:
        try:
            data = producto.to_dict()
            self.productos_table.update(record_id, data)
            return True, "Producto actualizado exitosamente"
        except Exception as e:
            print(f"[DEBUG] update_producto error: {e}", flush=True)
            return False, f"Error al actualizar producto: {str(e)}"
    
    def delete_producto(self, record_id: str) -> tuple[bool, str]:
        if not record_id:
            print("[DEBUG] delete_producto llamado sin record_id", flush=True)
            return False, "No se encontró el identificador del producto para eliminar"

        print(f"[DEBUG] delete_producto intentando eliminar record_id={record_id}", flush=True)
        try:
            self.productos_table.delete(record_id)
            return True, "Producto eliminado exitosamente"
        except Exception as e:
            print(f"[DEBUG] Error delete_producto: {str(e)}", flush=True)
            return False, f"Error al eliminar producto: {str(e)}"
    
    def search_productos(self, query: str) -> List[Producto]:
        try:
            all_productos = self.get_all_productos()
            query = query.lower()
            return [
                p for p in all_productos
                if query in p.codigo.lower() or
                   query in p.nombre.lower() or 
                   query in p.descripcion.lower() or 
                   query in p.categoria.lower()
            ]
        except Exception as e:
            print(f"Error al buscar productos: {e}")
            return []
    
    def get_estadisticas(self) -> dict:
        try:
            productos = self.get_all_productos()
            total = len(productos)
            disponibles = sum(p.stock for p in productos)
            agotados = sum(1 for p in productos if p.stock == 0)
            return {
                "total": total,
                "disponibles": disponibles,
                "agotados": agotados
            }
        except Exception as e:
            print(f"Error al obtener estadísticas: {e}")
            return {"total": 0, "disponibles": 0, "agotados": 0}
    
    # Métodos para Usuarios
    def get_usuario_by_correo(self, correo: str) -> Optional[Usuario]:
        try:
            records = self.usuarios_table.all()
            for record in records:
                fields = record.get("fields", {})
                if fields.get("Correo") == correo:
                    return Usuario.from_dict(record)
            return None
        except Exception as e:
            print(f"Error al obtener usuario: {e}")
            return None
    
    def is_usuario_habilitado(self, correo: str) -> tuple[bool, str, Optional[Usuario]]:
        usuario = self.get_usuario_by_correo(correo)
        if not usuario:
            return False, "Usuario no encontrado en Airtable", None
        if not usuario.habilitado:
            return False, "Usuario no está habilitado", None
        return True, "Usuario está habilitado", usuario
    
    def get_all_usuarios(self) -> List[Usuario]:
        try:
            records = self.usuarios_table.all()
            return [Usuario.from_dict(record) for record in records]
        except Exception as e:
            print(f"Error al obtener usuarios: {e}")
            return []
    
    def create_usuario(self, usuario: Usuario) -> tuple[bool, str, Optional[Usuario]]:
        try:
            # Primero verificamos que el correo no exista
            existing = self.get_usuario_by_correo(usuario.correo)
            if existing:
                return False, "Este correo ya está registrado", None
            
            data = {
                "Nombre": usuario.nombre,
                "Correo": usuario.correo,
                "Contraseña": usuario.contrasena,
                "Rol": usuario.rol,
                "Habilitado": usuario.habilitado
            }
            record = self.usuarios_table.create(data)
            return True, "Usuario registrado en Airtable", Usuario.from_dict(record)
        except Exception as e:
            return False, f"Error al crear usuario: {str(e)}", None
    
    # Métodos para productos y duplicados
    def is_producto_duplicado(self, codigo: str, nombre: str, exclude_id: Optional[str] = None) -> tuple[bool, str]:
        try:
            productos = self.get_all_productos()
            for producto in productos:
                if exclude_id and producto.id == exclude_id:
                    continue
                if codigo.strip() and producto.codigo.strip().lower() == codigo.strip().lower():
                    return True, "Ya existe un producto con este código"
                if producto.nombre.strip().lower() == nombre.strip().lower():
                    return True, "Ya existe un producto con este nombre"
            return False, ""
        except Exception as e:
            return False, f"Error al verificar duplicados: {str(e)}"

