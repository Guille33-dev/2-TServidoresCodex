from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User, Permission, Group
from django.core.exceptions import ValidationError
from datetime import date, timedelta
from eventsapp.models import Venue, Event, Reservation
from eventsapp.forms import VenueForm, EventForm, ReservationForm

# ----------------- MODEL TESTS (Min 5 per model) ----------------- #

class VenueModelTest(TestCase):
    def test_valid_venue(self):
        venue = Venue(name="Central Hall", city="New York", address="123 Main St", capacity=100, contact_email="test@test.com")
        self.assertIsNone(venue.full_clean())
        venue.save()
        self.assertEqual(venue.name, "Central Hall")
        
    def test_invalid_capacity(self):
        venue = Venue(name="Central", city="NY", address="", capacity=0, contact_email="test@test.com")
        with self.assertRaisesMessage(ValidationError, 'Capacity must be greater than 0'):
            venue.full_clean()
            
    def test_invalid_email(self):
        venue = Venue(name="Central", city="NY", address="", capacity=100, contact_email="not-an-email")
        with self.assertRaises(ValidationError) as cm:
            venue.full_clean()
        self.assertTrue('contact_email' in cm.exception.error_dict)
        
    def test_short_name(self):
        venue = Venue(name="A", city="NY", address="", capacity=100, contact_email="test@test.com")
        with self.assertRaisesMessage(ValidationError, 'Name is too short.'):
            venue.full_clean()
            
    def test_str_representation(self):
        venue = Venue(name="Hall", city="City", capacity=50, contact_email="a@a.com")
        self.assertEqual(str(venue), "Hall (City)")


class EventModelTest(TestCase):
    def setUp(self):
        self.venue = Venue.objects.create(name="Hall", city="City", capacity=100, contact_email="a@a.com")
        
    def test_valid_event(self):
        future_date = date.today() + timedelta(days=5)
        event = Event(title="Concert", description="desc", category="other", event_date=future_date, price=10.0, total_seats=50, available_seats=50, venue=self.venue)
        self.assertIsNone(event.full_clean())
        
    def test_past_date(self):
        past_date = date.today() - timedelta(days=5)
        event = Event(title="Concert", description="desc", category="other", event_date=past_date, price=10.0, total_seats=50, available_seats=50, venue=self.venue)
        with self.assertRaisesMessage(ValidationError, 'Event date cannot be in the past'):
            event.full_clean()
            
    def test_negative_seats(self):
        future_date = date.today() + timedelta(days=5)
        event = Event(title="Concert", description="desc", category="other", event_date=future_date, price=10.0, total_seats=50, available_seats=-5, venue=self.venue)
        with self.assertRaisesMessage(ValidationError, 'Available seats cannot be negative'):
            event.full_clean()
            
    def test_available_exceeds_total(self):
        future_date = date.today() + timedelta(days=5)
        event = Event(title="Concert", description="desc", category="other", event_date=future_date, price=10.0, total_seats=50, available_seats=60, venue=self.venue)
        with self.assertRaisesMessage(ValidationError, 'Available seats cannot exceed total seats'):
            event.full_clean()
            
    def test_exceeds_venue_capacity(self):
        future_date = date.today() + timedelta(days=5)
        event = Event(title="Concert", description="desc", category="other", event_date=future_date, price=10.0, total_seats=150, available_seats=150, venue=self.venue)
        with self.assertRaisesMessage(ValidationError, 'Total seats cannot exceed venue capacity'):
            event.full_clean()


class ReservationModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='test', password='password')
        self.venue = Venue.objects.create(name="Hall", city="City", capacity=100, contact_email="a@a.com")
        self.future_date = date.today() + timedelta(days=5)
        self.event = Event.objects.create(title="Concert", description="desc", category="other", event_date=self.future_date, price=10.0, total_seats=50, available_seats=50, venue=self.venue)

    def test_valid_reservation(self):
        res = Reservation(user=self.user, event=self.event, quantity=2, status='PE')
        self.assertIsNone(res.full_clean())
        
    def test_invalid_quantity(self):
        res = Reservation(user=self.user, event=self.event, quantity=0, status='PE')
        with self.assertRaisesMessage(ValidationError, 'Quantity must be at least 1'):
            res.full_clean()
            
    def test_past_event_reservation(self):
        past_event = Event.objects.create(title="Concert", description="desc", category="other", event_date=date.today() - timedelta(days=1), price=10, total_seats=50, available_seats=50, venue=self.venue)
        res = Reservation(user=self.user, event=past_event, quantity=1)
        with self.assertRaisesMessage(ValidationError, 'Cannot reserve an event in the past.'):
            res.full_clean()
            
    def test_uncancel_reservation(self):
        res = Reservation.objects.create(user=self.user, event=self.event, quantity=1, status='CA')
        res.status = 'PE'
        with self.assertRaisesMessage(ValidationError, 'Cannot uncancel a reservation'):
            res.full_clean()
            
    def test_str_representation(self):
        res = Reservation(user=self.user, event=self.event, quantity=3)
        self.assertEqual(str(res), f"test - Concert (3)")

# ----------------- FORM TESTS (Min 5 per form) ----------------- #

