
from typing import Optional

class Usuario:
    def __init__(
        self, 
        id: Optional[str] = None, 
        nombre: str = "", 
        correo: str = "", 
        contrasena: str = "", 
        rol: str = "Usuario",
        habilitado: bool = True
    ):
        self.id = id
        self.nombre = nombre
        self.correo = correo
        self.contrasena = contrasena
        self.rol = rol
        self.habilitado = habilitado
    
    def to_dict(self) -> dict:
        return {
            "ID": self.id,
            "Nombre": self.nombre,
            "Correo": self.correo,
            "Contraseña": self.contrasena,
            "Rol": self.rol,
            "Habilitado": self.habilitado
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> "Usuario":
        fields = data.get("fields", {})
        return cls(
            id=data.get("id"),
            nombre=fields.get("Nombre", ""),
            correo=fields.get("Correo", ""),
            contrasena=fields.get("Contraseña", ""),
            rol=fields.get("Rol", "Usuario"),
            habilitado=fields.get("Habilitado", True)
        )
    
    def is_valid(self) -> tuple[bool, str]:
        if not self.nombre or not self.nombre.strip():
            return False, "El nombre es obligatorio"
        if not self.correo or not self.correo.strip():
            return False, "El correo es obligatorio"
        if not self.rol or not self.rol.strip():
            return False, "El rol es obligatorio"
        return True, ""

