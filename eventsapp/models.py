from django.db import models
from django.core.validators import MinLengthValidator, MinValueValidator
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
import datetime
from django.utils import timezone

class Venue(models.Model):
    name = models.CharField(max_length=150, validators=[MinLengthValidator(3)])
    city = models.CharField(max_length=100, validators=[MinLengthValidator(2)])
    address = models.CharField(max_length=255, blank=True)
    capacity = models.IntegerField(validators=[MinValueValidator(1)])
    contact_email = models.EmailField()
    indoor = models.BooleanField(default=True)

    def clean(self):
        super().clean()
        if self.capacity is not None and self.capacity <= 0:
            raise ValidationError({'capacity': 'Capacity must be greater than 0.'})
        if self.name and len(self.name) < 3:
            raise ValidationError({'name': 'Name is too short.'})

    def __str__(self):
        return f"{self.name} ({self.city})"

class Event(models.Model):
    CATEGORY_CHOICES = [
        ('birthday', 'Cumpleaños'),
        ('wedding', 'Boda'),
        ('meeting', 'Reunión'),
        ('friends_dinner', 'Cena con amigos'),
        ('other', 'Otro'),
    ]
    title = models.CharField(max_length=200, validators=[MinLengthValidator(5)])
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    description = models.TextField()
    event_date = models.DateField()
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0.0)])
    total_seats = models.IntegerField(validators=[MinValueValidator(1)])
    available_seats = models.IntegerField(validators=[MinValueValidator(0)])
    venue = models.ForeignKey(Venue, on_delete=models.CASCADE, related_name='events')

    def clean(self):
        super().clean()
        if self.event_date and self.event_date < datetime.date.today():
            raise ValidationError({'event_date': 'Event date cannot be in the past.'})
        if self.total_seats is not None and self.total_seats <= 0:
            raise ValidationError({'total_seats': 'Total seats must be greater than 0.'})
        if self.available_seats is not None and self.available_seats < 0:
            raise ValidationError({'available_seats': 'Available seats cannot be negative.'})
        if self.available_seats is not None and self.total_seats is not None:
            if self.available_seats > self.total_seats:
                raise ValidationError({'available_seats': 'Available seats cannot exceed total seats.'})
        # Note: In a real app we'd validate venue capacity <= total_seats maybe, but not strictly required.
        if self.venue is not None and self.total_seats is not None:
            if self.total_seats > self.venue.capacity:
                raise ValidationError({'total_seats': 'Total seats cannot exceed venue capacity.'})

    def __str__(self):
        return self.title

class Reservation(models.Model):
    STATUS_CHOICES = [
        ('PE', 'Pending'),
        ('CO', 'Confirmed'),
        ('CA', 'Cancelled'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reservations')
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='reservations')
    reservation_date = models.DateField(auto_now_add=True)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=2, choices=STATUS_CHOICES, default='PE')

    def clean(self):
        super().clean()
        if self.quantity is not None and self.quantity < 1:
            raise ValidationError({'quantity': 'Quantity must be at least 1.'})
        
        if self.event_id and self.quantity is not None and self.pk is None: # only check available seats dynamically on creation/update conceptually
            # Real quantity check is context dependent (update vs create). Just a simple one here.
            pass
            
        # Reservation date conceptually
        if self.event_id and self.event.event_date:
            # We can't strictly compare reservation_date if it's auto_now_add unless it's already saved, but conceptually:
            today = datetime.date.today()
            if today > self.event.event_date:
                raise ValidationError('Cannot reserve an event in the past.')
                
        # Valid state transitions logic if useful
        if self.pk is not None:
            old_res = Reservation.objects.get(pk=self.pk)
            if old_res.status == 'CA' and self.status != 'CA':
                raise ValidationError({'status': 'Cannot uncancel a reservation.'})

    def __str__(self):
        return f"{self.user.username} - {self.event.title} ({self.quantity})"
