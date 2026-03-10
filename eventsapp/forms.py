from django import forms
from django.utils import timezone
from .models import Venue, Event, Reservation

class VenueForm(forms.ModelForm):
    class Meta:
        model = Venue
        fields = ['name', 'city', 'address', 'capacity', 'contact_email', 'indoor']
        error_messages = {
            'name': {
                'required': 'We need to know the name of the venue.',
                'min_length': 'Venue name must be longer than that.',
            },
            'contact_email': {
                'invalid': 'Please enter a valid email address so we can reach you.',
            },
            'capacity': {
                'required': 'Capacity is mandatory.',
                'min_value': 'A venue cannot have a capacity less than 1.',
            }
        }

class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'category', 'description', 'event_date', 'price', 'total_seats', 'available_seats', 'venue']
        widgets = {
            'event_date': forms.DateInput(attrs={'type': 'date'}),
        }
        error_messages = {
            'title': {
                'required': 'Without a title, nobody will find your event!',
                'min_length': 'Your title needs a little more detail.',
            },
            'event_date': {
                'required': 'Don\'t forget to tell us when it happens!',
            },
            'price': {
                'min_value': 'We do not pay people to attend our events.',
            }
        }

class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['event', 'quantity', 'status']
        error_messages = {
            'event': {
                'required': 'You must select an event to reserve.',
            },
            'quantity': {
                'required': 'Let us know how many spots you need.',
                'min_value': 'You need to book at least 1 spot.',
            },
            'status': {
                'invalid_choice': 'That is not a valid reservation status.',
            }
        }
        

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['event'].queryset = Event.objects.filter(
            event_date__gte=timezone.localdate(),
            available_seats__gt=0,
        ).order_by('event_date', 'title')

    def clean_quantity(self):
        quantity = self.cleaned_data.get('quantity')
        event = self.cleaned_data.get('event')
        
        if quantity and event:
            if quantity > event.available_seats:
                raise forms.ValidationError(f"Only {event.available_seats} spots available.")
        return quantity
