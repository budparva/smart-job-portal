from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy, reverse
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import IntegrityError
from django.db.models import Q
from django.utils import timezone
from datetime import timedelta
from django.http import FileResponse, Http404
import os

from .models import Job, Application
from .forms import JobForm, ApplicationForm, JobSearchForm
from core.tasks import send_email_async


class JobListView(ListView):
    """
    View for listing active jobs
    """
    model = Job
    template_name = 'jobs/job_list.html'
    context_object_name = 'jobs'
    paginate_by = 10
    
    def get_queryset(self):
        # Start with appropriate base queryset
        # For regular users, show only approved and active jobs
        # For admins or employer viewing their own jobs, show all their jobs
        user = self.request.user
        if user.is_authenticated and user.is_staff:
            queryset = Job.objects.all()  # Admin can see all jobs
        elif user.is_authenticated and user.is_employer:
            # Show all the employer's own jobs regardless of status
            employer_jobs = user.jobs.all()
            # Plus approved jobs from other employers
            other_jobs = Job.active.exclude(employer=user)
            queryset = employer_jobs | other_jobs
        else:
            queryset = Job.active.all()  # Regular view - only active, approved jobs
        
        # Get form data
        form = JobSearchForm(self.request.GET)
        if form.is_valid():
            query = form.cleaned_data.get('query')
            location = form.cleaned_data.get('location')
            min_salary = form.cleaned_data.get('min_salary')
            max_salary = form.cleaned_data.get('max_salary')
            date_posted = form.cleaned_data.get('date_posted')
            status = form.cleaned_data.get('status')
            
            # Apply filters (if provided)
            if query:
                queryset = queryset.filter(
                    Q(title__icontains=query) | 
                    Q(description__icontains=query)
                )
            
            if location:
                queryset = queryset.filter(location__icontains=location)
            
            # Salary range filtering
            if min_salary:
                queryset = queryset.filter(salary__gte=min_salary)
                
            if max_salary:
                queryset = queryset.filter(salary__lte=max_salary)
            
            # Date posted filtering
            if date_posted:
                days = int(date_posted)
                date_threshold = timezone.now() - timedelta(days=days)
                queryset = queryset.filter(created_at__gte=date_threshold)
            
            # Status filtering (for admin and employers)
            if status and (user.is_authenticated and (user.is_staff or user.is_employer)):
                queryset = queryset.filter(status=status)
                
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_form'] = JobSearchForm(self.request.GET)
        
        # Add filter summaries for display
        filter_summary = []
        if self.request.GET.get('query'):
            filter_summary.append(f"Search: {self.request.GET.get('query')}")
        if self.request.GET.get('location'):
            filter_summary.append(f"Location: {self.request.GET.get('location')}")
        if self.request.GET.get('min_salary'):
            filter_summary.append(f"Min salary: ${self.request.GET.get('min_salary')}")
        if self.request.GET.get('max_salary'):
            filter_summary.append(f"Max salary: ${self.request.GET.get('max_salary')}")
        if self.request.GET.get('date_posted'):
            days = self.request.GET.get('date_posted')
            if days == '1':
                filter_summary.append("Posted: Last 24 hours")
            elif days == '7':
                filter_summary.append("Posted: Last week")
            elif days == '30':
                filter_summary.append("Posted: Last month")
        if self.request.GET.get('status'):
            status = self.request.GET.get('status')
            if status == 'approved':
                filter_summary.append("Status: Approved")
            elif status == 'pending':
                filter_summary.append("Status: Pending")
                
        context['filter_summary'] = filter_summary
        return context


class JobDetailView(DetailView):
    """
    View for job details
    """
    model = Job
    template_name = 'jobs/job_detail.html'
    context_object_name = 'job'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Check if user can apply
        user = self.request.user
        job = self.get_object()
        
        if user.is_authenticated and user.is_seeker:
            context['can_apply'] = True
            context['email_verified'] = user.email_verified
            try:
                application = Application.objects.get(job=job, applicant=user)
                context['already_applied'] = True
                context['application'] = application
            except Application.DoesNotExist:
                context['already_applied'] = False
                context['application_form'] = ApplicationForm()
        else:
            context['can_apply'] = False
            
        return context


class EmployerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Mixin to require employer user
    """
    def test_func(self):
        user = self.request.user
        # Check if user is an employer
        return user.is_employer
    
    def handle_no_permission(self):
        """
        Override to provide a better error message and redirect 
        instead of showing a 403 error page
        """
        if not self.request.user.is_authenticated:
            # If not logged in, use the parent class to redirect to login
            return super().handle_no_permission()
        
        # If logged in but not an employer
        if not self.request.user.is_employer:
            messages.error(self.request, 'Only employers can post jobs.')
            return redirect('home')
        
        # If logged in as employer but not verified
        if not self.request.user.email_verified:
            messages.warning(self.request, 'Please verify your email before posting jobs.')
            return redirect('dashboard:employer')
            
        # Fallback
        return redirect('home')


class JobCreateView(EmployerRequiredMixin, CreateView):
    """
    View for employers to create job listings
    """
    model = Job
    form_class = JobForm
    template_name = 'jobs/job_form.html'
    success_url = reverse_lazy('dashboard:employer')
    
    def form_valid(self, form):
        form.instance.employer = self.request.user
        form.instance.status = 'pending'  # All new jobs require approval
        messages.success(self.request, 'Job posting submitted for review. It will be visible once approved.')
        return super().form_valid(form)


class JobUpdateView(EmployerRequiredMixin, UpdateView):
    """
    View for employers to update job listings
    """
    model = Job
    form_class = JobForm
    template_name = 'jobs/job_form.html'
    
    def get_queryset(self):
        # Only allow updating own jobs
        return self.request.user.jobs.all()
    
    def get(self, request, *args, **kwargs):
        # Check if email is verified before allowing access
        if not request.user.email_verified:
            messages.warning(request, 'Please verify your email before updating jobs.')
            return redirect('dashboard:employer')
        return super().get(request, *args, **kwargs)
    
    def get_success_url(self):
        return reverse('jobs:detail', kwargs={'pk': self.object.pk})
    
    def form_valid(self, form):
        messages.success(self.request, 'Job posting updated successfully!')
        return super().form_valid(form)


class JobDeleteView(EmployerRequiredMixin, DeleteView):
    """
    View for employers to delete job listings
    """
    model = Job
    template_name = 'jobs/job_confirm_delete.html'
    success_url = reverse_lazy('dashboard:employer')
    
    def get_queryset(self):
        # Only allow deleting own jobs
        return self.request.user.jobs.all()
    
    def get(self, request, *args, **kwargs):
        # Check if email is verified before allowing access
        if not request.user.email_verified:
            messages.warning(request, 'Please verify your email before deleting jobs.')
            return redirect('dashboard:employer')
        return super().get(request, *args, **kwargs)
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Job posting deleted successfully!')
        return super().delete(request, *args, **kwargs)


@login_required
def apply_to_job(request, job_id):
    """
    View for job seekers to apply to jobs
    """
    job = get_object_or_404(Job, id=job_id, is_active=True)
    
    # Check if user is a job seeker
    if not request.user.is_seeker:
        messages.error(request, 'Only job seekers can apply to jobs.')
        return redirect('jobs:detail', pk=job.id)
    
    # Check if email is verified
    if not request.user.email_verified:
        messages.warning(request, 'Please verify your email before applying to jobs.')
        return redirect('jobs:detail', pk=job.id)
    
    # Check if already applied
    try:
        existing_application = Application.objects.get(job=job, applicant=request.user)
        messages.info(request, 'You have already applied to this job.')
        return redirect('jobs:detail', pk=job.id)
    except Application.DoesNotExist:
        pass
    
    if request.method == 'POST':
        form = ApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.job = job
            application.applicant = request.user
            
            try:
                application.save()
                messages.success(request, 'Your application has been submitted successfully!')
                
                # Send email notification to employer (async)
                send_email_async.delay(
                    f'New Application for: {job.title}',
                    f'You have received a new application from {request.user.email} for the job: {job.title}.',
                    [job.employer.email],
                )
                
                return redirect('dashboard:seeker')
            except IntegrityError:
                messages.error(request, 'You have already applied to this job.')
                return redirect('jobs:detail', pk=job.id)
    else:
        form = ApplicationForm()
    
    return render(request, 'jobs/apply.html', {
        'form': form,
        'job': job
    })


@login_required
def resume_preview(request, application_id):
    """
    View for previewing resume files
    """
    # Check permission (must be the employer who owns the job)
    application = get_object_or_404(Application, id=application_id)
    
    # Security check - only the employer who posted the job or the applicant can view
    if not (request.user == application.job.employer or request.user == application.applicant):
        messages.error(request, 'You do not have permission to view this resume.')
        return redirect('dashboard:employer')
    
    # Check if file exists
    if not application.resume:
        messages.error(request, 'Resume file not found.')
        return redirect('dashboard:employer')
    
    # For PDF files, we can use an iframe to preview
    if str(application.resume).lower().endswith('.pdf'):
        # Return template with PDF preview
        return render(request, 'jobs/resume_preview.html', {
            'application': application,
            'is_pdf': True
        })
    else:
        # For non-PDF files, just provide download option
        return render(request, 'jobs/resume_preview.html', {
            'application': application,
            'is_pdf': False
        })


@login_required
def serve_pdf_file(request, application_id):
    """
    Serve a PDF file with appropriate headers to help browser rendering
    """
    application = get_object_or_404(Application, id=application_id)
    
    # Security check - only the employer who posted the job or the applicant can view
    if not (request.user == application.job.employer or request.user == application.applicant):
        messages.error(request, 'You do not have permission to view this resume.')
        return redirect('dashboard:employer')
    
    # Check if file exists and is PDF
    if not application.resume or not str(application.resume).lower().endswith('.pdf'):
        raise Http404("PDF file not found")
    
    try:
        file_path = application.resume.path
        filename = os.path.basename(file_path)
        
        # Open the file in binary mode
        with open(file_path, 'rb') as pdf:
            response = FileResponse(pdf, content_type='application/pdf')
            
            # Set headers for better browser compatibility
            response['Content-Disposition'] = f'inline; filename="{filename}"'
            response['X-Content-Type-Options'] = 'nosniff'
            response['X-Frame-Options'] = 'SAMEORIGIN'
            response['Content-Security-Policy'] = "default-src 'self'"
            
            # Add cache headers for better performance
            response['Cache-Control'] = 'public, max-age=3600'
            
            return response
    except Exception as e:
        messages.error(request, f'Error serving PDF: {str(e)}')
        return redirect('dashboard:employer')
