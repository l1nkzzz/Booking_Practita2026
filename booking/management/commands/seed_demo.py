from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from booking.models import Booking, BookingHistory, Equipment, Room

User = get_user_model()


class Command(BaseCommand):
    help = "Заполнить базу тестовыми данными"

    def handle(self, *args, **options):
        users = []
        for i in range(1, 4):
            u, _ = User.objects.get_or_create(username=f"user{i}")
            u.set_password("user123")
            u.save()
            users.append(u)

        rooms_data = [
            ("101", 30, "Корпус А, 1 этаж"),
            ("205", 15, "Корпус А, 2 этаж"),
            ("301", 25, "Корпус Б, 3 этаж"),
            ("402", 40, "Корпус Б, 4 этаж"),
            ("510", 20, "Корпус В, 5 этаж"),
        ]
        rooms = []
        for name, cap, loc in rooms_data:
            r, _ = Room.objects.get_or_create(
                name=name, defaults={"capacity": cap, "location": loc}
            )
            rooms.append(r)

        eq_data = [
            ("INV-001", "Ноутбук Dell", "Компьютеры", "good"),
            ("INV-002", "Проектор Epson", "Проектор", "good"),
            ("INV-003", "Микрофон Sony", "Аудио", "good"),
            ("INV-004", "Колонка JBL", "Аудио", "good"),
            ("INV-005", "Интерактивная доска", "Доска", "good"),
            ("INV-006", "МФУ HP", "Печать", "repair"),
        ]
        equipment = []
        for inv, name, cat, cond in eq_data:
            e, _ = Equipment.objects.get_or_create(
                inventory_no=inv,
                defaults={"name": name, "category": cat, "condition": cond},
            )
            equipment.append(e)

        base = date.today() + timedelta(days=1)
        bookings_data = [
            (rooms[0], equipment[0], base, "10:00", "11:30", users[0]),
            (rooms[0], None, base, "12:00", "13:00", users[1]),
            (rooms[1], equipment[1], base, "09:00", "10:30", users[2]),
            (rooms[2], None, base, "11:00", "12:00", users[0]),
            (rooms[3], equipment[2], base, "14:00", "15:30", users[1]),
            (rooms[4], equipment[3], base, "16:00", "17:00", users[2]),
            (rooms[1], None, base, "10:00", "11:00", users[0]),
        ]
        created = 0
        for room, eq, d, start, end, user in bookings_data:
            b, was = Booking.objects.get_or_create(
                room=room,
                date=d,
                start=time.fromisoformat(start),
                end=time.fromisoformat(end),
                defaults={
                    "equipment": eq,
                    "user": user,
                    "responsible": user,
                    "status": "active",
                },
            )
            if was:
                created += 1
                try:
                    BookingHistory.objects.create(
                        booking=b, changed_by=user, action="create"
                    )
                except Exception:
                    pass

        self.stdout.write(self.style.SUCCESS(
            f"Готово: {len(users)} аккаунта, {len(rooms)} аудиторий, "
            f"{len(equipment)} единиц оборудования, новых бронирований: {created}"
        ))