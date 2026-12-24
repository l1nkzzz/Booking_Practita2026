from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Booking, Equipment, Room

User = get_user_model()


class Checks(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="admin", password="admin123", is_staff=True, is_superuser=True
        )
        self.user = User.objects.create_user(username="user1", password="user123")
        self.other = User.objects.create_user(username="user2", password="user123")

        self.room = Room.objects.create(name="101", capacity=30, location="Корпус А")
        self.eq = Equipment.objects.create(
            inventory_no="INV-001", name="Ноутбук", category="Компьютеры", condition="good"
        )

        self.tomorrow = date.today() + timedelta(days=1)
        self.booking = Booking.objects.create(
            user=self.user,
            responsible=self.user,
            room=self.room,
            date=self.tomorrow,
            start=time(10, 0),
            end=time(11, 0),
            status="active",
        )

    # 1. Каталог доступен авторизованному пользователю
    def test_1_catalog(self):
        self.client.login(username="user1", password="user123")
        r = self.client.get(reverse("catalog"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "101")

    # 2. Создание брони сохраняется в БД
    def test_2_create_booking(self):
        self.client.login(username="user1", password="user123")
        r = self.client.post(reverse("new"), {
            "room": self.room.id,
            "date": (self.tomorrow + timedelta(days=1)).isoformat(),
            "start": "12:00",
            "end": "13:00",
            "responsible": self.user.id,
        })
        self.assertEqual(r.status_code, 302)
        self.assertTrue(
            Booking.objects.filter(
                room=self.room,
                date=self.tomorrow + timedelta(days=1),
                start=time(12, 0),
                end=time(13, 0),
            ).exists()
        )

    # 3. Пересечение отклоняется
    def test_3_overlap_rejected(self):
        self.client.login(username="user1", password="user123")
        before = Booking.objects.count()
        r = self.client.post(reverse("new"), {
            "room": self.room.id,
            "date": self.tomorrow.isoformat(),
            "start": "10:30",
            "end": "11:30",
            "responsible": self.user.id,
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Booking.objects.count(), before)

    # 4. Отмена освобождает ресурс
    def test_4_cancel_frees_resource(self):
        self.client.login(username="user1", password="user123")
        r = self.client.get(reverse("cancel", args=[self.booking.pk]))
        self.assertEqual(r.status_code, 302)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, "cancelled")

    # 5. Чужая бронь недоступна
    def test_5_rights(self):
        self.client.login(username="user2", password="user123")
        r = self.client.get(reverse("cancel", args=[self.booking.pk]))
        self.assertEqual(r.status_code, 302)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, "active")

    # 6. Некорректный интервал не сохраняется
    def test_6_invalid_interval(self):
        self.client.login(username="user1", password="user123")
        before = Booking.objects.count()
        r = self.client.post(reverse("new"), {
            "room": self.room.id,
            "date": (self.tomorrow + timedelta(days=2)).isoformat(),
            "start": "15:00",
            "end": "14:00",
            "responsible": self.user.id,
        })
        self.assertEqual(r.status_code, 200)
        self.assertEqual(Booking.objects.count(), before)

    # 7. Админ добавляет аудиторию — видна в каталоге
    def test_7_admin_adds_room(self):
        self.client.login(username="admin", password="admin123")
        Room.objects.create(name="205", capacity=15, location="Корпус Б")
        r = self.client.get(reverse("catalog"))
        self.assertContains(r, "205")

    # 8. Обычному пользователю закрыта админ-панель
    def test_8_admin_forbidden(self):
        self.client.login(username="user1", password="user123")
        r = self.client.get("/panel/")
        self.assertEqual(r.status_code, 302)