import django_filters
from .models import LibraryObject

class LibraryObjectFilter(django_filters.FilterSet):
    category = django_filters.CharFilter(field_name='category__name', lookup_expr='iexact')
    era = django_filters.CharFilter(lookup_expr='iexact')
    region = django_filters.CharFilter(lookup_expr='iexact')
    style = django_filters.CharFilter(lookup_expr='iexact')

    class Meta:
        model = LibraryObject
        fields = ['category', 'era', 'region', 'style']
