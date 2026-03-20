from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from .serializers import TareaSerializer
from api_tareas.firebase_config import getFirestore_client
from firebase_admin import firestore
from .authentication import FirebaseAuthentication
from google.cloud.firestore_v1.base_query import FieldFilter
db = getFirestore_client()

class TareaAPIView(APIView):
    # Traer el JWT
    authentication_classes = [FirebaseAuthentication]
    permission_classes = [IsAuthenticated]

    """
    GET que trae las tareas del usuario dueño del token
    """
    def get(self, request, tarea_id = None):
        uid_user = request.user.uid
        rol_usuario = request.user.rol
        
        limit = int(request.query_params.get('limit', 10)) #Limite por defecto
        last_doc_id = request.query_params.get('last_doc_id', None)

        #Definir la consulta dependiendo del rol

        if rol_usuario == 'instructor':
            query = db.collection('api_tareas')
            mensajes = "Listando como rol de instructor..."
        else:
            query = db.collection('api_tareas').where(filter=FieldFilter('uid_user', '==', uid_user))
            mensajes = "Listando como rol de alumno..."

         #Ordenar 
        query = query.order_by('fecha_creacion')
        if last_doc_id:
            last_doc = db.collection('api_tareas').document(last_doc_id).get()
            
            if last_doc.exists:
                query = query.start_after(last_doc)

        docs = query.limit(limit).stream()
        tareas = []
        for doc in docs:
            tarea_data = doc.to_dict()  
            tarea_data['id'] = doc.id  # Agregamos el ID de Firestore al diccionario
            tareas.append(tarea_data)
        print(f"DEBUG: Rol: {rol_usuario} | Tareas encontradas: {len(tareas)}")
        # El return debe estar FUERA del bucle for
        return Response({"mensaje": mensajes, 
                         "Total en pagina": len(tareas),
                         "tareas": tareas,
                         "next_page_token": tareas[-1]['id'] if tareas else None
                         }, status=status.HTTP_200_OK)
        

    def post(self, request):
        serializer = TareaSerializer(data=request.data)
        if serializer.is_valid():
            # .validated_data devuelve los datos limpios del serializador
            datos_para_guardar = serializer.validated_data 
            datos_para_guardar['uid_user'] = request.user.uid
            datos_para_guardar['fecha_creacion'] = firestore.SERVER_TIMESTAMP
            
            try: 
                # add() devuelve (update_time, doc_ref)
                _, doc_ref = db.collection('api_tareas').add(datos_para_guardar)

                return Response(
                    {
                        "mensaje": "Tarea creada con éxito",
                        "tarea": serializer.data, 
                        "id": doc_ref.id # Acceso directo al ID
                    }, 
                    status=status.HTTP_201_CREATED
                )
            except Exception as e:
                return Response({'error': f'Error al crear la tarea: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    def put(self, request, tarea_id = None):
        if not tarea_id:
            return Response({'error': 'Falta el ID de la tarea'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            # Obtener la tarea existente
            doc_ref = db.collection('api_tareas').document(tarea_id)
            doc = doc_ref.get()
            if not doc.exists:
                return Response({'error': 'Tarea no encontrada'}, status=status.HTTP_404_NOT_FOUND)
            
            if not doc.to_dict().get('uid_user') == request.user.uid:
                return Response({'error': 'No tienes permiso para actualizar esta tarea'}, status=status.HTTP_403_FORBIDDEN)
            

            # Pasar JSON al serializador
            serializer = TareaSerializer(doc.to_dict(), data=request.data, partial=True)

            if serializer.is_valid():
                doc_ref.update(serializer.validated_data)
                return Response({"mensaje":"Tarea actualizada con éxito","tarea":serializer.data}, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'error': f'Error al actualizar la tarea: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    def delete(self, request, tarea_id = None):
        if not tarea_id:
            return Response({'error': 'Falta el ID de la tarea'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            # Obtener la tarea existente

            #Si el usuario es instructor, puede eliminar cualquier tarea
            if request.user.rol == 'instructor':
                doc_ref = db.collection('api_tareas').document(tarea_id)
                doc = doc_ref.get()
                if not doc.exists:
                    return Response({'error': 'Tarea no encontrada'}, status=status.HTTP_404_NOT_FOUND)
                
                doc_ref.delete()
                return Response({"mensaje":"Tarea eliminada con éxito"}, status=status.HTTP_200_OK)
            
            #Si el usuario es aprendiz, solo puede eliminar sus propias tareas
            doc_ref = db.collection('api_tareas').document(tarea_id)
            doc = doc_ref.get()
            if not doc.exists:
                return Response({'error': 'Tarea no encontrada'}, status=status.HTTP_404_NOT_FOUND)
            
            if not doc.to_dict().get('uid_user') == request.user.uid:
                return Response({'error': 'No tienes permiso para eliminar esta tarea'}, status=status.HTTP_403_FORBIDDEN)
            
            # Eliminar la tarea
            doc_ref.delete()
            return Response({"mensaje":"Tarea eliminada con éxito"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': f'Error al eliminar la tarea: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)