class VenueFormTest(TestCase):
    def test_venue_form_valid(self):
        form = VenueForm({'name': 'Test Venue', 'city': 'Test', 'capacity': 50, 'contact_email': 't@t.com', 'indoor': True})
        self.assertTrue(form.is_valid())
        
    def test_venue_form_missing_name(self):
        form = VenueForm({'city': 'Test', 'capacity': 50, 'contact_email': 't@t.com'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['name'][0], 'We need to know the name of the venue.')
        
    def test_venue_form_short_name(self):
        form = VenueForm({'name': 'A', 'city': 'Test', 'capacity': 50, 'contact_email': 't@t.com'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['name'][0], 'Venue name must be longer than that.')
        
    def test_venue_form_invalid_email(self):
        form = VenueForm({'name': 'Valid', 'city': 'Test', 'capacity': 50, 'contact_email': 'bad_email'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['contact_email'][0], 'Please enter a valid email address so we can reach you.')
        
    def test_venue_form_invalid_capacity(self):
        form = VenueForm({'name': 'Valid', 'city': 'Test', 'capacity': 0, 'contact_email': 't@t.com'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['capacity'][0], 'A venue cannot have a capacity less than 1.')

class EventFormTest(TestCase):
    def setUp(self):
        self.venue = Venue.objects.create(name="Hall", city="City", capacity=100, contact_email="a@a.com")

    def test_event_form_valid(self):
        form = EventForm({'title': 'Event A', 'category': 'other', 'description': 'desc', 'event_date': date.today() + timedelta(days=1), 'price': 10, 'total_seats': 10, 'available_seats': 10, 'venue': self.venue.pk})
        self.assertTrue(form.is_valid())

    def test_event_form_missing_title(self):
        form = EventForm({'event_date': date.today() + timedelta(days=1), 'category': 'other', 'description': 'desc', 'price': 10, 'total_seats': 10, 'available_seats': 10, 'venue': self.venue.pk})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['title'][0], 'Without a title, nobody will find your event!')

    def test_event_form_short_title(self):
        form = EventForm({'title': 'A', 'event_date': date.today() + timedelta(days=1), 'category': 'other', 'description': 'desc', 'price': 10, 'total_seats': 10, 'available_seats': 10, 'venue': self.venue.pk})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['title'][0], 'Your title needs a little more detail.')

    def test_event_form_missing_date(self):
        form = EventForm({'title': 'Event A', 'price': 10, 'category': 'other', 'description': 'desc', 'total_seats': 10, 'available_seats': 10, 'venue': self.venue.pk})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['event_date'][0], "Don't forget to tell us when it happens!")

    def test_event_form_invalid_price(self):
        form = EventForm({'title': 'Event A', 'event_date': date.today() + timedelta(days=1), 'category': 'other', 'description': 'desc', 'price': -5, 'total_seats': 10, 'available_seats': 10, 'venue': self.venue.pk})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['price'][0], 'We do not pay people to attend our events.')

class ReservationFormTest(TestCase):
    def setUp(self):
        self.venue = Venue.objects.create(name="Hall", city="City", capacity=100, contact_email="a@a.com")
        self.event = Event.objects.create(title="Concert", description="desc", category="other", event_date=date.today() + timedelta(days=5), price=10.0, total_seats=50, available_seats=50, venue=self.venue)

    def test_reservation_form_valid(self):
        form = ReservationForm({'event': self.event.pk, 'quantity': 2, 'status': 'PE'})
        self.assertTrue(form.is_valid())

    def test_reservation_form_missing_event(self):
        form = ReservationForm({'quantity': 2, 'status': 'PE'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['event'][0], 'You must select an event to reserve.')

    def test_reservation_form_missing_quantity(self):
        form = ReservationForm({'event': self.event.pk, 'status': 'PE'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['quantity'][0], 'Let us know how many spots you need.')

    def test_reservation_form_invalid_quantity(self):
        form = ReservationForm({'event': self.event.pk, 'quantity': 0, 'status': 'PE'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['quantity'][0], 'You need to book at least 1 spot.')

    def test_reservation_form_quantity_exceeds(self):
        form = ReservationForm({'event': self.event.pk, 'quantity': 100, 'status': 'PE'})
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors['quantity'][0], 'Only 50 spots available.')

# ----------------- VIEW TESTS (Min 2 per view) ----------------- #

class ViewBaseTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(username='normal', password='password')
        self.admin = User.objects.create_user(username='admin', password='password')
        perms = Permission.objects.all() # Grant all perms for simplicity in admin
        self.admin.user_permissions.set(perms)
        
        self.venue = Venue.objects.create(name="V1", city="C1", capacity=100, contact_email="v@v.com")
        self.event = Event.objects.create(title="E1", description="desc", category="other", event_date=date.today() + timedelta(days=5), price=10, total_seats=50, available_seats=50, venue=self.venue)
        self.res = Reservation.objects.create(user=self.user, event=self.event, quantity=1, status='PE')

class VenueViewsTestGroup(ViewBaseTest):
    # 1. VenueListView
    def test_venue_list_anon(self):
        res = self.client.get(reverse('venue_list'))
        self.assertEqual(res.status_code, 200) # Public view
    def test_venue_list_logged_in(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('venue_list'))
        self.assertEqual(res.status_code, 200)

    # 2. VenueDetailView
    def test_venue_detail_anon(self):
        res = self.client.get(reverse('venue_detail', args=[self.venue.pk]))
        self.assertEqual(res.status_code, 200)
    def test_venue_detail_logged_in(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('venue_detail', args=[self.venue.pk]))
        self.assertEqual(res.status_code, 200)

    # 3. VenueCreateView
    def test_venue_create_anon(self):
        res = self.client.get(reverse('venue_create'))
        self.assertEqual(res.status_code, 302) # Login required
    def test_venue_create_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('venue_create'))
        self.assertEqual(res.status_code, 200)

    # 4. VenueUpdateView
    def test_venue_update_anon(self):
        res = self.client.get(reverse('venue_update', args=[self.venue.pk]))
        self.assertEqual(res.status_code, 302)
    def test_venue_update_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('venue_update', args=[self.venue.pk]))
        self.assertEqual(res.status_code, 200)

    # 5. VenueDeleteView
    def test_venue_delete_anon(self):
        res = self.client.get(reverse('venue_delete', args=[self.venue.pk]))
        self.assertEqual(res.status_code, 302)
    def test_venue_delete_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('venue_delete', args=[self.venue.pk]))
        self.assertEqual(res.status_code, 200)


