from rest_framework import permissions

class isInstructor(permissions.BasePermission):

    # Permitir el acceso a los del rol de instructor
    def has_permission(self, request, view):
        return bool(request.user and request.user.rol == 'instructor')