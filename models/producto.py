
from datetime import datetime
from typing import Optional

class Producto:
    def __init__(self, id: Optional[str] = None, codigo: str = "", nombre: str = "", descripcion: str = "", 
                 fecha: Optional[str] = None, estado: str = "Disponible", precio: float = 0.0, 
                 stock: int = 0, categoria: str = "", imagen_url: str = ""):
        self.id = id
        self.codigo = codigo
        self.nombre = nombre
        self.descripcion = descripcion
        self.fecha = fecha if fecha else datetime.now().strftime("%Y-%m-%d")
        self.estado = estado
        self.precio = precio
        self.stock = stock
        self.categoria = categoria
        self.imagen_url = imagen_url
    
    def _imagen_attachment(self) -> list[dict] | None:
        url = self.imagen_url.strip() if self.imagen_url else ""
        if url and url.lower().startswith(("http://", "https://", "data:")):
            return [{"url": url}]
        return None

    def to_dict(self) -> dict:
        data = {
            "Nombre": self.nombre,
            "Descripción": self.descripcion,
            "Fecha": self.fecha,
            "Estado": self.estado,
            "Precio": self.precio,
            "Stock": self.stock,
            "Categoría": self.categoria,
        }
        if self.codigo:
            data["Código"] = self.codigo
        imagen_attachment = self._imagen_attachment()
        if imagen_attachment is not None:
            data["Imagen"] = imagen_attachment
        return data
    
    @classmethod
    def from_dict(cls, data: dict) -> "Producto":
        fields = data.get("fields", {})
        imagen_url = ""
        imagen_field = fields.get("Imagen")
        if isinstance(imagen_field, list) and imagen_field:
            first = imagen_field[0]
            imagen_url = first.get("url", "") or first.get("thumbnails", {}).get("large", {}).get("url", "")
        elif isinstance(imagen_field, dict):
            imagen_url = imagen_field.get("url", "") or imagen_field.get("thumbnails", {}).get("large", {}).get("url", "")
        elif isinstance(imagen_field, str):
            imagen_url = imagen_field
        return cls(
            id=data.get("id"),
            codigo=fields.get("Código", ""),
            nombre=fields.get("Nombre", ""),
            descripcion=fields.get("Descripción", ""),
            fecha=fields.get("Fecha", ""),
            estado=fields.get("Estado", "Activo"),
            precio=fields.get("Precio", 0.0),
            stock=fields.get("Stock", 0),
            categoria=fields.get("Categoría", ""),
            imagen_url=imagen_url
        )
    
    def is_valid(self) -> tuple[bool, str]:
        if not self.nombre or not self.nombre.strip():
            return False, "El nombre del producto es obligatorio"
        if not self.categoria or not self.categoria.strip():
            return False, "La categoría es obligatoria"
        if self.precio < 0:
            return False, "El precio no puede ser negativo"
        if self.stock < 0:
            return False, "El stock no puede ser negativo"
        return True, ""

