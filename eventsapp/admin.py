from django.contrib import admin
from .models import Venue, Event, Reservation

@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'capacity', 'indoor')

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'event_date', 'price', 'total_seats', 'available_seats', 'venue')
    list_filter = ('category', 'event_date')

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('user', 'event', 'reservation_date', 'quantity', 'status')
    list_filter = ('status', 'reservation_date')
