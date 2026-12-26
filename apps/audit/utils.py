
from .models import AuditLog


def create_audit_log(
    request,
    action,
    module,
    description,
    obj=None,
    user=None,
):
    ip_address = None
    user_agent = ""

    if user is None and request:
        if request.user.is_authenticated:
            user = request.user

    if request:
        forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

        if forwarded_for:
            ip_address = forwarded_for.split(",")[0].strip()
        else:
            ip_address = request.META.get("REMOTE_ADDR")

        user_agent = request.META.get("HTTP_USER_AGENT", "")

    object_id = ""
    object_repr = ""

    if obj is not None:
        object_id = str(obj.pk)
        object_repr = str(obj)[:255]

    return AuditLog.objects.create(
        user=user,
        action=action,
        module=module,
        description=description,
        ip_address=ip_address,
        user_agent=user_agent,
        object_id=object_id,
        object_repr=object_repr,
    )
