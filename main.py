
import flet as ft
import re
from pathlib import Path
from services.firebase_auth import FirebaseAuthService
from services.airtable_service import AirtableService
from models.producto import Producto
from models.usuario import Usuario
from config import (
    COLOR_PRIMARIO,
    COLOR_FONDO,
    COLOR_TEXTO,
    COLOR_EXITO,
    COLOR_BLANCO,
    COLOR_ERROR,
    COLOR_GRIS_600
)

# Ruta del logo local
def find_logo_path() -> Path | None:
    base_dir = Path(__file__).resolve().parent
    candidates = [
        base_dir / "assets" / "iconos" / "neyzan.png",
        base_dir / "assets" / "icons" / "neyzan.png",
        base_dir / "assets" / "iconos" / "logo.png",
        base_dir / "assets" / "icons" / "logo.png",
    ]
    for path in candidates:
        if path.exists():
            return path
    return None

# Funciones auxiliares
def validar_correo(correo: str) -> bool:
    patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(patron, correo) is not None

def validar_contrasena(contrasena: str) -> tuple[bool, str]:
    if len(contrasena) < 6:
        return False, "La contraseña debe tener al menos 6 caracteres"
    if len(contrasena) > 20:
        return False, "La contraseña no puede exceder 20 caracteres"
    # Verificamos que tenga al menos un número y una letra
    tiene_numero = any(c.isdigit() for c in contrasena)
    tiene_letra = any(c.isalpha() for c in contrasena)
    if not tiene_numero or not tiene_letra:
        return False, "La contraseña debe incluir al menos una letra y un número"
    return True, ""

