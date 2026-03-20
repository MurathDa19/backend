
import cloudinary
import cloudinary.uploader
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from .authentication import FirebaseAuthentication
from api_tareas.firebase_config import getFirestore_client


db = getFirestore_client()

class PerfilImageAPIView(APIView):
    authentication_classes = [FirebaseAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file_to_upload = request.FILES.get('imagen')
        if not file_to_upload:
            return Response({'error': 'No se envio la imagen'}, status=status.HTTP_400_BAD_REQUEST)
        try: 
            uid = request.user.uid
            # 1. Subir a Cloudinary
            # 'folder': f"adso/fotos_perfil/{uid}/",
            upload_result = cloudinary.uploader.upload(
                file_to_upload,
                folder=f"adso/fotos_perfil/{uid}/",
                overwrite=True,
                )
            # 2.Obtener la URL
            image_url = upload_result['secure_url']

            # 3. Guardarlo en el perfil de firestore

            perfil_ref = db.collection('users').document(uid)
            perfil_ref.update({
                'imagen_url': image_url
            })
            return Response({
                'mensaje': 'Imagen subida y guardada con éxito',
                'url': image_url
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)