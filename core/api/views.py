from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from core.models import Notification
from .serializers import NotificationSerializer


class NotificationListView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)


class NotificationMarkReadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        ids = request.data.get('ids', [])
        qs = Notification.objects.filter(user=request.user, id__in=ids)
        qs.update(is_read=True)
        return Response({'updated': qs.count()})
