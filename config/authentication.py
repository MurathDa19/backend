from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed
from firebase_admin import auth
from api_tareas.firebase_config import getFirestore_client

db = getFirestore_client()

# 1. Definimos la clase fuera para que sea accesible y limpia
class FirebaseUser:
    def __init__(self, uid, rol, email):
        self.uid = uid
        self.rol = rol
        self.email = email
        self.is_authenticated = True

class FirebaseAuthentication(BaseAuthentication):
    def authenticate(self, request):
        # Extraer el Token del encabezado
        auth_header = request.META.get('HTTP_AUTHORIZATION') or request.headers.get('Authorization')
        
        if not auth_header:
            return None # Dejar que DRF maneje si la vista requiere o no auth

        partes = auth_header.split('Bearer ')
        if len(partes) != 2:
            raise AuthenticationFailed('Formato de token inválido. Use: Bearer <token>')
        
        id_token = partes[1]

        try:
            # 2. Verificar el token con Firebase
            decoded_token = auth.verify_id_token(id_token)
            uid = decoded_token.get('uid')
            email = decoded_token.get('email')

            # 3. Validación crítica para evitar el error de "even number of path elements"
            if not uid:
                raise AuthenticationFailed('El token no contiene un UID válido')

            # Limpiamos el UID por si acaso vienen espacios
            uid = str(uid).strip()

            # 4. Consultar en la colección 'users' (como vimos en tu captura)
            print(f"DEBUG: Buscando en Firestore -> users/{uid}")
            user_profile = db.collection('users').document(uid).get()

            if user_profile.exists:
                datos = user_profile.to_dict()
                rol = datos.get('rol', 'aprendiz')
                print(f"DEBUG: Perfil encontrado. Rol: {rol}")
            else:
                print("DEBUG: Documento no existe. Asignando rol por defecto: aprendiz")
                rol = 'aprendiz'

            # 5. Retornar el usuario personalizado
            return (FirebaseUser(uid, rol, email), decoded_token)

        except Exception as e:
            # Capturamos el error exacto para depuración
            print(f"ERROR DE AUTENTICACIÓN: {str(e)}")
            raise AuthenticationFailed(f'Error al autenticar con Firebase: {str(e)}')