class EventViewsTestGroup(ViewBaseTest):
    # 6. EventListView
    def test_event_list_anon(self):
        res = self.client.get(reverse('event_list'))
        self.assertEqual(res.status_code, 200)
    def test_event_list_auth(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('event_list'))
        self.assertEqual(res.status_code, 200)

    # 7. EventDetailView
    def test_event_detail_anon(self):
        res = self.client.get(reverse('event_detail', args=[self.event.pk]))
        self.assertEqual(res.status_code, 200)
    def test_event_detail_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('event_detail', args=[self.event.pk]))
        self.assertEqual(res.status_code, 200)

    # 8. EventCreateView
    def test_event_create_anon(self):
        res = self.client.get(reverse('event_create'))
        self.assertEqual(res.status_code, 302)
    def test_event_create_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('event_create'))
        self.assertEqual(res.status_code, 200)

    # 9. EventUpdateView
    def test_event_update_anon(self):
        res = self.client.get(reverse('event_update', args=[self.event.pk]))
        self.assertEqual(res.status_code, 302)
    def test_event_update_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('event_update', args=[self.event.pk]))
        self.assertEqual(res.status_code, 200)

    # 10. EventDeleteView
    def test_event_delete_anon(self):
        res = self.client.get(reverse('event_delete', args=[self.event.pk]))
        self.assertEqual(res.status_code, 302)
    def test_event_delete_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('event_delete', args=[self.event.pk]))
        self.assertEqual(res.status_code, 200)


class ReservationViewsTestGroup(ViewBaseTest):
    # 11. ReservationListView
    def test_reservation_list_anon(self):
        res = self.client.get(reverse('reservation_list'))
        self.assertEqual(res.status_code, 302)
    def test_reservation_list_auth(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('reservation_list'))
        self.assertEqual(res.status_code, 200)

    # 12. ReservationDetailView
    def test_reservation_detail_anon(self):
        res = self.client.get(reverse('reservation_detail', args=[self.res.pk]))
        self.assertEqual(res.status_code, 302)
    def test_reservation_detail_auth(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('reservation_detail', args=[self.res.pk]))
        self.assertEqual(res.status_code, 200)

    # 13. ReservationCreateView
    def test_reservation_create_anon(self):
        res = self.client.get(reverse('reservation_create'))
        self.assertEqual(res.status_code, 302)
    def test_reservation_create_auth(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('reservation_create'))
        self.assertEqual(res.status_code, 200)

    # 14. ReservationUpdateView
    def test_reservation_update_anon(self):
        res = self.client.get(reverse('reservation_update', args=[self.res.pk]))
        self.assertEqual(res.status_code, 302)
    def test_reservation_update_auth(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('reservation_update', args=[self.res.pk]))
        self.assertEqual(res.status_code, 200)

    # 15. ReservationDeleteView
    def test_reservation_delete_anon(self):
        res = self.client.get(reverse('reservation_delete', args=[self.res.pk]))
        self.assertEqual(res.status_code, 302)
    def test_reservation_delete_auth(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('reservation_delete', args=[self.res.pk]))
        self.assertEqual(res.status_code, 200)

class StatsViewsTestGroup(ViewBaseTest):
    # Stats page
    def test_stats_anon(self):
        res = self.client.get(reverse('stats'))
        self.assertEqual(res.status_code, 302)
    def test_stats_auth_without_perm(self):
        self.client.login(username='normal', password='password')
        res = self.client.get(reverse('stats'))
        self.assertEqual(res.status_code, 403)
    def test_stats_auth_with_perm(self):
        self.client.login(username='admin', password='password')
        res = self.client.get(reverse('stats'))
        self.assertEqual(res.status_code, 200)
