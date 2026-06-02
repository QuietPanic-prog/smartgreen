from django.urls import path

from . import views

app_name = 'modes'

urlpatterns = [
    # Режимы работы
    path('', views.ModeListView.as_view(), name='mode_list'),
    path('create/', views.ModeCreateView.as_view(), name='mode_create'),
    path('<int:pk>/edit/', views.ModeUpdateView.as_view(), name='mode_update'),
    path('<int:pk>/delete/', views.ModeDeleteView.as_view(), name='mode_delete'),

    # Назначение режима
    path('assign/<int:unit_id>/', views.AssignModeView.as_view(), name='assign_mode'),

    # Оценки эффективности
    path('evaluate/<int:assignment_id>/', views.EvaluationCreateView.as_view(), name='evaluate'),
    path('evaluations/', views.EvaluationListView.as_view(), name='evaluation_list'),
    path('evaluations/unit/<int:unit_id>/', views.EvaluationListView.as_view(), name='evaluation_list_by_unit'),
]
