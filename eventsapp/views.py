from django.shortcuts import render, redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.db.models import Count, Sum, Avg, Q
from django.db.models.functions import Lower

from .models import Venue, Event, Reservation
from .forms import VenueForm, EventForm, ReservationForm

def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = UserCreationForm()
    return render(request, 'eventsapp/signup.html', {'form': form})

# ----------------- VENUE VIEWS ----------------- #

class VenueListView(ListView):
    model = Venue
    template_name = 'eventsapp/venue_list.html'
    context_object_name = 'venues'
    paginate_by = 5

class VenueDetailView(DetailView):
    model = Venue
    template_name = 'eventsapp/venue_detail.html'
    context_object_name = 'venue'

class VenueCreateView(PermissionRequiredMixin, CreateView):
    model = Venue
    form_class = VenueForm
    template_name = 'eventsapp/form.html'
    success_url = reverse_lazy('venue_list')
    permission_required = 'eventsapp.add_venue'
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Create Venue'
        return ctx

class VenueUpdateView(PermissionRequiredMixin, UpdateView):
    model = Venue
    form_class = VenueForm
    template_name = 'eventsapp/form.html'
    permission_required = 'eventsapp.change_venue'
    
    def get_success_url(self):
        return reverse_lazy('venue_detail', kwargs={'pk': self.object.pk})
        
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Update Venue'
        return ctx

class VenueDeleteView(PermissionRequiredMixin, DeleteView):
    model = Venue
    template_name = 'eventsapp/confirm_delete.html'
    success_url = reverse_lazy('venue_list')
    permission_required = 'eventsapp.delete_venue'

# ----------------- EVENT VIEWS ----------------- #

class EventListView(ListView):
    model = Event
    template_name = 'eventsapp/event_list.html'
    context_object_name = 'events'
    paginate_by = 6
    
    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q')
        cat = self.request.GET.get('category')
        sort = self.request.GET.get('sort')
        
        if q:
            qs = qs.filter(title__icontains=q)
        if cat:
            qs = qs.filter(category=cat)
            
        valid_sorts = ['title', 'event_date', 'price', 'available_seats']
        if sort in valid_sorts:
            if sort == 'title':
                qs = qs.order_by(Lower('title'))
            else:
                qs = qs.order_by(sort)
        else:
            qs = qs.order_by('-event_date')
            
        return qs
        
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        ctx['category'] = self.request.GET.get('category', '')
        ctx['sort'] = self.request.GET.get('sort', '')
        ctx['category_choices'] = Event.CATEGORY_CHOICES
        return ctx

class EventDetailView(DetailView):
    model = Event
    template_name = 'eventsapp/event_detail.html'
    context_object_name = 'event'

class EventCreateView(PermissionRequiredMixin, CreateView):
    model = Event
    form_class = EventForm
    template_name = 'eventsapp/form.html'
    success_url = reverse_lazy('event_list')
    permission_required = 'eventsapp.add_event'
    
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Create Event'
        return ctx

class EventUpdateView(PermissionRequiredMixin, UpdateView):
    model = Event
    form_class = EventForm
    template_name = 'eventsapp/form.html'
    permission_required = 'eventsapp.change_event'
    
    def get_success_url(self):
        return reverse_lazy('event_detail', kwargs={'pk': self.object.pk})
        
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Update Event'
        return ctx

class EventDeleteView(PermissionRequiredMixin, DeleteView):
    model = Event
    template_name = 'eventsapp/confirm_delete.html'
    success_url = reverse_lazy('event_list')
    permission_required = 'eventsapp.delete_event'

# ----------------- RESERVATION VIEWS ----------------- #

class ReservationListView(LoginRequiredMixin, ListView):
    model = Reservation
    template_name = 'eventsapp/reservation_list.html'
    context_object_name = 'reservations'
    paginate_by = 10
    
    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.has_perm('eventsapp.view_reservation'):
            return qs.filter(user=self.request.user)
        return qs
        
class ReservationDetailView(LoginRequiredMixin, DetailView):
    model = Reservation
    template_name = 'eventsapp/reservation_detail.html'
    context_object_name = 'reservation'

    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.has_perm('eventsapp.view_reservation'):
            return qs.filter(user=self.request.user)
        return qs

class ReservationCreateView(LoginRequiredMixin, CreateView):
    model = Reservation
    form_class = ReservationForm
    template_name = 'eventsapp/form.html'
    success_url = reverse_lazy('reservation_list')
    
    def form_valid(self, form):
        form.instance.user = self.request.user
        response = super().form_valid(form)
        # Update available seats
        event = form.instance.event
        event.available_seats -= form.instance.quantity
        event.save()
        return response
        
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Create Reservation'
        return ctx

class ReservationUpdateView(PermissionRequiredMixin, UpdateView):
    model = Reservation
    form_class = ReservationForm
    template_name = 'eventsapp/form.html'
    permission_required = 'eventsapp.change_reservation'
    
    def get_success_url(self):
        return reverse_lazy('reservation_detail', kwargs={'pk': self.object.pk})
        
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Update Reservation'
        return ctx

class ReservationDeleteView(LoginRequiredMixin, DeleteView):
    model = Reservation
    template_name = 'eventsapp/confirm_delete.html'
    success_url = reverse_lazy('reservation_list')
    
    def get_queryset(self):
        qs = super().get_queryset()
        if not self.request.user.has_perm('eventsapp.delete_reservation'):
            return qs.filter(user=self.request.user)
        return qs
        
    def form_valid(self, form):
        # Restore old seats when deleting
        res = self.get_object()
        if res.status != 'CA':
            event = res.event
            event.available_seats += res.quantity
            event.save()
        return super().form_valid(form)

# ----------------- STATS VIEW ----------------- #

class StatsView(PermissionRequiredMixin, TemplateView):
    template_name = 'eventsapp/stats.html'
    permission_required = 'eventsapp.view_event' # Any permission for restricted access
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # 1. total venues
        context['total_venues'] = Venue.objects.count()
        # 2. total events
        context['total_events'] = Event.objects.count()
        # 3. total reservations
        context['total_reservations'] = Reservation.objects.count()
        # 4. confirmed reservations count
        context['confirmed_reservations'] = Reservation.objects.filter(status='CO').count()
        # 5. available seats across all events
        context['total_available_seats'] = Event.objects.aggregate(Sum('available_seats'))['available_seats__sum'] or 0
        
        # Chart Data
        # 6. Events by Category
        category_data = Event.objects.values('category').annotate(count=Count('id'))
        context['chart_categories_labels'] = [c['category'] for c in category_data]
        context['chart_categories_data'] = [c['count'] for c in category_data]
        
        # 7. Reservations by Status
        status_data = Reservation.objects.values('status').annotate(count=Count('id'))
        context['chart_status_labels'] = [s['status'] for s in status_data]
        context['chart_status_data'] = [s['count'] for s in status_data]
        
        return context