class App:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Inventario"
        self.page.theme_mode = ft.ThemeMode.LIGHT
        self.page.window_width = 1400
        self.page.window_height = 900
        self.page.bgcolor = COLOR_FONDO
        self.page.padding = 0
        self.page.spacing = 0
        
        # Inicializar servicios
        self.auth_service = FirebaseAuthService()
        self.airtable_service = AirtableService()
        
        # Estado
        self.selected_index = 0
        self.is_logged_in = False
        self.user_email = ""
        self.current_user: Usuario = None
        self.is_registration_mode = False
        
        # Variables del login/registro
        self.email_field = None
        self.password_field = None
        self.confirm_password_field = None
        self.name_field = None
        self.role_field = None
        self.error_text = None
        self.loading = None
        self.login_btn = None
        
        # Variables de productos
        self.productos_list = []
        self.productos_table = None
        self.search_field = None
        self.form_nombre = None
        self.form_descripcion = None
        self.form_estado = None
        self.form_precio = None
        self.form_stock = None
        self.form_categoria = None
        self.editing_producto_id = None
        
        # Iniciar
        self.show_login()
    
    def show_login(self):
        self.is_logged_in = False
        self.is_registration_mode = False
        self.page.clean()
        
        # Campos (responsive width)
        self.email_field = ft.TextField(
            label="Correo electrónico",
            border_radius=12,
            filled=True,
            expand=True
        )
        
        self.password_field = ft.TextField(
            label="Contraseña",
            password=True,
            can_reveal_password=True,
            border_radius=12,
            filled=True,
            expand=True
        )
        
        self.confirm_password_field = None
        self.name_field = None
        self.role_field = None
        
        self.error_text = ft.Text("", color=COLOR_ERROR, size=12, text_align=ft.TextAlign.CENTER)
        
        self.loading = ft.ProgressRing(width=24, height=24, visible=False)
        
        def login_click(e):
            self.handle_login()
        
        self.login_btn = ft.FilledButton(
            content=ft.Text("Iniciar Sesión", color=ft.Colors.WHITE, weight=ft.FontWeight.W_600),
            expand=True,
            height=50,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12)
            ),
            on_click=login_click
        )
        
        def switch_to_register(e):
            self.show_register()
        
        register_btn = ft.TextButton(
            content=ft.Text("Registrarse", color=COLOR_PRIMARIO, weight=ft.FontWeight.W_600),
            on_click=switch_to_register
        )
        
        # Tarjeta principal (responsive)
        form_card = ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=self.get_logo_control(size=100),
                        margin=ft.Margin(0, 0, 0, 20)
                    ),
                    ft.Text(
                        "INVENTARIO",
                        size=22,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_TEXTO,
                        text_align=ft.TextAlign.CENTER
                    ),
                    ft.Text(
                        "Accede con tu cuenta o Registrate",
                        size=14,
                        color=COLOR_GRIS_600,
                        text_align=ft.TextAlign.CENTER
                    ),
                    ft.Divider(height=40, color=ft.Colors.TRANSPARENT),
                    self.email_field,
                    ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                    self.password_field,
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    self.error_text,
                    ft.Divider(height=24, color=ft.Colors.TRANSPARENT),
                    ft.Row(
                        [self.login_btn, self.loading],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=15
                    ),
                    ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                    ft.Row(
                        [
                            ft.Text("¿No tienes cuenta?"),
                            register_btn
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    )
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0
            ),
            padding=40,
            bgcolor=COLOR_BLANCO,
            border_radius=24,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=24,
                color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK),
                offset=ft.Offset(0, 8)
            )
        )
        
        # Contenedor principal para centrar en todas las pantallas
        main_container = ft.Container(
            content=ft.ResponsiveRow(
                [
                    ft.Container(
                        content=form_card,
                        col={"xs": 11, "sm": 10, "md": 8, "lg": 6, "xl": 4}
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER
            ),
            expand=True
        )
        
        self.page.add(main_container)
        self.page.update()
    
    def show_register(self):
        self.is_registration_mode = True
        self.page.clean()
        
        # Campos (responsive width)
        self.name_field = ft.TextField(
            label="Nombre completo",
            border_radius=12,
            filled=True,
            expand=True
        )
        
        self.email_field = ft.TextField(
            label="Correo electrónico",
            border_radius=12,
            filled=True,
            expand=True
        )
        
        self.password_field = ft.TextField(
            label="Contraseña",
            password=True,
            can_reveal_password=True,
            border_radius=12,
            filled=True,
            expand=True
        )
        
        self.confirm_password_field = ft.TextField(
            label="Confirmar contraseña",
            password=True,
            can_reveal_password=True,
            border_radius=12,
            filled=True,
            expand=True
        )
        
        self.role_field = ft.Dropdown(
            label="Rol",
            border_radius=12,
            filled=True,
            options=[
                ft.dropdown.Option("Administrador"),
                ft.dropdown.Option("Editor"),
                ft.dropdown.Option("Usuario")
            ],
            value="Usuario",
            expand=True
        )
        
        self.error_text = ft.Text("", color=COLOR_ERROR, size=12, text_align=ft.TextAlign.CENTER)
        
        self.loading = ft.ProgressRing(width=24, height=24, visible=False)
        
        def register_click(e):
            self.handle_register()
        
        register_btn = ft.FilledButton(
            content=ft.Text("Crear Cuenta", color=ft.Colors.WHITE, weight=ft.FontWeight.W_600),
            expand=True,
            height=50,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12)
            ),
            on_click=register_click
        )
        
        def switch_to_login(e):
            self.show_login()
        
        login_btn = ft.TextButton(
            content=ft.Text("Volver a Iniciar Sesión", color=COLOR_PRIMARIO, weight=ft.FontWeight.W_600),
            on_click=switch_to_login
        )
        
        # Tarjeta principal responsive
        form_card = ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=ft.Icon(
                            ft.Icons.PERSON_ADD,
                            size=64,
                            color=COLOR_PRIMARIO
                        ),
                        margin=ft.Margin(0, 0, 0, 20)
                    ),
                    ft.Text(
                        "Registrarse",
                        size=28,
                        weight=ft.FontWeight.BOLD,
                        color=COLOR_TEXTO,
                        text_align=ft.TextAlign.CENTER
                    ),
                    ft.Text(
                        "Crea tu cuenta del sistema",
                        size=16,
                        color=COLOR_GRIS_600,
                        text_align=ft.TextAlign.CENTER
                    ),
                    ft.Divider(height=30, color=ft.Colors.TRANSPARENT),
                    self.name_field,
                    ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
                    self.email_field,
                    ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
                    self.password_field,
                    ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
                    self.confirm_password_field,
                    ft.Divider(height=12, color=ft.Colors.TRANSPARENT),
                    self.role_field,
                    ft.Divider(height=10, color=ft.Colors.TRANSPARENT),
                    self.error_text,
                    ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                    ft.Row(
                        [register_btn, self.loading],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=15
                    ),
                    ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                    ft.Row(
                        [
                            ft.Text("¿Ya tienes cuenta?"),
                            login_btn
                        ],
                        alignment=ft.MainAxisAlignment.CENTER
                    )
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=0
            ),
            padding=40,
            bgcolor=COLOR_BLANCO,
            border_radius=24,
            shadow=ft.BoxShadow(
                spread_radius=0,
                blur_radius=24,
                color=ft.Colors.with_opacity(0.08, ft.Colors.BLACK),
                offset=ft.Offset(0, 8)
            )
        )
        
        # Contenedor principal responsive
        main_container = ft.Container(
            content=ft.ResponsiveRow(
                [
                    ft.Container(
                        content=form_card,
                        col={"xs": 11, "sm": 10, "md": 8, "lg": 6, "xl": 4}
                    )
                ],
                alignment=ft.MainAxisAlignment.CENTER
            ),
            expand=True
        )
        
        self.page.add(main_container)
        self.page.update()
    
    def handle_register(self):
        # Obtener valores
        name = self.name_field.value.strip() if self.name_field else ""
        email = self.email_field.value.strip()
        password = self.password_field.value.strip()
        confirm = self.confirm_password_field.value.strip() if self.confirm_password_field else ""
        role = self.role_field.value if self.role_field else "Usuario"
        
        # Validaciones básicas
        if not name:
            self.error_text.value = "Por favor ingresa tu nombre"
            self.page.update()
            return
        
        if not email:
            self.error_text.value = "Por favor ingresa tu correo electrónico"
            self.page.update()
            return
        
        if not validar_correo(email):
            self.error_text.value = "Por favor ingresa un correo electrónico válido"
            self.page.update()
            return
        
        if not password:
            self.error_text.value = "Por favor ingresa tu contraseña"
            self.page.update()
            return
        
        # Validar contraseña
        pass_ok, pass_msg = validar_contrasena(password)
        if not pass_ok:
            self.error_text.value = pass_msg
            self.page.update()
            return
        
        if password != confirm:
            self.error_text.value = "Las contraseñas no coinciden"
            self.page.update()
            return
        
        # Limpiar error
        self.error_text.value = ""
        
        # Mostrar carga
        self.loading.visible = True
        self.page.update()
        
        try:
            # 1. Registrar en Firebase
            firebase_ok, firebase_msg, _ = self.auth_service.register(email, password)
            
            if not firebase_ok:
                self.error_text.value = firebase_msg
                self.loading.visible = False
                self.page.update()
                return
            
            # 2. Registrar en Airtable
            nuevo_usuario = Usuario(nombre=name, correo=email, contrasena=password, rol=role, habilitado=True)
            airtable_ok, airtable_msg, _ = self.airtable_service.create_usuario(nuevo_usuario)
            
            if not airtable_ok:
                self.error_text.value = airtable_msg
                self.loading.visible = False
                self.page.update()
                return
            
            # ¡Éxito! Mensaje y volver a login
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text("Cuenta creada exitosamente! Ahora puedes iniciar sesión"),
                bgcolor=COLOR_EXITO,
                show_close_icon=True
            )
            self.page.snack_bar.open = True
            self.loading.visible = False
            self.page.update()
            
            # Volver a login después de un momento
            import time
            time.sleep(1.5)
            self.show_login()
            
        except Exception as e:
            self.error_text.value = f"Error: {str(e)}"
            self.loading.visible = False
            self.page.update()
    
    def handle_login(self):
        email = self.email_field.value.strip()
        password = self.password_field.value.strip()
        
        # Validaciones básicas
        if not email:
            self.error_text.value = "Por favor ingresa tu correo electrónico"
            self.page.update()
            return
        
        # Validar formato de correo
        if not validar_correo(email):
            self.error_text.value = "Por favor ingresa un correo electrónico válido"
            self.page.update()
            return
        
        if not password:
            self.error_text.value = "Por favor ingresa tu contraseña"
            self.page.update()
            return
        
        # Limpiar error
        self.error_text.value = ""
        
        # Mostrar carga
        self.loading.visible = True
        self.login_btn.disabled = True
        self.page.update()
        
        try:
            # Primero verificamos que el usuario exista y esté habilitado en Airtable
            airtable_success, airtable_message, usuario = self.airtable_service.is_usuario_habilitado(email)
            
            if not airtable_success:
                self.error_text.value = airtable_message
                self.loading.visible = False
                self.login_btn.disabled = False
                self.page.update()
                return
            
            # Ahora verificamos Firebase
            firebase_success, firebase_message = self.auth_service.login(email, password)
            
            if firebase_success:
                self.user_email = email
                self.current_user = usuario
                self.is_logged_in = True
                self.show_main_app()
                # Snackbar de éxito
                self.page.snack_bar = ft.SnackBar(
                    content=ft.Text(firebase_message if usuario.nombre == "" else f"Bienvenido {usuario.nombre}!"),
                    bgcolor=COLOR_EXITO,
                    show_close_icon=True
                )
                self.page.snack_bar.open = True
            else:
                self.error_text.value = firebase_message
        except Exception as e:
            self.error_text.value = f"Error: {str(e)}"
        finally:
            # Ocultar carga
            self.loading.visible = False
            self.login_btn.disabled = False
            self.page.update()
    
    def show_main_app(self):
        self.page.clean()
        
        # Navigation Rail
        nav_rail = ft.NavigationRail(
            selected_index=self.selected_index,
            label_type=ft.NavigationRailLabelType.ALL,
            min_width=75,
            min_extended_width=170,
            group_alignment=-0.9,
            leading=ft.Column(
                [
                    self.get_logo_control(),
                    ft.Divider(height=12, color=ft.Colors.TRANSPARENT)
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER
            ),
            destinations=[
                ft.NavigationRailDestination(
                    icon=ft.Icons.HOME_OUTLINED,
                    selected_icon=ft.Icons.HOME,
                    label="Inicio"
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.INVENTORY_2_OUTLINED,
                    selected_icon=ft.Icons.INVENTORY_2,
                    label="Productos"
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.PERSON_OUTLINE,
                    selected_icon=ft.Icons.PERSON,
                    label="Perfil"
                ),
                ft.NavigationRailDestination(
                    icon=ft.Icons.LOGOUT_OUTLINED,
                    selected_icon=ft.Icons.LOGOUT,
                    label="Cerrar Sesión"
                )
            ],
            on_change=self.handle_nav,
            bgcolor=COLOR_BLANCO,
            elevation=2
        )
        
        # Content area
        self.content = ft.Container(expand=True, padding=32)
        self.update_content()
        
        # Main layout
        main_row = ft.Row(
            [
                ft.Container(nav_rail, padding=8),
                ft.VerticalDivider(width=1),
                self.content
            ],
            expand=True
        )
        
        self.page.add(main_row)
        self.page.update()
    
    def update_content(self):
        if self.selected_index == 0:
            self.show_dashboard()
        elif self.selected_index == 1:
            self.show_productos()
        elif self.selected_index == 2:
            self.show_perfil()
        
    def show_dashboard(self):
        stats = self.airtable_service.get_estadisticas()
        
        self.content.content = ft.Column(
            [
                ft.Row(
                    [
                        self.get_logo_control(),
                        ft.Column(
                            [
                                ft.Text(
                                    "¡Bienvenido!",
                                    size=28,
                                    weight=ft.FontWeight.BOLD,
                                    color=COLOR_TEXTO
                                ),
                                ft.Text(
                                    f"Usuario: {self.user_email}",
                                    size=14,
                                    color=COLOR_GRIS_600
                                )
                            ],
                            spacing=4
                        )
                    ],
                    alignment=ft.MainAxisAlignment.START,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=16
                ),
                ft.Divider(height=24, color=ft.Colors.TRANSPARENT),
                ft.ResponsiveRow(
                    [
                        ft.Container(
                            content=ft.Column(
                                [
                                    ft.Text(
                                        str(stats['total']),
                                        size=36,
                                        weight=ft.FontWeight.BOLD,
                                        color=COLOR_PRIMARIO
                                    ),
                                    ft.Text(
                                        "Total Productos",
                                        size=14,
                                        color=COLOR_GRIS_600
                                    )
                                ],
                                spacing=4
                            ),
                            col={"sm": 6, "md": 4, "lg": 3},
                            padding=24,
                            bgcolor=ft.Colors.with_opacity(0.05, COLOR_PRIMARIO),
                            border_radius=16
                        ),
                        ft.Container(
                            content=ft.Column(
                                [
                                    ft.Text(
                                        str(stats['disponibles']),
                                        size=36,
                                        weight=ft.FontWeight.BOLD,
                                        color=COLOR_EXITO
                                    ),
                                    ft.Text(
                                        "Stock Disponible",
                                        size=14,
                                        color=COLOR_GRIS_600
                                    )
                                ],
                                spacing=4
                            ),
                            col={"sm": 6, "md": 4, "lg": 3},
                            padding=24,
                            bgcolor=ft.Colors.with_opacity(0.05, COLOR_EXITO),
                            border_radius=16
                        ),
                        ft.Container(
                            content=ft.Column(
                                [
                                    ft.Text(
                                        str(stats['agotados']),
                                        size=36,
                                        weight=ft.FontWeight.BOLD,
                                        color=COLOR_ERROR
                                    ),
                                    ft.Text(
                                        "Agotados",
                                        size=14,
                                        color=COLOR_GRIS_600
                                    )
                                ],
                                spacing=4
                            ),
                            col={"sm": 6, "md": 4, "lg": 3},
                            padding=24,
                            bgcolor=ft.Colors.with_opacity(0.05, COLOR_ERROR),
                            border_radius=16
                        )
                    ],
                    spacing=20
                )
            ],
            spacing=8,
            expand=True,
            scroll=ft.ScrollMode.AUTO
        )
        self.page.update()

    def get_logo_control(self, size: int = 40):
        logo_path = find_logo_path()
        if logo_path and logo_path.exists():
            return ft.Image(
                src=str(logo_path),
                width=size,
                height=size,
                fit="contain",
                border_radius=16
            )
        return ft.Icon(
            ft.Icons.SHOPPING_CART,
            size=size,
            color=COLOR_PRIMARIO
        )

    def validar_imagen_url(self, imagen_url: str) -> bool:
        if not imagen_url:
            return False
        url = imagen_url.strip()
        return url.lower().startswith(("http://", "https://", "data:"))

    def build_producto_imagen(self, imagen_url: str):
        if self.validar_imagen_url(imagen_url):
            return ft.Image(
                src=imagen_url.strip(),
                width=64,
                height=64,
                fit="cover",
                border_radius=16
            )
        return ft.Container(
            content=ft.Icon(ft.Icons.IMAGE, size=28, color=COLOR_GRIS_600),
            width=64,
            height=64,
            bgcolor=ft.Colors.with_opacity(0.08, COLOR_GRIS_600),
            border_radius=16,
            alignment=ft.Alignment.CENTER
        )
    
    def show_productos(self):
        self.editing_producto_id = None
        self.productos_list = self.airtable_service.get_all_productos()
        self.message_text = ft.Text("", size=14, weight=ft.FontWeight.BOLD)
        self.message_container = ft.Container(
            content=self.message_text,
            visible=False,
            padding=10,
            border_radius=12,
            margin=ft.Margin(0, 0, 0, 16)
        )
        
        # Buscador
        self.search_field = ft.TextField(
            label="Buscar productos...",
            prefix_icon=ft.Icons.SEARCH,
            border_radius=12,
            filled=True,
            on_change=self.handle_search,
            on_submit=self.handle_search,
            expand=True
        )
        
        search_row = ft.Row(
            [
                self.search_field,
                ft.IconButton(
                    icon=ft.Icons.REFRESH,
                    tooltip="Actualizar lista",
                    on_click=self.refresh_productos
                )
            ]
        )
        
        # Formulario
        self.form_codigo = ft.TextField(
            label="Código del Producto",
            border_radius=12,
            filled=True
        )
        self.form_nombre = ft.TextField(
            label="Nombre",
            border_radius=12,
            filled=True
        )
        self.form_descripcion = ft.TextField(
            label="Descripción",
            border_radius=12,
            filled=True,
            multiline=True,
            min_lines=2
        )
        self.form_estado = ft.Dropdown(
            label="Estado",
            border_radius=12,
            filled=True,
            options=[
                ft.dropdown.Option("Activo")
            ],
            value="Activo"
        )
        self.form_precio = ft.TextField(
            label="Precio",
            border_radius=12,
            filled=True,
            keyboard_type=ft.KeyboardType.NUMBER
        )
        self.form_stock = ft.TextField(
            label="Stock",
            border_radius=12,
            filled=True,
            keyboard_type=ft.KeyboardType.NUMBER
        )
        self.form_categoria = ft.TextField(
            label="Categoría",
            border_radius=12,
            filled=True
        )
        self.form_imagen_url = ft.TextField(
            label="URL de Imagen",
            border_radius=12,
            filled=True
        )
        
        # Botón de accion
        form_actions_row = ft.Row(
            [
                ft.FilledButton(
                    content=ft.Text("Guardar Producto", color=ft.Colors.WHITE, weight=ft.FontWeight.W_600),
                    on_click=self.save_producto
                ),
                ft.OutlinedButton(
                    content=ft.Text("Limpiar", color=COLOR_TEXTO),
                    on_click=self.clear_form
                )
            ],
            alignment=ft.MainAxisAlignment.START
        )
        
        form_container = ft.Container(
            content=ft.Column(
                [
                    ft.Text(
                        "Nuevo/Editar Producto",
                        size=18,
                        weight=ft.FontWeight.W_600,
                        color=COLOR_TEXTO
                    ),
                    ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                    ft.ResponsiveRow(
                        [
                            ft.Container(
                                content=self.form_codigo,
                                col={"sm": 12, "md": 4}
                            ),
                            ft.Container(
                                content=self.form_nombre,
                                col={"sm": 12, "md": 4}
                            ),
                            ft.Container(
                                content=self.form_categoria,
                                col={"sm": 12, "md": 4}
                            ),
                            ft.Container(
                                content=self.form_estado,
                                col={"sm": 12, "md": 4}
                            ),
                            ft.Container(
                                content=self.form_precio,
                                col={"sm": 6, "md": 4}
                            ),
                            ft.Container(
                                content=self.form_stock,
                                col={"sm": 6, "md": 4}
                            ),
                            ft.Container(
                                content=self.form_imagen_url,
                                col={"sm": 12, "md": 12}
                            ),
                            ft.Container(
                                content=self.form_descripcion,
                                col={"sm": 12}
                            ),
                            ft.Container(
                                content=form_actions_row,
                                col={"sm": 12}
                            )
                        ],
                        spacing=12
                    )
                ],
                spacing=0
            ),
            padding=24,
            bgcolor=COLOR_BLANCO,
            border_radius=16,
            margin=ft.Margin(0, 16, 0, 0)
        )
        
        # Tabla de productos
        self.productos_table = ft.DataTable(
            columns=[
                ft.DataColumn(ft.Text("Imagen")),
                ft.DataColumn(ft.Text("Código")),
                ft.DataColumn(ft.Text("Nombre")),
                ft.DataColumn(ft.Text("Categoría")),
                ft.DataColumn(ft.Text("Precio")),
                ft.DataColumn(ft.Text("Stock")),
                ft.DataColumn(ft.Text("Estado")),
                ft.DataColumn(ft.Text("Acciones"))
            ],
            rows=[]
        )
        
        self.actualizar_tabla_productos()
        
        table_container = ft.Container(
            content=self.productos_table,
            padding=20,
            bgcolor=COLOR_BLANCO,
            border_radius=16,
            margin=ft.Margin(0, 16, 0, 0),
            expand=True
        )
        
        self.content.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Text(
                            "Gestión de Productos",
                            size=28,
                            weight=ft.FontWeight.BOLD,
                            color=COLOR_TEXTO
                        )
                    ]
                ),
                ft.Divider(height=16, color=ft.Colors.TRANSPARENT),
                self.message_container,
                search_row,
                form_container,
                table_container
            ],
            spacing=8,
            expand=True,
            scroll=ft.ScrollMode.AUTO
        )
        
        self.page.update()
    
    def actualizar_tabla_productos(self, productos=None):
        if productos is None:
            productos = self.productos_list
        
        self.productos_table.rows = []
        
        if not productos:
            self.productos_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(
                            ft.Text("No hay productos registrados", color=COLOR_GRIS_600),
                            col_span=8
                        )
                    ]
                )
            )
        else:
            for producto in productos:
                imagen_widget = self.build_producto_imagen(producto.imagen_url)
                
                self.productos_table.rows.append(
                    ft.DataRow(
                        cells=[
                            ft.DataCell(imagen_widget),
                            ft.DataCell(ft.Text(producto.codigo)),
                            ft.DataCell(ft.Text(producto.nombre)),
                            ft.DataCell(ft.Text(producto.categoria)),
                            ft.DataCell(ft.Text(f"${producto.precio:.2f}")),
                            ft.DataCell(ft.Text(str(producto.stock))),
                            ft.DataCell(
                                ft.Container(
                                    content=ft.Text(producto.estado),
                                    padding=8,
                                    border_radius=8,
                                    bgcolor=ft.Colors.with_opacity(0.1, COLOR_EXITO if producto.estado == "Disponible" else COLOR_ERROR)
                                )
                            ),
                            ft.DataCell(
                                ft.Row([
                                    ft.IconButton(
                                        icon=ft.Icons.EDIT,
                                        tooltip="Editar",
                                        on_click=lambda e, p=producto: self.editar_producto(p)
                                    ),
                                    ft.IconButton(
                                        icon=ft.Icons.DELETE,
                                        icon_color=COLOR_ERROR,
                                        tooltip="Eliminar",
                                        on_click=lambda e, p=producto: self.eliminar_producto_click(e, p)
                                    )
                                ], spacing=0)
                            )
                        ]
                    )
                )
        
        self.page.update()
    
    def show_message(self, message: str, color):
        self.message_text.value = message
        self.message_text.color = color
        self.message_container.bgcolor = ft.Colors.with_opacity(0.1, color)
        self.message_container.visible = True
        self.page.update()
    
    def clear_message(self):
        self.message_text.value = ""
        self.message_container.visible = False
        self.page.update()
    
    def refresh_productos(self, e):
        self.productos_list = self.airtable_service.get_all_productos()
        self.actualizar_tabla_productos()
        self.show_message("Lista actualizada", COLOR_EXITO)
    
    def handle_search(self, e):
        query = self.search_field.value.strip().lower()
        self.clear_message()
        
        if not query:
            self.actualizar_tabla_productos()
            return
        
        resultados = self.airtable_service.search_productos(query)
        self.actualizar_tabla_productos(resultados)
    
    def save_producto(self, e):
        try:
            precio = float(self.form_precio.value) if self.form_precio.value else 0.0
        except ValueError:
            precio = 0.0
        
        try:
            stock = int(self.form_stock.value) if self.form_stock.value else 0
        except ValueError:
            stock = 0
        
        self.clear_message()
        codigo = self.form_codigo.value.strip()
        nombre = self.form_nombre.value.strip()
        categoria = self.form_categoria.value.strip()
        imagen_url = self.form_imagen_url.value.strip()
        
        # 1. Validar campos obligatorios
        if not nombre:
            self.show_message("El nombre del producto es obligatorio", COLOR_ERROR)
            return
        
        if not categoria:
            self.show_message("La categoría es obligatoria", COLOR_ERROR)
            return

        if imagen_url and not self.validar_imagen_url(imagen_url):
            self.show_message("La URL de la imagen no es válida. Debe iniciar con http://, https:// o data:", COLOR_ERROR)
            return
        
        if precio < 0:
            self.show_message("El precio no puede ser negativo", COLOR_ERROR)
            return
        
        if stock < 0:
            self.show_message("El stock no puede ser negativo", COLOR_ERROR)
            return
        
        # 2. Verificar duplicados
        duplicado, duplicado_msg = self.airtable_service.is_producto_duplicado(
            codigo,
            nombre, 
            self.editing_producto_id
        )
        
        if duplicado:
            self.show_message(duplicado_msg, COLOR_ERROR)
            return
        
        producto = Producto(
            id=self.editing_producto_id if self.editing_producto_id else None,
            codigo=codigo,
            nombre=nombre,
            descripcion=self.form_descripcion.value or "",
            estado=self.form_estado.value or "Activo",
            precio=precio,
            stock=stock,
            categoria=categoria,
            imagen_url=imagen_url
        )
        
        if self.editing_producto_id:
            # Actualizar producto
            success, message = self.airtable_service.update_producto(self.editing_producto_id, producto)
        else:
            # Crear producto
            success, message, _ = self.airtable_service.create_producto(producto)
        
        if success:
            self.show_message(message, COLOR_EXITO)
            self.clear_form(e)
            self.productos_list = self.airtable_service.get_all_productos()
            self.actualizar_tabla_productos()
        else:
            self.show_message(message, COLOR_ERROR)
        
        self.page.update()
    
    def clear_form(self, e):
        self.editing_producto_id = None
        self.form_codigo.value = ""
        self.form_nombre.value = ""
        self.form_descripcion.value = ""
        self.form_estado.value = "Activo"
        self.form_precio.value = ""
        self.form_stock.value = ""
        self.form_categoria.value = ""
        self.form_imagen_url.value = ""
        self.page.update()
    
    def editar_producto(self, producto):
        self.editing_producto_id = producto.id
        self.form_codigo.value = producto.codigo
        self.form_nombre.value = producto.nombre
        self.form_descripcion.value = producto.descripcion
        self.form_estado.value = producto.estado
        self.form_precio.value = str(producto.precio)
        self.form_stock.value = str(producto.stock)
        self.form_categoria.value = producto.categoria
        self.form_imagen_url.value = producto.imagen_url
        self.page.update()
    
    def eliminar_producto_click(self, e, producto):
        print(f"[DEBUG] eliminar_producto_click CLICK evento={e} producto.id={producto.id} nombre={producto.nombre}", flush=True)
        self.confirmar_eliminar_producto(producto)
    
    def confirmar_eliminar_producto(self, producto):
        print(f"[DEBUG] confirmar_eliminar_producto producto.id={producto.id} nombre={producto.nombre}", flush=True)
        
        # Imagen del producto
        imagen_content = ft.Icon(ft.Icons.IMAGE, size=50, color=COLOR_GRIS_600)
        if producto.imagen_url:
            try:
                imagen_content = ft.Image(
                    src=producto.imagen_url,
                    width=70,
                    height=70,
                    fit="cover",
                    border_radius=10
                )
            except:
                pass
        
        # Container del modal
        modal_container = None
        overlay = None
        
        def cerrar_modal():
            print(f"[DEBUG] cerrar_modal", flush=True)
            if modal_container:
                modal_container.visible = False
            if overlay and overlay in self.page.overlay:
                self.page.overlay.remove(overlay)
            self.page.update()
        
        def ejecutar_delete():
            print(f"[DEBUG] ejecutar_delete INICIO producto.id={producto.id}", flush=True)
            try:
                cerrar_modal()
                
                if not producto.id:
                    print(f"[DEBUG] ERROR: producto.id vacio!", flush=True)
                    self.show_message("No se pudo identificar el producto para eliminar.", COLOR_ERROR)
                    return
                
                # Eliminar producto
                print(f"[DEBUG] llamando airtable_service.delete_producto({producto.id})", flush=True)
                success, message = self.airtable_service.delete_producto(producto.id)
                print(f"[DEBUG] delete_producto retorno: success={success} message={message}", flush=True)
                
                # Actualizar lista y volver al menú de productos si se eliminó correctamente
                if success:
                    print(f"[DEBUG] eliminacion exitosa, actualizando tabla", flush=True)
                    self.productos_list = self.airtable_service.get_all_productos()
                    self.show_productos()
                    self.show_message(message, COLOR_EXITO)
                else:
                    self.show_message(message, COLOR_ERROR)
                self.page.update()
                print(f"[DEBUG] ejecutar_delete FIN", flush=True)
            except Exception as ex:
                print(f"[DEBUG] ejecutar_delete ERROR: {ex}", flush=True)
                import traceback
                traceback.print_exc()
                self.show_message(f"Error al eliminar: {str(ex)}", COLOR_ERROR)
                self.page.update()
        
        # Crear modal personalizado
        modal_container = ft.Container(
            content=ft.Column(
                [
                    ft.Container(height=20),
                    ft.Text("⚠️ Confirmar Eliminación", size=20, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                    ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                    ft.Row(
                        [
                            ft.Container(
                                content=imagen_content,
                                padding=10,
                                bgcolor=ft.Colors.with_opacity(0.1, COLOR_ERROR),
                                border_radius=12
                            ),
                            ft.Column(
                                [
                                    ft.Text(producto.nombre, size=16, weight=ft.FontWeight.BOLD),
                                    ft.Text(f"Código: {producto.codigo}", size=12, color=COLOR_GRIS_600),
                                    ft.Text(f"Categoría: {producto.categoria}", size=12, color=COLOR_GRIS_600),
                                    ft.Text(f"Precio: ${producto.precio:.2f}", size=12, color=COLOR_GRIS_600),
                                ],
                                spacing=3,
                                expand=True
                            ),
                        ],
                        spacing=15
                    ),
                    ft.Divider(height=15, color=ft.Colors.TRANSPARENT),
                    ft.Text("¿Está seguro que desea eliminar este producto?", size=14, text_align=ft.TextAlign.CENTER),
                    ft.Text("Esta acción no se puede deshacer.", size=12, color=COLOR_ERROR, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                    ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                    ft.Row(
                        [
                            ft.ElevatedButton(
                                "Cancelar",
                                on_click=lambda e: cerrar_modal(),
                                width=120
                            ),
                            ft.FilledButton(
                                "Eliminar",
                                bgcolor=COLOR_ERROR,
                                on_click=lambda e: ejecutar_delete(),
                                width=120
                            ),
                        ],
                        spacing=10,
                        alignment=ft.MainAxisAlignment.CENTER
                    ),
                    ft.Container(height=20),
                ],
                spacing=5,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=30,
            bgcolor=ft.Colors.WHITE,
            border_radius=15,
            shadow=ft.BoxShadow(blur_radius=20, color=ft.Colors.BLACK12),
            width=400,
            alignment=ft.Alignment.CENTER
        )
        
        # Crear overlay con fondo oscuro
        overlay = ft.Container(
            content=modal_container,
            bgcolor=ft.Colors.with_opacity(0.5, ft.Colors.BLACK),
            alignment=ft.Alignment.CENTER,
            visible=True,
            expand=True
        )
        
        # Agregar overlay a la página
        self.page.overlay.append(overlay)
        self.page.update()
    
    def show_perfil(self):
        nombre = self.current_user.nombre if self.current_user else "Usuario"
        rol = self.current_user.rol if self.current_user else "Administrador"
        
        self.content.content = ft.Column(
            [
                ft.Text(
                    "Perfil de Usuario",
                    size=28,
                    weight=ft.FontWeight.BOLD,
                    color=COLOR_TEXTO
                ),
                ft.Divider(height=24, color=ft.Colors.TRANSPARENT),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Container(
                                content=ft.Icon(
                                    ft.Icons.PERSON,
                                    size=64,
                                    color=COLOR_GRIS_600
                                ),
                                margin=ft.Margin(0, 0, 0, 20)
                            ),
                            ft.Text(
                                "Nombre",
                                size=12,
                                color=COLOR_GRIS_600
                            ),
                            ft.Text(
                                nombre,
                                size=16,
                                weight=ft.FontWeight.W_500
                            ),
                            ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                            ft.Text(
                                "Correo electrónico",
                                size=12,
                                color=COLOR_GRIS_600
                            ),
                            ft.Text(
                                self.user_email,
                                size=16,
                                weight=ft.FontWeight.W_500
                            ),
                            ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                            ft.Text(
                                "Rol",
                                size=12,
                                color=COLOR_GRIS_600
                            ),
                            ft.Text(
                                rol,
                                size=16,
                                weight=ft.FontWeight.W_500
                            ),
                            ft.Divider(height=20, color=ft.Colors.TRANSPARENT),
                            ft.Text(
                                "Estado",
                                size=12,
                                color=COLOR_GRIS_600
                            ),
                            ft.Container(
                                content=ft.Text(
                                    "Habilitado",
                                    color=COLOR_EXITO,
                                    weight=ft.FontWeight.W_500
                                ),
                                padding=8,
                                border_radius=8,
                                bgcolor=ft.Colors.with_opacity(0.1, COLOR_EXITO)
                            ),
                            ft.Divider(height=30, color=ft.Colors.TRANSPARENT),
                            ft.FilledButton(
                                content=ft.Text("Cerrar Sesión", color=ft.Colors.WHITE),
                                style=ft.ButtonStyle(
                                    shape=ft.RoundedRectangleBorder(radius=12),
                                    bgcolor=COLOR_ERROR
                                ),
                                width=200,
                                height=50,
                                on_click=lambda e: self.handle_logout()
                            )
                        ],
                        spacing=4,
                        horizontal_alignment=ft.CrossAxisAlignment.CENTER
                    ),
                    padding=32,
                    bgcolor=COLOR_BLANCO,
                    border_radius=16
                )
            ],
            spacing=8,
            expand=True,
            scroll=ft.ScrollMode.AUTO
        )
        self.page.update()
    
    def handle_nav(self, e):
        if e.control.selected_index == 3:
            self.handle_logout()
        else:
            self.selected_index = e.control.selected_index
            self.update_content()
    
    def handle_logout(self):
        success, message = self.auth_service.logout()
        
        if success:
            self.show_login()
            self.page.snack_bar = ft.SnackBar(
                content=ft.Text(message),
                bgcolor=COLOR_EXITO,
                show_close_icon=True
            )
            self.page.snack_bar.open = True
            self.page.update()

def main(page: ft.Page):
    App(page)

if __name__ == "__main__":
    ft.app(target=main)
