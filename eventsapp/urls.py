from django.urls import path
from django.contrib.auth.views import LoginView, LogoutView
from . import views

urlpatterns = [
    path('', views.EventListView.as_view(), name='home'),
    
    # Auth
    path('signup/', views.signup, name='signup'),
    path('login/', LoginView.as_view(template_name='eventsapp/login.html'), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),

    # Venue CRUD
    path('venues/', views.VenueListView.as_view(), name='venue_list'),
    path('venues/<int:pk>/', views.VenueDetailView.as_view(), name='venue_detail'),
    path('venues/add/', views.VenueCreateView.as_view(), name='venue_create'),
    path('venues/<int:pk>/edit/', views.VenueUpdateView.as_view(), name='venue_update'),
    path('venues/<int:pk>/delete/', views.VenueDeleteView.as_view(), name='venue_delete'),

    # Event CRUD
    path('events/', views.EventListView.as_view(), name='event_list'),
    path('events/<int:pk>/', views.EventDetailView.as_view(), name='event_detail'),
    path('events/add/', views.EventCreateView.as_view(), name='event_create'),
    path('events/<int:pk>/edit/', views.EventUpdateView.as_view(), name='event_update'),
    path('events/<int:pk>/delete/', views.EventDeleteView.as_view(), name='event_delete'),

    # Reservation CRUD
    path('reservations/', views.ReservationListView.as_view(), name='reservation_list'),
    path('reservations/<int:pk>/', views.ReservationDetailView.as_view(), name='reservation_detail'),
    path('reservations/add/', views.ReservationCreateView.as_view(), name='reservation_create'),
    path('reservations/<int:pk>/edit/', views.ReservationUpdateView.as_view(), name='reservation_update'),
    path('reservations/<int:pk>/delete/', views.ReservationDeleteView.as_view(), name='reservation_delete'),

    # Statistics
    path('stats/', views.StatsView.as_view(), name='stats'),
]
