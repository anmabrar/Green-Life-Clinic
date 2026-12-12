from rest_framework.permissions import SAFE_METHODS, BasePermission


class ReadAnyWriteTokenDeleteAdmin(BasePermission):
    """
    - GET / HEAD / OPTIONS : anyone
    - POST / PUT / PATCH   : any authenticated user (a user with a valid token)
    - DELETE               : admin (staff) users only
    """

    message_delete = "Only an admin can delete."

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if request.method == "DELETE":
            return bool(user.is_staff)
        return True
