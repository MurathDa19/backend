from google_crc32c import value
from rest_framework import serializers

class TareaSerializer(serializers.Serializer): # Cambiado a Serializer
    """Validar datos entrantes JSON antes de enviarlos a FireStore"""

    titulo = serializers.CharField(max_length=100)
    descripcion = serializers.CharField()
    estado = serializers.CharField(default='Pendiente', max_length=20, required=False)

    def validate_titulo(self, value): # Corregido 'valu' a 'value'
        if len(value) < 5:
            raise serializers.ValidationError("El título debe tener al menos 5 caracteres.")
        return value
    
    def validate_estado(self, value):
        if value not in ['Pendiente', 'En progreso', 'Completada']: # Añadí 'En progreso' por si acaso
            raise serializers.ValidationError("El estado no es válido.")
        return value
    
    def validate_descripcion(self, value):
        if len(value) < 10:
            raise serializers.ValidationError("La descripción debe tener al menos 10 caracteres.")
        return value

    # Para Serializer básico, necesitas definir create/update si usas serializer.save()
    def create(self, validated_data):
        return validated_data